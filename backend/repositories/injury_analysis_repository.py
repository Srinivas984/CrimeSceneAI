from sqlmodel import Session, select

from backend.models.injury_analysis import InjuryAnalysis


class InjuryAnalysisRepository:
    @staticmethod
    def get_for_detection(session: Session, detection_id: str) -> InjuryAnalysis | None:
        return session.exec(select(InjuryAnalysis).where(InjuryAnalysis.detection_id == detection_id)).first()

    @staticmethod
    def list_for_case(session: Session, case_id: str) -> list[InjuryAnalysis]:
        from backend.models.detection import Detection

        statement = (
            select(InjuryAnalysis)
            .join(Detection, InjuryAnalysis.detection_id == Detection.id)
            .where(Detection.case_id == case_id)
            .order_by(InjuryAnalysis.created_at.asc())
        )
        return list(session.exec(statement).all())

    @staticmethod
    def save(session: Session, analysis: InjuryAnalysis) -> InjuryAnalysis:
        session.add(analysis)
        session.commit()
        session.refresh(analysis)
        return analysis
