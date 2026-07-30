from typing import List, Optional

from sqlmodel import Session, select

from backend.models.case import Case
from backend.models.detection import Detection
from backend.models.image import Image
from backend.models.reconstruction import Reconstruction


class CaseRepository:
    """
    Handles all database operations related to forensic cases.
    """

    @staticmethod
    def get_all_cases(session: Session) -> List[Case]:
        statement = (
            select(Case)
            .order_by(Case.created_at.desc())
        )
        return list(session.exec(statement).all())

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
        )

        return list(session.exec(statement).all())

    @staticmethod
    def get_detections(
        session: Session,
        case_id: str
    ) -> List[Detection]:

        statement = (
            select(Detection)
            .where(Detection.case_id == case_id)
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