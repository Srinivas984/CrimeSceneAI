"""add optional geometry-only injury analysis"""

from alembic import op
import sqlalchemy as sa


revision = "0006_injury_analysis"
down_revision = "0005_detection_confidence_triage"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "injury_analysis",
        sa.Column("id", sa.String(), nullable=False),
        sa.Column("detection_id", sa.String(), nullable=False),
        sa.Column("injury_type", sa.String(length=32), nullable=False, server_default="undetermined"),
        sa.Column("weapon_class_hint", sa.String(length=160), nullable=True),
        sa.Column("confidence", sa.Float(), nullable=False, server_default="0"),
        sa.Column("measured_features", sa.Text(), nullable=False, server_default="{}"),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("disclaimer", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.CheckConstraint(
            "injury_type IN ('puncture/stab-pattern', 'laceration', 'gunshot-pattern', 'blunt-trauma-pattern', 'undetermined')",
            name="ck_injury_analysis_type",
        ),
        sa.CheckConstraint("confidence >= 0 AND confidence <= 1", name="ck_injury_analysis_confidence"),
        sa.ForeignKeyConstraint(["detection_id"], ["detections.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("detection_id"),
    )
    op.create_index("ix_injury_analysis_detection_id", "injury_analysis", ["detection_id"])
    op.create_index("ix_injury_analysis_created_at", "injury_analysis", ["created_at"])


def downgrade() -> None:
    op.drop_index("ix_injury_analysis_created_at", table_name="injury_analysis")
    op.drop_index("ix_injury_analysis_detection_id", table_name="injury_analysis")
    op.drop_table("injury_analysis")
