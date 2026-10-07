from datetime import datetime
from uuid import uuid4

from sqlalchemy import CheckConstraint
from sqlmodel import Field, SQLModel


INJURY_TYPES = (
    "puncture/stab-pattern",
    "laceration",
    "gunshot-pattern",
    "blunt-trauma-pattern",
    "undetermined",
)

GEOMETRY_OBSERVATION_DISCLAIMER = (
    "This is a geometry-based observation only. Manner of death and causation "
    "determinations require a qualified medical examiner and full case context — "
    "this system does not make such determinations."
)


class InjuryAnalysis(SQLModel, table=True):
    """Optional, explicitly requested geometry observation for one detection."""

    __tablename__ = "injury_analysis"
    __table_args__ = (
        CheckConstraint(
            "injury_type IN ('puncture/stab-pattern', 'laceration', "
            "'gunshot-pattern', 'blunt-trauma-pattern', 'undetermined')",
            name="ck_injury_analysis_type",
        ),
        CheckConstraint("confidence >= 0 AND confidence <= 1", name="ck_injury_analysis_confidence"),
    )

    id: str = Field(default_factory=lambda: str(uuid4()), primary_key=True, index=True)
    detection_id: str = Field(foreign_key="detections.id", index=True, unique=True)
    injury_type: str = Field(default="undetermined", max_length=32)
    weapon_class_hint: str | None = Field(default=None, max_length=160)
    confidence: float = Field(default=0.0)
    measured_features: str = Field(default="{}")
    description: str
    disclaimer: str = Field(default=GEOMETRY_OBSERVATION_DISCLAIMER)
    created_at: datetime = Field(default_factory=datetime.utcnow, index=True)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
