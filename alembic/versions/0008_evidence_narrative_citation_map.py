"""store human-readable narrative citation references"""

from alembic import op
import sqlalchemy as sa


revision = "0008_evidence_narrative_citation_map"
down_revision = "0007_evidence_narratives"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "evidence_narratives",
        sa.Column("citation_map_json", sa.Text(), nullable=False, server_default="{}"),
    )


def downgrade() -> None:
    op.drop_column("evidence_narratives", "citation_map_json")
