from datetime import datetime
from uuid import uuid4

from typing import TYPE_CHECKING

from sqlmodel import Field, Relationship, SQLModel

if TYPE_CHECKING:
    from backend.models.case import Case
    from backend.models.detection import Detection


class Image(SQLModel, table=True):
    __tablename__ = "images"

    id: str = Field(
        default_factory=lambda: str(uuid4()),
        primary_key=True,
        index=True
    )

    case_id: str = Field(
        foreign_key="cases.id",
        index=True
    )

    file_name: str

    file_path: str

    file_type: str

    file_size: int

    uploaded_at: datetime = Field(default_factory=datetime.utcnow)

    case: "Case" = Relationship(back_populates="images")
    detections: list["Detection"] = Relationship(back_populates="image")
