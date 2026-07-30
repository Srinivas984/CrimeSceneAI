from datetime import datetime
from typing import Optional
from uuid import uuid4

from sqlmodel import Field, SQLModel


class Case(SQLModel, table=True):
    __tablename__ = "cases"

    id: str = Field(
        default_factory=lambda: str(uuid4()),
        primary_key=True,
        index=True
    )

    title: str

    description: Optional[str] = None

    status: str = Field(default="UPLOADED")

    image_count: int = Field(default=0)

    created_at: datetime = Field(default_factory=datetime.utcnow)

    updated_at: datetime = Field(default_factory=datetime.utcnow)