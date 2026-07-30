from datetime import datetime
from uuid import uuid4

from sqlmodel import Field, SQLModel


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