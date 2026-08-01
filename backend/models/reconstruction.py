from datetime import datetime
from uuid import uuid4

from typing import TYPE_CHECKING

from sqlalchemy import event
from sqlmodel import Field, Relationship, SQLModel

if TYPE_CHECKING:
    from backend.models.case import Case


class Reconstruction(SQLModel, table=True):
    __tablename__ = "reconstructions"

    id: str = Field(
        default_factory=lambda: str(uuid4()),
        primary_key=True,
        index=True,
    )

    case_id: str = Field(
        foreign_key="cases.id",
        index=True,
        unique=True,
    )

    status: str

    model_path: str | None = None

    sparse_path: str | None = None

    dense_path: str | None = None

    point_cloud_path: str | None = None

    mesh_path: str | None = None

    error: str | None = None

    created_at: datetime = Field(default_factory=datetime.utcnow)

    updated_at: datetime = Field(default_factory=datetime.utcnow)

    case: "Case" = Relationship(back_populates="reconstruction")


@event.listens_for(Reconstruction, "before_update")
def update_reconstruction_timestamp(mapper, connection, target):
    target.updated_at = datetime.utcnow()
