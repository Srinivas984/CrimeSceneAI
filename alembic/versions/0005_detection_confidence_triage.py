"""persist low-confidence detector triage"""

from alembic import op
from sqlalchemy import inspect, text


revision = "0005_detection_confidence_triage"
down_revision = "0004_evidence_coordinate_provenance"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    columns = {column["name"] for column in inspect(bind).get_columns("detections")}
    if "low_confidence" not in columns:
        bind.execute(text("ALTER TABLE detections ADD COLUMN low_confidence BOOLEAN NOT NULL DEFAULT 0"))

    # Backfill only the new triage value. Original classes, confidence, geometry,
    # source-image linkage, and case linkage are never modified.
    bind.execute(text("UPDATE detections SET low_confidence = 1 WHERE confidence < 0.55"))
    bind.execute(text("CREATE INDEX IF NOT EXISTS ix_detections_low_confidence ON detections (low_confidence)"))


def downgrade() -> None:
    op.execute(text("DROP INDEX IF EXISTS ix_detections_low_confidence"))
