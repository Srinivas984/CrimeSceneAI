"""production integrity baseline"""

from alembic import op
from sqlalchemy import inspect, text
from sqlmodel import SQLModel
import backend.database.engine  # noqa: F401


revision = "0001_production_hardening"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    SQLModel.metadata.create_all(bind)
    inspector = inspect(bind)
    reconstruction_columns = {column["name"] for column in inspector.get_columns("reconstructions")}
    for name in ("sparse_path", "dense_path"):
        if name not in reconstruction_columns:
            bind.execute(text(f"ALTER TABLE reconstructions ADD COLUMN {name} VARCHAR"))
    detection_columns = {column["name"] for column in inspector.get_columns("detections")}
    if "source_class" not in detection_columns:
        bind.execute(text("ALTER TABLE detections ADD COLUMN source_class VARCHAR"))
    bind.execute(text("CREATE UNIQUE INDEX IF NOT EXISTS uq_reconstructions_case_id ON reconstructions (case_id)"))
    bind.execute(text("CREATE UNIQUE INDEX IF NOT EXISTS uq_evidence_graphs_case_id ON evidence_graphs (case_id)"))
    for statement in (
        "CREATE INDEX IF NOT EXISTS idx_cases_status_created ON cases (status, created_at DESC)",
        "CREATE INDEX IF NOT EXISTS idx_images_case_uploaded ON images (case_id, uploaded_at ASC)",
        "CREATE INDEX IF NOT EXISTS idx_detections_case_created ON detections (case_id, created_at ASC)",
        "CREATE INDEX IF NOT EXISTS idx_datasets_format_created ON datasets (format, created_at DESC)",
        "CREATE INDEX IF NOT EXISTS idx_evidence_graphs_case_created ON evidence_graphs (case_id, created_at DESC)",
        "CREATE INDEX IF NOT EXISTS idx_evidence_nodes_graph_cluster ON evidence_graph_nodes (graph_id, cluster_id)",
        "CREATE INDEX IF NOT EXISTS idx_evidence_relationships_graph_type ON evidence_graph_relationships (graph_id, relationship)",
    ):
        bind.execute(text(statement))


def downgrade() -> None:
    bind = op.get_bind()
    bind.execute(text("DROP INDEX IF EXISTS uq_reconstructions_case_id"))
    bind.execute(text("DROP INDEX IF EXISTS uq_evidence_graphs_case_id"))
