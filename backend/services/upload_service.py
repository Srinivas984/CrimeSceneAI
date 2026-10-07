import logging
import shutil
from dataclasses import dataclass
from datetime import UTC, datetime
from io import BytesIO
from pathlib import Path, PureWindowsPath
from uuid import uuid4

from PIL import Image as PillowImage
from sqlmodel import Session

from backend.config.settings import ALLOWED_IMAGE_TYPES, MAX_UPLOAD_FILE_BYTES, MAX_UPLOAD_FILES, RAW_DIRECTORY, is_low_confidence_detection
from backend.detection.detector import detect_objects
from backend.evidence.class_registry import map_evidence_label
from backend.models.case import Case
from backend.models.detection import Detection
from backend.models.image import Image
from backend.models.reconstruction import Reconstruction
from backend.reconstruction.reconstructor import reconstruct
from backend.repositories.case_repository import CaseRepository


logger = logging.getLogger("forensic.upload")


@dataclass(frozen=True)
class ValidatedUpload:
    original_name: str
    content_type: str
    content: bytes


def validate_uploads(files: list[ValidatedUpload]) -> None:
    if not files:
        raise ValueError("At least one image is required")

    if len(files) > MAX_UPLOAD_FILES:
        raise ValueError(f"A maximum of {MAX_UPLOAD_FILES} images may be uploaded at once")

    for file in files:
        if Path(file.original_name).name != file.original_name or PureWindowsPath(file.original_name).name != file.original_name:
            raise ValueError(f"{file.original_name}: invalid filename")

        extension = Path(file.original_name).suffix.lower()
        expected_extension = ALLOWED_IMAGE_TYPES.get(file.content_type)

        if expected_extension is None or extension not in {expected_extension, ".jpeg" if expected_extension == ".jpg" else expected_extension}:
            raise ValueError(f"{file.original_name}: PNG and JPEG images only")

        if not file.content or len(file.content) > MAX_UPLOAD_FILE_BYTES:
            raise ValueError(f"{file.original_name}: file exceeds the {MAX_UPLOAD_FILE_BYTES // 1024 // 1024} MB limit")

        try:
            with PillowImage.open(BytesIO(file.content)) as image:
                image.verify()
        except Exception as error:
            raise ValueError(f"{file.original_name}: invalid image content") from error


def store_upload_intake(session: Session, files: list[ValidatedUpload]) -> Case:
    """Persist validated evidence and return immediately; processing is performed by a job worker."""
    validate_uploads(files)
    case_id = str(uuid4())
    case_directory = RAW_DIRECTORY / case_id
    case_directory.mkdir(parents=True, exist_ok=False)
    now = datetime.now(UTC)
    case = Case(id=case_id, title=f"Case {case_id[:8]}", description="Crime Scene Upload", status="QUEUED", image_count=len(files), created_at=now, updated_at=now)
    try:
        CaseRepository.add_case(session, case)
        for upload in files:
            storage_path = case_directory / f"{uuid4().hex}{ALLOWED_IMAGE_TYPES[upload.content_type]}"
            storage_path.write_bytes(upload.content)
            CaseRepository.add_image(session, Image(case_id=case_id, file_name=upload.original_name, file_path=str(storage_path), file_type=upload.content_type, file_size=len(upload.content), uploaded_at=datetime.now(UTC)))
        session.commit(); session.refresh(case)
        return case
    except Exception:
        session.rollback(); shutil.rmtree(case_directory, ignore_errors=True); raise


def process_upload(session: Session, files: list[ValidatedUpload]) -> dict:
    validate_uploads(files)
    case_id = str(uuid4())
    case_directory = RAW_DIRECTORY / case_id
    case_directory.mkdir(parents=True, exist_ok=False)
    now = datetime.now(UTC)
    case = Case(
        id=case_id,
        title=f"Case {case_id[:8]}",
        description="Crime Scene Upload",
        status="DETECTING",
        image_count=len(files),
        created_at=now,
        updated_at=now,
    )

    try:
        CaseRepository.add_case(session, case)
        detections_response = []

        for upload in files:
            extension = ALLOWED_IMAGE_TYPES[upload.content_type]
            storage_path = case_directory / f"{uuid4().hex}{extension}"
            storage_path.write_bytes(upload.content)
            image = Image(
                case_id=case_id,
                file_name=upload.original_name,
                file_path=str(storage_path),
                file_type=upload.content_type,
                file_size=len(upload.content),
                uploaded_at=datetime.now(UTC),
            )
            CaseRepository.add_image(session, image)
            session.flush()
            detection_result = detect_objects(str(storage_path), image.id)

            for detection in detection_result["detections"]:
                evidence_label = map_evidence_label(detection["class"])
                CaseRepository.add_detection(session, Detection(
                    case_id=case_id,
                    image_id=image.id,
                    object_name=evidence_label,
                    source_class=detection["class"],
                    confidence=detection["confidence"],
                    low_confidence=detection.get("low_confidence", is_low_confidence_detection(detection["confidence"])),
                    bbox=detection["bbox"],
                    processed_image=detection_result["processed_image"],
                ))

            detections_response.append({
                "image": upload.original_name,
                "objects": [
                    {**detection, "class": map_evidence_label(detection["class"]), "source_class": detection["class"]}
                    for detection in detection_result["detections"]
                ],
                "processed_image": detection_result["processed_image"],
            })

        reconstruction_record = None
        if len(files) >= 5:
            case.status = "RECONSTRUCTING"
            case.updated_at = datetime.now(UTC)
            try:
                result = reconstruct(str(case_directory), case_id)
                reconstruction_record = Reconstruction(
                    case_id=case_id,
                    status="COMPLETED",
                    sparse_path=result["sparse_path"],
                    model_path=result["dense_path"],
                    dense_path=result["dense_path"],
                    point_cloud_path=result["point_cloud"],
                    mesh_path=None,
                    error=None,
                    created_at=datetime.now(UTC),
                    updated_at=datetime.now(UTC),
                )
                case.status = "COMPLETED"
            except Exception as error:
                logger.exception("reconstruction_failed case_id=%s", case_id)
                reconstruction_record = Reconstruction(
                    case_id=case_id,
                    status="FAILED",
                    sparse_path=None,
                    model_path=None,
                    dense_path=None,
                    point_cloud_path=None,
                    mesh_path=None,
                    error="Reconstruction failed. Review server logs for details.",
                    created_at=datetime.now(UTC),
                    updated_at=datetime.now(UTC),
                )
                case.status = "RECONSTRUCTION_FAILED"

            CaseRepository.add_reconstruction(session, reconstruction_record)
        else:
            case.status = "UPLOADED"

        case.updated_at = datetime.now(UTC)
        session.commit()
        session.refresh(case)
        if reconstruction_record is not None:
            session.refresh(reconstruction_record)
        logger.info("upload_completed case_id=%s images=%s", case_id, len(files))
        return {
            "case": case,
            "detections": detections_response,
            "reconstruction": reconstruction_record,
        }
    except Exception:
        session.rollback()
        shutil.rmtree(case_directory, ignore_errors=True)
        logger.exception("upload_failed case_id=%s", case_id)
        raise
