import os
import shutil
import sys
import tempfile
import types
from io import BytesIO
from pathlib import Path

import pytest
from PIL import Image as PillowImage


TEST_DATA_DIRECTORY = Path(tempfile.mkdtemp(prefix="forensic-test-data-"))


def _detect_objects(_image_path: str, image_id: str) -> dict:
    return {
        "processed_image": f"/assets/processed/{image_id}.png",
        "detections": [{
            "class": "evidence-item",
            "confidence": 0.91,
            "bbox": "[1.0, 2.0, 3.0, 4.0]",
        }],
    }


def pytest_configure() -> None:
    os.environ["FORENSIC_DATA_DIRECTORY"] = str(TEST_DATA_DIRECTORY)
    os.environ["JWT_SECRET_KEY"] = "test-jwt-secret"
    os.environ["BOOTSTRAP_ADMIN_PASSWORD"] = "test-admin-password"

    detector = types.ModuleType("backend.detection.detector")
    detector.detect_objects = _detect_objects
    sys.modules["backend.detection.detector"] = detector


def pytest_unconfigure() -> None:
    shutil.rmtree(TEST_DATA_DIRECTORY, ignore_errors=True)


@pytest.fixture(autouse=True)
def isolated_database():
    from sqlmodel import SQLModel

    from backend.database.engine import create_database, engine

    SQLModel.metadata.drop_all(engine)
    create_database()
    yield
    SQLModel.metadata.drop_all(engine)


@pytest.fixture
def client():
    from fastapi.testclient import TestClient

    from backend.app import app

    with TestClient(app) as test_client:
        login = test_client.post("/api/auth/login", json={"username": "admin", "password": "test-admin-password"})
        test_client.headers.update({"Authorization": f"Bearer {login.json()['access_token']}"})
        yield test_client


@pytest.fixture
def valid_image_bytes() -> bytes:
    image = PillowImage.new("RGB", (16, 16), color=(32, 64, 96))
    buffer = BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()


@pytest.fixture
def create_case():
    from sqlmodel import Session

    from backend.database.engine import engine
    from backend.models.case import Case

    def factory(**overrides) -> Case:
        values = {"title": "Test investigation", "description": "Test evidence", **overrides}
        case = Case(**values)
        with Session(engine) as session:
            session.add(case)
            session.commit()
            session.refresh(case)
            return case

    return factory
