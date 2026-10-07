from datetime import datetime

from sqlmodel import Session, select

from backend.models.evidence_narrative import EvidenceNarrative


class EvidenceNarrativeRepository:
    @staticmethod
    def get_for_case(session: Session, case_id: str, language_code: str = "en") -> EvidenceNarrative | None:
        return session.exec(
            select(EvidenceNarrative).where(
                EvidenceNarrative.case_id == case_id,
                EvidenceNarrative.language_code == language_code,
            )
        ).first()

    @staticmethod
    def save(session: Session, narrative: EvidenceNarrative) -> EvidenceNarrative:
        narrative.updated_at = datetime.utcnow()
        session.add(narrative)
        session.commit()
        session.refresh(narrative)
        return narrative
