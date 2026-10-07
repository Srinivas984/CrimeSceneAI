"""persist evidence coordinate provenance"""

from alembic import op
from sqlalchemy import inspect, text


revision = "0004_evidence_coordinate_provenance"
down_revision = "0003_case_evaluations"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    columns = {column["name"] for column in inspect(bind).get_columns("evidence_graph_nodes")}
    if "coordinate_source" not in columns:
        bind.execute(text("ALTER TABLE evidence_graph_nodes ADD COLUMN coordinate_source VARCHAR NOT NULL DEFAULT 'image_plane_fallback'"))
    if "coordinate_confidence" not in columns:
        bind.execute(text("ALTER TABLE evidence_graph_nodes ADD COLUMN coordinate_confidence FLOAT NOT NULL DEFAULT 0"))
    bind.execute(text("CREATE INDEX IF NOT EXISTS ix_evidence_graph_nodes_coordinate_source ON evidence_graph_nodes (coordinate_source)"))


def downgrade() -> None:
    op.execute(text("DROP INDEX IF EXISTS ix_evidence_graph_nodes_coordinate_source"))
