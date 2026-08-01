from sqlmodel import Session, select

from backend.models.investigation import Investigation


class InvestigationRepository:
    @staticmethod
    def add(session: Session, investigation: Investigation) -> None:
        session.add(investigation)

    @staticmethod
    def get_latest(session: Session, case_id: str) -> Investigation | None:
        statement = select(Investigation).where(Investigation.case_id == case_id).order_by(Investigation.created_at.desc())
        return session.exec(statement).first()

    @staticmethod
    def list_for_case(session: Session, case_id: str, page: int, page_size: int, order: str) -> tuple[list[Investigation], int]:
        statement = select(Investigation).where(Investigation.case_id == case_id).order_by(Investigation.created_at.asc() if order == "asc" else Investigation.created_at.desc())
        total = len(session.exec(select(Investigation.id).where(Investigation.case_id == case_id)).all())
        return list(session.exec(statement.offset((page - 1) * page_size).limit(page_size)).all()), total
