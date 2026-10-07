from datetime import datetime
from uuid import uuid4

from sqlalchemy import CheckConstraint, UniqueConstraint
from sqlmodel import Field, SQLModel


NARRATIVE_DISCLAIMER = (
    "This narrative summarizes recorded evidence only. Repeated observations are not a confirmed count "
    "of distinct physical objects. It is not a determination of the crime, "
    "manner of death, or how the event occurred — that requires a qualified investigator and full case context."
)


class EvidenceNarrative(SQLModel, table=True):
    """One cached, safety-validated LLM narrative per case and output language."""

    __tablename__ = "evidence_narratives"
    __table_args__ = (
        CheckConstraint("status IN ('COMPLETED', 'BLOCKED')", name="ck_evidence_narrative_status"),
        UniqueConstraint("case_id", "language_code", name="uq_evidence_narratives_case_language"),
    )

    id: str = Field(default_factory=lambda: str(uuid4()), primary_key=True, index=True)
    case_id: str = Field(foreign_key="cases.id", index=True)
    language_code: str = Field(default="en", max_length=8, index=True)
    status: str = Field(default="COMPLETED", max_length=16, index=True)
    provider: str = Field(default="openai-api-grounded", max_length=64)
    model: str | None = Field(default=None, max_length=160)
    prompt_version: str = Field(default="evidence-narrative-v1", max_length=64)
    input_hash: str = Field(max_length=64)
    narrative: str | None = None
    citation_map_json: str = Field(default="{}")
    blocked_reason: str | None = Field(default=None, max_length=500)
    created_at: datetime = Field(default_factory=datetime.utcnow, index=True)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
