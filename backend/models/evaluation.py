from datetime import datetime
from uuid import uuid4

from sqlmodel import Field, SQLModel


class CaseEvaluation(SQLModel, table=True):
    __tablename__ = "case_evaluations"
    id: str = Field(default_factory=lambda: str(uuid4()), primary_key=True)
    case_id: str = Field(foreign_key="cases.id", index=True, unique=True)
    upload_duration_seconds: float | None = None
    yolo_duration_seconds: float | None = None
    colmap_duration_seconds: float | None = None
    graph_duration_seconds: float | None = None
    ai_duration_seconds: float | None = None
    pdf_duration_seconds: float | None = None
    total_processing_seconds: float | None = None
    registered_images: int = 0
    sparse_points: int = 0
    dense_points: int = 0
    point_cloud_size_bytes: int = 0
    reconstruction_status: str = Field(default="PENDING", index=True)
    reconstruction_success: bool = False
    reasoning_latency_seconds: float | None = None
    evidence_coverage: float | None = None
    grounded_statement_count: int = 0
    rejected_statement_count: int = 0
    average_confidence: float | None = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow, index=True)
