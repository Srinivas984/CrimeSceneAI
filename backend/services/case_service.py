from sqlmodel import Session

from backend.repositories.case_repository import CaseRepository
from backend.schemas import CaseDetailRead, CaseRead, DetectionRead, ImageRead, ReconstructionRead
from backend.services.case_validation import CaseValidationService


class CaseService:

    @staticmethod
    def get_case_detections(session: Session, case_id: str, include_low_confidence: bool = False):
        return CaseRepository.get_detections(session, case_id, include_low_confidence=include_low_confidence)

    @staticmethod
    def get_all_cases(session: Session, page: int | None = None, page_size: int = 25, sort: str = "created_at", order: str = "desc"):

        cases, total = CaseRepository.get_all_cases(session, page, page_size, sort, order)

        return [CaseRead.model_validate(case) for case in cases], total

    @staticmethod
    def get_case_details(
        session: Session,
        case_id: str
    ):

        case = CaseRepository.get_case_by_id(
            session,
            case_id
        )

        if case is None:
            return None

        images = CaseRepository.get_images(
            session,
            case_id
        )

        detections = CaseRepository.get_detections(
            session,
            case_id
        )

        reconstruction = CaseRepository.get_reconstruction(
            session,
            case_id
        )

        return CaseDetailRead(
            case=CaseRead.model_validate(case),
            images=[ImageRead.model_validate(image) for image in images],
            detections=[CaseService.serialize_detection(detection) for detection in detections],
            reconstruction=CaseService.serialize_reconstruction(reconstruction),
            validation=CaseValidationService.evaluate(session, case_id),
        )

    @staticmethod
    def serialize_detection(detection):
        serialized = DetectionRead.model_validate(detection)
        if serialized.processed_image and serialized.processed_image.startswith("/assets/processed/"):
            serialized.processed_image = serialized.processed_image.replace("/assets/processed/", "/api/assets/processed/", 1)
        elif serialized.processed_image:
            serialized.processed_image = None
        return serialized

    @staticmethod
    def serialize_reconstruction(reconstruction):
        if reconstruction is None:
            return None

        serialized = ReconstructionRead.model_validate(reconstruction)
        serialized.sparse_path = None
        serialized.dense_path = None
        serialized.model_path = None
        if serialized.point_cloud_path and serialized.point_cloud_path.startswith("/assets/point-clouds/"):
            serialized.point_cloud_path = serialized.point_cloud_path.replace("/assets/point-clouds/", "/api/assets/point-clouds/", 1)
        elif serialized.point_cloud_path:
            serialized.point_cloud_path = None
        return serialized
