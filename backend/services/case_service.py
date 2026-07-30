from sqlmodel import Session

from backend.repositories.case_repository import CaseRepository


class CaseService:

    @staticmethod
    def get_all_cases(session: Session):

        cases = CaseRepository.get_all_cases(session)

        return cases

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

        return {
            "case": case,
            "images": images,
            "detections": detections,
            "reconstruction": reconstruction,
        }