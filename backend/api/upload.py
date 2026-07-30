import os
import shutil
from datetime import UTC, datetime
from typing import List
from uuid import uuid4

from fastapi import APIRouter, File, UploadFile
from sqlmodel import Session

from backend.database.engine import engine
from backend.detection.detector import detect_objects
from backend.models.case import Case
from backend.models.detection import Detection
from backend.models.image import Image
from backend.models.reconstruction import Reconstruction
from backend.reconstruction.reconstructor import reconstruct

router = APIRouter(
    prefix="/api",
    tags=["Upload"],
)

UPLOAD_DIR = "data/raw"


@router.post("/upload")
async def upload_images(
    files: List[UploadFile] = File(...)
):
    os.makedirs(UPLOAD_DIR, exist_ok=True)

    case_id = str(uuid4())
    case_folder = os.path.join(UPLOAD_DIR, case_id)
    os.makedirs(case_folder, exist_ok=True)

    detections_response = []

    with Session(engine) as session:

        case = Case(
            id=case_id,
            title=f"Case {case_id[:8]}",
            description="Crime Scene Upload",
            status="UPLOADED",
            image_count=len(files),
            created_at=datetime.now(UTC),
            updated_at=datetime.now(UTC),
        )

        session.add(case)

        for file in files:

            filepath = os.path.join(case_folder, file.filename)

            with open(filepath, "wb") as buffer:
                shutil.copyfileobj(file.file, buffer)

            image = Image(
                case_id=case_id,
                file_name=file.filename,
                file_path=filepath,
                file_type=file.content_type,
                file_size=os.path.getsize(filepath),
                uploaded_at=datetime.now(UTC),
            )

            session.add(image)
            session.flush()  # Generate image.id before using it

            result = detect_objects(filepath)

            # Save detections to database
            for detection in result["detections"]:

                detection_record = Detection(
                    case_id=case_id,
                    image_id=image.id,
                    object_name=detection["class"],
                    confidence=detection["confidence"],
                    bbox=None,
                    processed_image=result["processed_image"],
                )

                session.add(detection_record)

            detections_response.append(
                {
                    "image": file.filename,
                    "objects": result["detections"],
                    "processed_image": result["processed_image"],
                }
            )

        reconstruction_response = None

        # Run reconstruction only if enough images exist
        if len(files) >= 5:

            try:

                reconstruction_result = reconstruct(case_folder)

                reconstruction_record = Reconstruction(
                    case_id=case_id,
                    status="COMPLETED",
                    model_path=str(reconstruction_result),
                    point_cloud_path=None,
                    mesh_path=None,
                    error=None,
                    created_at=datetime.now(UTC),
                    updated_at=datetime.now(UTC),
                )

                session.add(reconstruction_record)

                reconstruction_response = reconstruction_result

            except Exception as e:

                reconstruction_record = Reconstruction(
                    case_id=case_id,
                    status="FAILED",
                    model_path=None,
                    point_cloud_path=None,
                    mesh_path=None,
                    error=str(e),
                    created_at=datetime.now(UTC),
                    updated_at=datetime.now(UTC),
                )

                session.add(reconstruction_record)

                reconstruction_response = {
                    "status": "failed",
                    "error": str(e),
                }

        session.commit()

    return {
        "message": "Upload completed successfully",
        "case_id": case_id,
        "images_uploaded": len(files),
        "detections": detections_response,
        "reconstruction": reconstruction_response,
    }