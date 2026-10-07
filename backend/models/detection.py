from datetime import datetime
from uuid import uuid4

from typing import TYPE_CHECKING, Optional

from sqlmodel import Field, Relationship, SQLModel

if TYPE_CHECKING:
    from backend.models.case import Case
    from backend.models.evidence_entity import EvidenceEntity
    from backend.models.image import Image


class Detection(SQLModel, table=True):
    __tablename__ = "detections"

    id: str = Field(
        default_factory=lambda: str(uuid4()),
        primary_key=True,
        index=True,
    )

    case_id: str = Field(
        foreign_key="cases.id",
        index=True,
    )

    image_id: str = Field(
        foreign_key="images.id",
        index=True,
    )

    # Observations are intentionally unlinked until an explicit, conservative
    # cross-image entity-linking pass has reliable reconstructed 3D support.
    entity_id: str | None = Field(
        default=None,
        foreign_key="evidence_entities.id",
        index=True,
    )

    object_name: str

    source_class: str | None = None

    confidence: float

    low_confidence: bool = Field(default=False, index=True)

    bbox: str | None = None

    processed_image: str | None = None

    created_at: datetime = Field(default_factory=datetime.utcnow)

    case: "Case" = Relationship(back_populates="detections")
    image: "Image" = Relationship(back_populates="detections")
    entity: Optional["EvidenceEntity"] = Relationship(back_populates="detections")
