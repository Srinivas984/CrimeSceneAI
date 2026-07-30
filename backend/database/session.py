from sqlmodel import Session

from backend.database.engine import engine


def get_session():
    """
    FastAPI dependency that provides a database session.
    """
    with Session(engine) as session:
        yield session