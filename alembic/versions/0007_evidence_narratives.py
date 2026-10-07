"""add cached safety-validated evidence narratives"""

from alembic import op
import sqlalchemy as sa


revision = "0007_evidence_narratives"
down_revision = "0006_injury_analysis"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "evidence_narratives",
        sa.Column("id", sa.String(), nullable=False),
        sa.Column("case_id", sa.String(), nullable=False),
        sa.Column("status", sa.String(length=16), nullable=False, server_default="COMPLETED"),
        sa.Column("provider", sa.String(length=64), nullable=False, server_default="openai-api-grounded"),
        sa.Column("model", sa.String(length=160), nullable=True),
        sa.Column("prompt_version", sa.String(length=64), nullable=False, server_default="evidence-narrative-v1"),
        sa.Column("input_hash", sa.String(length=64), nullable=False),
        sa.Column("narrative", sa.Text(), nullable=True),
        sa.Column("blocked_reason", sa.String(length=500), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.CheckConstraint("status IN ('COMPLETED', 'BLOCKED')", name="ck_evidence_narrative_status"),
        sa.ForeignKeyConstraint(["case_id"], ["cases.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("case_id"),
    )
    op.create_index("ix_evidence_narratives_case_id", "evidence_narratives", ["case_id"])
    op.create_index("ix_evidence_narratives_status", "evidence_narratives", ["status"])
    op.create_index("ix_evidence_narratives_created_at", "evidence_narratives", ["created_at"])


def downgrade() -> None:
    op.drop_index("ix_evidence_narratives_created_at", table_name="evidence_narratives")
    op.drop_index("ix_evidence_narratives_status", table_name="evidence_narratives")
    op.drop_index("ix_evidence_narratives_case_id", table_name="evidence_narratives")
    op.drop_table("evidence_narratives")
