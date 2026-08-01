from datetime import datetime
from uuid import uuid4

from sqlalchemy import event
from sqlmodel import Field, SQLModel


class Dataset(SQLModel, table=True):
    __tablename__ = "datasets"

    id: str = Field(default_factory=lambda: str(uuid4()), primary_key=True, index=True)
    name: str = Field(index=True)
    description: str | None = None
    format: str = Field(default="CUSTOM_JSON", index=True)
    storage_path: str | None = None
    source_file_name: str | None = None
    total_images: int = Field(default=0)
    total_annotations: int = Field(default=0)
    class_distribution: str = Field(default="{}")
    split_distribution: str = Field(default="{}")
    size_bytes: int = Field(default=0)
    validation_report: str = Field(default="{}")
    validation_status: str = Field(default="PENDING", index=True)
    created_at: datetime = Field(default_factory=datetime.utcnow, index=True)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


@event.listens_for(Dataset, "before_update")
def update_dataset_timestamp(mapper, connection, target):
    target.updated_at = datetime.utcnow()
