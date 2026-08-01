import json
import shutil
import zipfile
from pathlib import Path, PurePosixPath

from sqlmodel import Session

from backend.config.settings import DATASETS_DIRECTORY, MAX_DATASET_ARCHIVE_BYTES, MAX_ZIP_COMPRESSION_RATIO, MAX_ZIP_ENTRIES, MAX_ZIP_EXTRACTED_BYTES
from backend.models.dataset import Dataset
from backend.repositories.dataset_repository import DatasetRepository
from backend.services.dataset_validation import SUPPORTED_FORMATS, detect_dataset_format, normalize_dataset_format, validate_dataset


class DatasetService:
    @staticmethod
    def list_datasets(session: Session, page: int | None = None, page_size: int = 25, sort: str = "created_at", order: str = "desc") -> tuple[list[dict[str, object]], int]:
        datasets, total = DatasetRepository.list_datasets(session, page, page_size, sort, order)
        return [DatasetService.serialize(dataset) for dataset in datasets], total

    @staticmethod
    def get_dataset(session: Session, dataset_id: str) -> dict[str, object] | None:
        dataset = DatasetRepository.get_dataset(session, dataset_id)
        return DatasetService.serialize(dataset) if dataset else None

    @staticmethod
    def create_dataset(session: Session, name: str, description: str | None, dataset_format: str) -> dict[str, object]:
        normalized_format = normalize_dataset_format(dataset_format)
        if normalized_format not in SUPPORTED_FORMATS:
            raise ValueError(f"Unsupported dataset format: {dataset_format}")
        if not name.strip():
            raise ValueError("Dataset name is required")
        dataset = Dataset(name=name.strip(), description=description, format=normalized_format)
        directory = DATASETS_DIRECTORY / dataset.id
        directory.mkdir(parents=True, exist_ok=False)
        dataset.storage_path = str(directory)
        DatasetRepository.add_dataset(session, dataset)
        session.commit()
        session.refresh(dataset)
        return DatasetService.serialize(dataset)

    @staticmethod
    def import_dataset(
        session: Session,
        archive_name: str,
        archive_content: bytes,
        name: str | None,
        description: str | None,
        dataset_format: str | None,
    ) -> dict[str, object]:
        if len(archive_content) > MAX_DATASET_ARCHIVE_BYTES:
            raise ValueError(f"Dataset archive exceeds the {MAX_DATASET_ARCHIVE_BYTES // 1024 // 1024} MB limit")
        if not archive_name.lower().endswith(".zip"):
            raise ValueError("Dataset imports must use a ZIP archive")

        dataset = Dataset(
            name=(name or Path(archive_name).stem).strip(),
            description=description,
            format=normalize_dataset_format(dataset_format) if dataset_format else "CUSTOM_JSON",
            source_file_name=Path(archive_name).name,
        )
        if not dataset.name:
            raise ValueError("Dataset name is required")

        directory = DATASETS_DIRECTORY / dataset.id
        directory.mkdir(parents=True, exist_ok=False)
        dataset.storage_path = str(directory)

        try:
            _extract_zip(archive_content, directory)
            detected_format = normalize_dataset_format(dataset_format) if dataset_format else detect_dataset_format(directory)
            if detected_format not in SUPPORTED_FORMATS:
                raise ValueError(f"Unsupported dataset format: {detected_format}")
            analysis = validate_dataset(directory, detected_format)
            dataset.format = detected_format
            DatasetService._apply_analysis(dataset, analysis)
            DatasetRepository.add_dataset(session, dataset)
            session.commit()
            session.refresh(dataset)
            return DatasetService.serialize(dataset)
        except Exception:
            session.rollback()
            shutil.rmtree(directory, ignore_errors=True)
            raise

    @staticmethod
    def validate_dataset(session: Session, dataset_id: str) -> dict[str, object] | None:
        dataset = DatasetRepository.get_dataset(session, dataset_id)
        if dataset is None:
            return None
        if not dataset.storage_path:
            raise ValueError("Dataset storage is not available")

        directory = _safe_dataset_directory(dataset.storage_path)
        if not directory.is_dir():
            raise ValueError("Dataset files are no longer available")

        analysis = validate_dataset(directory, dataset.format)
        DatasetService._apply_analysis(dataset, analysis)
        session.add(dataset)
        session.commit()
        session.refresh(dataset)
        return DatasetService.serialize(dataset)

    @staticmethod
    def delete_dataset(session: Session, dataset_id: str) -> bool:
        dataset = DatasetRepository.get_dataset(session, dataset_id)
        if dataset is None:
            return False
        directory = _safe_dataset_directory(dataset.storage_path) if dataset.storage_path else None
        DatasetRepository.delete_dataset(session, dataset)
        session.commit()
        if directory:
            shutil.rmtree(directory, ignore_errors=True)
        return True

    @staticmethod
    def _apply_analysis(dataset: Dataset, analysis: dict[str, object]) -> None:
        dataset.total_images = int(analysis["total_images"])
        dataset.total_annotations = int(analysis["total_annotations"])
        dataset.class_distribution = json.dumps(analysis["class_distribution"], sort_keys=True)
        dataset.split_distribution = json.dumps(analysis["split_distribution"], sort_keys=True)
        dataset.size_bytes = int(analysis["size_bytes"])
        dataset.validation_report = json.dumps(analysis["validation_report"], sort_keys=True)
        dataset.validation_status = str(analysis["validation_status"])

    @staticmethod
    def serialize(dataset: Dataset) -> dict[str, object]:
        return {
            "id": dataset.id,
            "name": dataset.name,
            "description": dataset.description,
            "format": dataset.format,
            "source_file_name": dataset.source_file_name,
            "total_images": dataset.total_images,
            "total_annotations": dataset.total_annotations,
            "class_distribution": json.loads(dataset.class_distribution),
            "split_distribution": json.loads(dataset.split_distribution),
            "size_bytes": dataset.size_bytes,
            "validation_report": json.loads(dataset.validation_report),
            "validation_status": dataset.validation_status,
            "created_at": dataset.created_at,
            "updated_at": dataset.updated_at,
        }


def _extract_zip(archive_content: bytes, destination: Path) -> None:
    from io import BytesIO

    with zipfile.ZipFile(BytesIO(archive_content)) as archive:
        members = archive.infolist()
        if len(members) > MAX_ZIP_ENTRIES:
            raise ValueError("Dataset archive contains too many entries")
        total_uncompressed_size = sum(member.file_size for member in members)
        if total_uncompressed_size > MAX_ZIP_EXTRACTED_BYTES:
            raise ValueError("Dataset archive exceeds the uncompressed size limit")
        for member in members:
            if member.file_size and member.compress_size and member.file_size / member.compress_size > MAX_ZIP_COMPRESSION_RATIO:
                raise ValueError("Dataset archive exceeds the allowed compression ratio")
            relative_path = PurePosixPath(member.filename)
            if relative_path.is_absolute() or ".." in relative_path.parts:
                raise ValueError("Dataset archive contains an unsafe file path")
            if member.is_dir():
                continue
            target = destination.joinpath(*relative_path.parts)
            target.parent.mkdir(parents=True, exist_ok=True)
            with archive.open(member) as source, target.open("wb") as output:
                shutil.copyfileobj(source, output)


def _safe_dataset_directory(value: str) -> Path:
    directory = Path(value).resolve()
    root = DATASETS_DIRECTORY.resolve()
    if directory != root and root not in directory.parents:
        raise ValueError("Dataset storage path is invalid")
    return directory
