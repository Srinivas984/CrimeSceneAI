from datetime import datetime
from uuid import uuid4

from sqlmodel import Field, SQLModel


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
    )

    status: str

    model_path: str | None = None

    point_cloud_path: str | None = None

    mesh_path: str | None = None

    error: str | None = None

    created_at: datetime = Field(default_factory=datetime.utcnow)

    updated_at: datetime = Field(default_factory=datetime.utcnow)