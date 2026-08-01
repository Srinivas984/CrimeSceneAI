from datetime import datetime
from uuid import uuid4

from sqlmodel import Field, SQLModel


class ProcessingJob(SQLModel, table=True):
    __tablename__ = "processing_jobs"
    id: str = Field(default_factory=lambda: str(uuid4()), primary_key=True, index=True)
    case_id: str = Field(foreign_key="cases.id", index=True, unique=True)
    status: str = Field(default="QUEUED", index=True)
    progress: int = Field(default=0)
    current_stage: str | None = None
    retry_count: int = Field(default=0)
    cancel_requested: bool = Field(default=False, index=True)
    error: str | None = None
    created_at: datetime = Field(default_factory=datetime.utcnow, index=True)
    started_at: datetime | None = None
    completed_at: datetime | None = None
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class JobStage(SQLModel, table=True):
    __tablename__ = "job_stages"
    id: str = Field(default_factory=lambda: str(uuid4()), primary_key=True)
    job_id: str = Field(foreign_key="processing_jobs.id", index=True)
    name: str = Field(index=True)
    status: str = Field(default="PENDING")
    percentage: int = Field(default=0)
    started_at: datetime | None = None
    completed_at: datetime | None = None
    duration_seconds: float | None = None
    error: str | None = None


class JobLog(SQLModel, table=True):
    __tablename__ = "job_logs"
    id: str = Field(default_factory=lambda: str(uuid4()), primary_key=True)
    job_id: str = Field(foreign_key="processing_jobs.id", index=True)
    level: str = Field(default="INFO", index=True)
    message: str
    created_at: datetime = Field(default_factory=datetime.utcnow, index=True)
