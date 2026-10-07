from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class CaseRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    title: str
    description: str | None
    status: str
    image_count: int
    created_at: datetime
    updated_at: datetime


class ImageRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    case_id: str
    file_name: str
    file_type: str
    file_size: int
    uploaded_at: datetime


class DetectionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    case_id: str
    image_id: str
    object_name: str
    source_class: str | None = None
    confidence: float
    low_confidence: bool
    bbox: str | None
    processed_image: str | None
    created_at: datetime


class ReconstructionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    case_id: str
    status: str
    model_path: str | None = None
    sparse_path: str | None = None
    dense_path: str | None = None
    point_cloud_path: str | None = None
    mesh_path: str | None = None
    error: str | None = None
    created_at: datetime
    updated_at: datetime


class CaseValidationRead(BaseModel):
    status: str
    is_showcase_ready: bool
    issues: list[str]
    image_count: int
    detection_count: int
    confirmed_detection_count: int
    low_confidence_detection_count: int
    graph_node_count: int
    reconstruction_status: str | None
    reasoning_available: bool


class CaseDetailRead(BaseModel):
    case: CaseRead
    images: list[ImageRead]
    detections: list[DetectionRead]
    reconstruction: ReconstructionRead | None
    validation: CaseValidationRead


class UploadDetectionRead(BaseModel):
    image: str
    objects: list[dict[str, object]]
    processed_image: str | None


class UploadResponse(BaseModel):
    message: str
    case_id: str
    images_uploaded: int
    detections: list[UploadDetectionRead]
    reconstruction: ReconstructionRead | None
    job_id: str | None = None
    job_status: str | None = None


class DatasetCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    description: str | None = Field(default=None, max_length=1000)
    format: str = Field(default="CUSTOM_JSON", min_length=1, max_length=32)


class DatasetRead(BaseModel):
    id: str
    name: str
    description: str | None
    format: str
    source_file_name: str | None
    total_images: int
    total_annotations: int
    class_distribution: dict[str, int]
    split_distribution: dict[str, int]
    size_bytes: int
    validation_status: str
    created_at: datetime
    updated_at: datetime


class DatasetDetailRead(DatasetRead):
    validation_report: dict[str, object]


class EvidenceClassRead(BaseModel):
    id: str
    name: str
    aliases: list[str]
