from datetime import datetime
from typing import TYPE_CHECKING, Optional
from uuid import uuid4

from sqlalchemy import event
from sqlmodel import Field, Relationship, SQLModel

if TYPE_CHECKING:
    from backend.models.detection import Detection
    from backend.models.evidence_entity import EvidenceEntity
    from backend.models.image import Image
    from backend.models.reconstruction import Reconstruction


class Case(SQLModel, table=True):
    __tablename__ = "cases"

    id: str = Field(
        default_factory=lambda: str(uuid4()),
        primary_key=True,
        index=True
    )

    title: str

    description: Optional[str] = None

    status: str = Field(default="UPLOADED", index=True)

    image_count: int = Field(default=0)

    created_at: datetime = Field(default_factory=datetime.utcnow, index=True)

    updated_at: datetime = Field(default_factory=datetime.utcnow)

    images: list["Image"] = Relationship(back_populates="case", sa_relationship_kwargs={"cascade": "all, delete-orphan"})
    detections: list["Detection"] = Relationship(back_populates="case", sa_relationship_kwargs={"cascade": "all, delete-orphan"})
    evidence_entities: list["EvidenceEntity"] = Relationship(back_populates="case", sa_relationship_kwargs={"cascade": "all, delete-orphan"})
    reconstruction: Optional["Reconstruction"] = Relationship(back_populates="case", sa_relationship_kwargs={"cascade": "all, delete-orphan", "uselist": False})


@event.listens_for(Case, "before_update")
def update_case_timestamp(mapper, connection, target):
    target.updated_at = datetime.utcnow()
