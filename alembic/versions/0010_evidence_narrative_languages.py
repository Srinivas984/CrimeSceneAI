"""store cached evidence narratives by output language"""

from alembic import op
import sqlalchemy as sa


revision = "0010_evidence_narrative_languages"
down_revision = "0009_evidence_entities"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # SQLite cannot drop the legacy unnamed UNIQUE(case_id) constraint in place.
    # Rebuild this small cache table while preserving every existing English row.
    op.drop_index("ix_evidence_narratives_created_at", table_name="evidence_narratives")
    op.drop_index("ix_evidence_narratives_status", table_name="evidence_narratives")
    op.drop_index("ix_evidence_narratives_case_id", table_name="evidence_narratives")
    op.rename_table("evidence_narratives", "evidence_narratives_legacy")
    op.create_table(
        "evidence_narratives",
        sa.Column("id", sa.String(), nullable=False),
        sa.Column("case_id", sa.String(), nullable=False),
        sa.Column("language_code", sa.String(length=8), nullable=False, server_default="en"),
        sa.Column("status", sa.String(length=16), nullable=False, server_default="COMPLETED"),
        sa.Column("provider", sa.String(length=64), nullable=False, server_default="openai-api-grounded"),
        sa.Column("model", sa.String(length=160), nullable=True),
        sa.Column("prompt_version", sa.String(length=64), nullable=False, server_default="evidence-narrative-v1"),
        sa.Column("input_hash", sa.String(length=64), nullable=False),
        sa.Column("narrative", sa.Text(), nullable=True),
        sa.Column("citation_map_json", sa.Text(), nullable=False, server_default="{}"),
        sa.Column("blocked_reason", sa.String(length=500), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.CheckConstraint("status IN ('COMPLETED', 'BLOCKED')", name="ck_evidence_narrative_status"),
        sa.ForeignKeyConstraint(["case_id"], ["cases.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("case_id", "language_code", name="uq_evidence_narratives_case_language"),
    )
    op.execute(
        "INSERT INTO evidence_narratives "
        "(id, case_id, language_code, status, provider, model, prompt_version, input_hash, narrative, citation_map_json, blocked_reason, created_at, updated_at) "
        "SELECT id, case_id, 'en', status, provider, model, prompt_version, input_hash, narrative, citation_map_json, blocked_reason, created_at, updated_at "
        "FROM evidence_narratives_legacy"
    )
    op.drop_table("evidence_narratives_legacy")
    op.create_index("ix_evidence_narratives_case_id", "evidence_narratives", ["case_id"])
    op.create_index("ix_evidence_narratives_language_code", "evidence_narratives", ["language_code"])
    op.create_index("ix_evidence_narratives_status", "evidence_narratives", ["status"])
    op.create_index("ix_evidence_narratives_created_at", "evidence_narratives", ["created_at"])


def downgrade() -> None:
    op.drop_index("ix_evidence_narratives_created_at", table_name="evidence_narratives")
    op.drop_index("ix_evidence_narratives_status", table_name="evidence_narratives")
    op.drop_index("ix_evidence_narratives_language_code", table_name="evidence_narratives")
    op.drop_index("ix_evidence_narratives_case_id", table_name="evidence_narratives")
    op.drop_table("evidence_narratives")
