from datetime import datetime
from uuid import uuid4

from sqlalchemy import event
from sqlmodel import Field, SQLModel


class EvidenceGraph(SQLModel, table=True):
    __tablename__ = "evidence_graphs"

    id: str = Field(default_factory=lambda: str(uuid4()), primary_key=True, index=True)
    case_id: str = Field(foreign_key="cases.id", index=True, unique=True)
    statistics: str = Field(default="{}")
    timeline: str = Field(default="[]")
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class EvidenceGraphNode(SQLModel, table=True):
    __tablename__ = "evidence_graph_nodes"

    id: str = Field(default_factory=lambda: str(uuid4()), primary_key=True, index=True)
    graph_id: str = Field(foreign_key="evidence_graphs.id", index=True)
    detection_id: str | None = Field(default=None, foreign_key="detections.id", index=True)
    evidence_class: str
    original_detector_class: str
    confidence: float
    bounding_box: str | None = None
    source_image: str | None = None
    source_image_id: str | None = None
    coordinate_x: float | None = None
    coordinate_y: float | None = None
    coordinate_z: float | None = None
    coordinate_source: str = Field(default="image_plane_fallback", index=True)
    coordinate_confidence: float = Field(default=0.0)
    cluster_id: str | None = Field(default=None, index=True)
    metadata_json: str = Field(default="{}")


class EvidenceGraphRelationship(SQLModel, table=True):
    __tablename__ = "evidence_graph_relationships"

    id: str = Field(default_factory=lambda: str(uuid4()), primary_key=True, index=True)
    graph_id: str = Field(foreign_key="evidence_graphs.id", index=True)
    source_node_id: str = Field(foreign_key="evidence_graph_nodes.id", index=True)
    target_node_id: str = Field(foreign_key="evidence_graph_nodes.id", index=True)
    relationship: str = Field(index=True)
    distance: float | None = None
    confidence: float
    same_image: bool = Field(default=False, index=True)
    metadata_json: str = Field(default="{}")


@event.listens_for(EvidenceGraph, "before_update")
def update_graph_timestamp(mapper, connection, target):
    target.updated_at = datetime.utcnow()
