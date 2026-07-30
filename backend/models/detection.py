from datetime import datetime
from uuid import uuid4

from sqlmodel import Field, SQLModel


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

    object_name: str

    confidence: float

    bbox: str | None = None

    processed_image: str | None = None

    created_at: datetime = Field(default_factory=datetime.utcnow)