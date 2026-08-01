"""case evaluation and benchmark metrics"""

from alembic import op
from sqlalchemy import text

revision = "0003_case_evaluations"
down_revision = "0002_processing_jobs"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(text("CREATE TABLE IF NOT EXISTS case_evaluations (id VARCHAR PRIMARY KEY, case_id VARCHAR NOT NULL UNIQUE, upload_duration_seconds FLOAT, yolo_duration_seconds FLOAT, colmap_duration_seconds FLOAT, graph_duration_seconds FLOAT, ai_duration_seconds FLOAT, pdf_duration_seconds FLOAT, total_processing_seconds FLOAT, registered_images INTEGER NOT NULL DEFAULT 0, sparse_points INTEGER NOT NULL DEFAULT 0, dense_points INTEGER NOT NULL DEFAULT 0, point_cloud_size_bytes INTEGER NOT NULL DEFAULT 0, reconstruction_status VARCHAR NOT NULL DEFAULT 'PENDING', reconstruction_success BOOLEAN NOT NULL DEFAULT 0, reasoning_latency_seconds FLOAT, evidence_coverage FLOAT, grounded_statement_count INTEGER NOT NULL DEFAULT 0, rejected_statement_count INTEGER NOT NULL DEFAULT 0, average_confidence FLOAT, created_at DATETIME NOT NULL, updated_at DATETIME NOT NULL, FOREIGN KEY(case_id) REFERENCES cases(id))"))
    op.execute(text("CREATE INDEX IF NOT EXISTS ix_case_evaluations_case_id ON case_evaluations (case_id)")); op.execute(text("CREATE INDEX IF NOT EXISTS ix_case_evaluations_updated_at ON case_evaluations (updated_at)"))


def downgrade() -> None:
    op.execute(text("DROP TABLE IF EXISTS case_evaluations"))
