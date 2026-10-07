"""add canonical evidence entities without linking historical observations"""

from alembic import op
import sqlalchemy as sa


revision = "0009_evidence_entities"
down_revision = "0008_evidence_narrative_citation_map"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "evidence_entities",
        sa.Column("id", sa.String(), nullable=False),
        sa.Column("case_id", sa.String(), nullable=False),
        sa.Column("canonical_class", sa.String(length=160), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="unlinked"),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.CheckConstraint(
            "status IN ('auto_linked', 'unlinked', 'needs_review')",
            name="ck_evidence_entities_status",
        ),
        sa.ForeignKeyConstraint(["case_id"], ["cases.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_evidence_entities_case_id", "evidence_entities", ["case_id"])
    op.create_index("ix_evidence_entities_canonical_class", "evidence_entities", ["canonical_class"])
    op.create_index("ix_evidence_entities_status", "evidence_entities", ["status"])
    op.create_index("ix_evidence_entities_created_at", "evidence_entities", ["created_at"])

    # Nullable by design: this migration must not infer or alter any existing
    # observation-to-entity relationship.
    with op.batch_alter_table("detections") as batch_op:
        batch_op.add_column(sa.Column("entity_id", sa.String(), nullable=True))
        batch_op.create_foreign_key(
            "fk_detections_entity_id_evidence_entities",
            "evidence_entities",
            ["entity_id"],
            ["id"],
        )
        batch_op.create_index("ix_detections_entity_id", ["entity_id"])


def downgrade() -> None:
    with op.batch_alter_table("detections") as batch_op:
        batch_op.drop_index("ix_detections_entity_id")
        batch_op.drop_constraint("fk_detections_entity_id_evidence_entities", type_="foreignkey")
        batch_op.drop_column("entity_id")

    op.drop_index("ix_evidence_entities_created_at", table_name="evidence_entities")
    op.drop_index("ix_evidence_entities_status", table_name="evidence_entities")
    op.drop_index("ix_evidence_entities_canonical_class", table_name="evidence_entities")
    op.drop_index("ix_evidence_entities_case_id", table_name="evidence_entities")
    op.drop_table("evidence_entities")
