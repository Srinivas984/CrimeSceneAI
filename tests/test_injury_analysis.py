from pathlib import Path

from PIL import Image as PillowImage
from PIL import ImageDraw
from sqlmodel import Session, select

from backend.database.engine import engine
from backend.models.detection import Detection
from backend.models.image import Image
from backend.models.injury_analysis import GEOMETRY_OBSERVATION_DISCLAIMER, INJURY_TYPES, InjuryAnalysis


def _seed_detection(create_case, tmp_path: Path):
    source_path = tmp_path / "synthetic-region.png"
    source = PillowImage.new("RGB", (240, 160), color=(230, 230, 230))
    draw = ImageDraw.Draw(source)
    draw.rectangle((60, 50, 180, 100), fill=(20, 20, 20))
    source.save(source_path)

    case = create_case(status="COMPLETED", image_count=1)
    with Session(engine) as session:
        image = Image(
            case_id=case.id,
            file_name=source_path.name,
            file_path=str(source_path),
            file_type="image/png",
            file_size=source_path.stat().st_size,
        )
        session.add(image)
        session.flush()
        detection = Detection(
            case_id=case.id,
            image_id=image.id,
            object_name="Unknown",
            source_class="synthetic-region",
            confidence=0.9,
            bbox="[60, 50, 180, 100]",
        )
        session.add(detection)
        session.commit()
        session.refresh(detection)
        return case.id, image.id, detection.id


def test_injury_analysis_is_explicit_opt_in_and_returns_joined_source_data(client, create_case, tmp_path):
    case_id, image_id, detection_id = _seed_detection(create_case, tmp_path)

    before = client.get(f"/api/cases/{case_id}/injury-analysis")
    assert before.status_code == 200
    assert before.json()["items"] == []

    created = client.post(f"/api/detections/{detection_id}/injury-analysis")
    assert created.status_code == 201
    payload = created.json()

    assert payload["detection_id"] == detection_id
    assert payload["detection"]["id"] == detection_id
    assert payload["source_image"]["id"] == image_id
    assert payload["injury_type"] in INJURY_TYPES
    assert 0.0 <= payload["confidence"] <= 1.0
    assert payload["disclaimer"] == GEOMETRY_OBSERVATION_DISCLAIMER
    assert payload["measured_features"]["measurement_method"] == "rules-based contour geometry v1"
    assert "manner_of_death" not in payload
    assert "cause_of_death" not in payload
    assert "actor" not in payload

    listed = client.get(f"/api/cases/{case_id}/injury-analysis")
    assert listed.status_code == 200
    assert [item["id"] for item in listed.json()["items"]] == [payload["id"]]


def test_injury_analysis_persists_one_result_without_changing_detection(client, create_case, tmp_path):
    case_id, _image_id, detection_id = _seed_detection(create_case, tmp_path)

    first = client.post(f"/api/detections/{detection_id}/injury-analysis")
    second = client.post(f"/api/detections/{detection_id}/injury-analysis")
    assert first.status_code == 201
    assert second.status_code == 201
    assert first.json()["id"] == second.json()["id"]

    with Session(engine) as session:
        detection = session.get(Detection, detection_id)
        analyses = session.exec(select(InjuryAnalysis).where(InjuryAnalysis.detection_id == detection_id)).all()

    assert detection.object_name == "Unknown"
    assert detection.source_class == "synthetic-region"
    assert detection.confidence == 0.9
    assert detection.bbox == "[60, 50, 180, 100]"
    assert len(analyses) == 1
    assert analyses[0].disclaimer == GEOMETRY_OBSERVATION_DISCLAIMER
    assert client.get(f"/api/cases/{case_id}/injury-analysis").status_code == 200


def test_injury_analysis_routes_require_authentication(create_case, tmp_path):
    from fastapi.testclient import TestClient

    from backend.app import app

    case_id, _image_id, detection_id = _seed_detection(create_case, tmp_path)
    with TestClient(app) as unauthenticated:
        assert unauthenticated.get(f"/api/cases/{case_id}/injury-analysis").status_code == 401
        assert unauthenticated.post(f"/api/detections/{detection_id}/injury-analysis").status_code == 401
