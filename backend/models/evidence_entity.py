from datetime import datetime
from typing import TYPE_CHECKING
from uuid import uuid4

from sqlalchemy import CheckConstraint
from sqlmodel import Field, Relationship, SQLModel


EVIDENCE_ENTITY_STATUSES = (
    "auto_linked",
    "unlinked",
    "needs_review",
)


if TYPE_CHECKING:
    from backend.models.case import Case
    from backend.models.detection import Detection


class EvidenceEntity(SQLModel, table=True):
    """Canonical physical-evidence candidate supported by one or more observations."""

    __tablename__ = "evidence_entities"
    __table_args__ = (
        CheckConstraint(
            "status IN ('auto_linked', 'unlinked', 'needs_review')",
            name="ck_evidence_entities_status",
        ),
    )

    id: str = Field(default_factory=lambda: str(uuid4()), primary_key=True, index=True)
    case_id: str = Field(foreign_key="cases.id", index=True)
    canonical_class: str = Field(index=True, max_length=160)
    status: str = Field(default="unlinked", index=True, max_length=32)
    created_at: datetime = Field(default_factory=datetime.utcnow, index=True)

    case: "Case" = Relationship(back_populates="evidence_entities")
    detections: list["Detection"] = Relationship(back_populates="entity")
