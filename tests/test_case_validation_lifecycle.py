from sqlmodel import Session, select

from backend.database.engine import engine
from backend.models.case import Case
from backend.models.detection import Detection
from backend.models.image import Image
from backend.services.case_validation import CaseValidationService


def seed_validation_failure(create_case):
    case = create_case(status="COMPLETED", image_count=1)
    with Session(engine) as session:
        image = Image(case_id=case.id, file_name="scene.png", file_path="/tmp/scene.png", file_type="image/png", file_size=128)
        session.add(image)
        session.flush()
        detection = Detection(
            case_id=case.id,
            image_id=image.id,
            object_name="Knife",
            source_class="Knife",
            confidence=0.42,
            low_confidence=True,
            bbox="[10, 20, 30, 40]",
        )
        session.add(detection)
        session.commit()
        return case.id, image.id, detection.id


def test_validation_failure_preserves_case_images_and_raw_detections(client, create_case):
    case_id, image_id, detection_id = seed_validation_failure(create_case)

    with Session(engine) as session:
        validation = CaseValidationService.apply_processing_result(session, case_id)
        persisted_case = session.get(Case, case_id)
        persisted_images = session.exec(select(Image).where(Image.case_id == case_id)).all()
        persisted_detections = session.exec(select(Detection).where(Detection.case_id == case_id)).all()

    assert validation["status"] == "VALIDATION_FAILED"
    assert validation["is_showcase_ready"] is False
    assert persisted_case.status == "COMPLETED_WITH_WARNINGS"
    assert [image.id for image in persisted_images] == [image_id]
    assert [detection.id for detection in persisted_detections] == [detection_id]
    assert persisted_detections[0].confidence == 0.42
    assert persisted_detections[0].low_confidence is True

    response = client.get(f"/api/cases/{case_id}")

    assert response.status_code == 200
    payload = response.json()
    assert payload["case"]["status"] == "COMPLETED_WITH_WARNINGS"
    assert payload["validation"]["status"] == "VALIDATION_FAILED"
    assert payload["validation"]["low_confidence_detection_count"] == 1
    assert payload["images"][0]["id"] == image_id
    assert payload["detections"] == []

    audit_response = client.get(f"/api/cases/{case_id}/evidence?include_low_confidence=true")
    assert audit_response.status_code == 200
    assert audit_response.json()["data"][0]["id"] == detection_id


def test_completed_with_warnings_keeps_confirmed_evidence_graph_available(client, create_case):
    case = create_case(status="COMPLETED_WITH_WARNINGS", image_count=1)
    with Session(engine) as session:
        image = Image(case_id=case.id, file_name="scene.png", file_path="/tmp/scene.png", file_type="image/png", file_size=128)
        session.add(image)
        session.flush()
        session.add(Detection(case_id=case.id, image_id=image.id, object_name="Knife", source_class="Knife", confidence=0.91, low_confidence=False, bbox="[10, 20, 30, 40]"))
        session.commit()

    response = client.get(f"/api/cases/{case.id}/graph")

    assert response.status_code == 200
    assert [node["evidence_class"] for node in response.json()["nodes"]] == ["Knife"]
