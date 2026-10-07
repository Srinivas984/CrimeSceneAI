from pathlib import Path

from sqlalchemy import event
from sqlmodel import SQLModel, create_engine

from backend.config.settings import DATABASE_DIRECTORY

# Import ALL models so SQLModel can create their tables
# Do not remove these imports even if your IDE marks them as unused.
from backend.models.case import Case
from backend.models.image import Image
from backend.models.detection import Detection
from backend.models.evidence_entity import EvidenceEntity
from backend.models.reconstruction import Reconstruction
from backend.models.dataset import Dataset
from backend.models.evidence_graph import EvidenceGraph, EvidenceGraphNode, EvidenceGraphRelationship
from backend.models.investigation import Investigation
from backend.models.user import User
from backend.models.job import ProcessingJob, JobStage, JobLog
from backend.models.evaluation import CaseEvaluation
from backend.models.injury_analysis import InjuryAnalysis
from backend.models.evidence_narrative import EvidenceNarrative

# Create the database directory if it doesn't exist
DB_DIRECTORY = DATABASE_DIRECTORY
DB_DIRECTORY.mkdir(parents=True, exist_ok=True)

# SQLite database file
DATABASE_URL = f"sqlite:///{DB_DIRECTORY / 'forensic.db'}"

# SQLModel engine
engine = create_engine(
    DATABASE_URL,
    echo=False,
    connect_args={"check_same_thread": False},
)


@event.listens_for(engine, "connect")
def enable_foreign_keys(dbapi_connection, connection_record):
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


def create_database():
    """Create tables for isolated tests only; production uses Alembic."""
    SQLModel.metadata.create_all(engine)
