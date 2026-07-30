from pathlib import Path

from sqlmodel import SQLModel, create_engine

# Import ALL models so SQLModel can create their tables
# Do not remove these imports even if your IDE marks them as unused.
from backend.models.case import Case
from backend.models.image import Image
from backend.models.detection import Detection
from backend.models.reconstruction import Reconstruction

# Create the database directory if it doesn't exist
DB_DIRECTORY = Path("data/database")
DB_DIRECTORY.mkdir(parents=True, exist_ok=True)

# SQLite database file
DATABASE_URL = f"sqlite:///{DB_DIRECTORY / 'forensic.db'}"

# SQLModel engine
engine = create_engine(
    DATABASE_URL,
    echo=False,
    connect_args={"check_same_thread": False},
)


def create_database():
    """
    Create all database tables.
    """
    SQLModel.metadata.create_all(engine)