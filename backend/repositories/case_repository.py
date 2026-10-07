from typing import List, Optional

from sqlalchemy import or_
from sqlmodel import Session, select

from backend.models.case import Case
from backend.models.detection import Detection
from backend.models.image import Image
from backend.models.reconstruction import Reconstruction
from backend.config.settings import FORENSIC_DETECTION_MIN_CONFIDENCE


class CaseRepository:
    """
    Handles all database operations related to forensic cases.
    """

    @staticmethod
    def get_all_cases(session: Session, page: int | None = None, page_size: int = 25, sort: str = "created_at", order: str = "desc") -> tuple[List[Case], int]:
        columns = {"created_at": Case.created_at, "updated_at": Case.updated_at, "id": Case.id, "status": Case.status}
        column = columns.get(sort, Case.created_at)
        statement = select(Case).order_by(column.asc() if order.lower() == "asc" else column.desc())
        total = len(session.exec(select(Case.id)).all())
        if page is not None:
            statement = statement.offset((page - 1) * page_size).limit(page_size)
        return list(session.exec(statement).all()), total

    @staticmethod
    def get_case_by_id(
        session: Session,
        case_id: str
    ) -> Optional[Case]:

        return session.get(Case, case_id)

    @staticmethod
    def get_images(
        session: Session,
        case_id: str
    ) -> List[Image]:

        statement = (
            select(Image)
            .where(Image.case_id == case_id)
            .order_by(Image.uploaded_at.asc())
        )

        return list(session.exec(statement).all())

    @staticmethod
    def get_detections(
        session: Session,
        case_id: str,
        include_low_confidence: bool = False,
    ) -> List[Detection]:

        statement = (
            select(Detection)
            .where(Detection.case_id == case_id)
            .order_by(Detection.created_at.asc())
        )

        if not include_low_confidence:
            statement = statement.where(
                ~or_(Detection.low_confidence.is_(True), Detection.confidence < FORENSIC_DETECTION_MIN_CONFIDENCE),
            )

        return list(session.exec(statement).all())

    @staticmethod
    def get_reconstruction(
        session: Session,
        case_id: str
    ) -> Optional[Reconstruction]:

        statement = (
            select(Reconstruction)
            .where(Reconstruction.case_id == case_id)
        )

        return session.exec(statement).first()

    @staticmethod
    def add_case(session: Session, case: Case) -> None:
        session.add(case)

    @staticmethod
    def add_image(session: Session, image: Image) -> None:
        session.add(image)

    @staticmethod
    def add_detection(session: Session, detection: Detection) -> None:
        session.add(detection)

    @staticmethod
    def add_reconstruction(session: Session, reconstruction: Reconstruction) -> None:
        session.add(reconstruction)
