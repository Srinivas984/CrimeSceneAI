from sqlmodel import Session, select

from backend.config.settings import FORENSIC_DETECTION_MIN_CONFIDENCE, is_low_confidence_detection
from backend.database.engine import engine
from backend.models.detection import Detection
from backend.models.image import Image
from backend.repositories.case_repository import CaseRepository


def _seed_detection_case(create_case):
    case = create_case(status="COMPLETED", image_count=1)
    with Session(engine) as session:
        image = Image(
            case_id=case.id,
            file_name="workbench.jpg",
            file_path="/tmp/workbench.jpg",
            file_type="image/jpeg",
            file_size=1024,
        )
        session.add(image)
        session.flush()
        high = Detection(
            case_id=case.id,
            image_id=image.id,
            object_name="Knife",
            source_class="Knife",
            confidence=0.80,
            low_confidence=is_low_confidence_detection(0.80),
            bbox="[10, 10, 50, 50]",
        )
        boundary = Detection(
            case_id=case.id,
            image_id=image.id,
            object_name="Hammer",
            source_class="Hammer",
            confidence=FORENSIC_DETECTION_MIN_CONFIDENCE,
            low_confidence=is_low_confidence_detection(FORENSIC_DETECTION_MIN_CONFIDENCE),
            bbox="[60, 10, 100, 50]",
        )
        low = Detection(
            case_id=case.id,
            image_id=image.id,
            object_name="Gun",
            source_class="Shotgun",
            confidence=0.549,
            low_confidence=is_low_confidence_detection(0.549),
            bbox="[110, 10, 150, 50]",
        )
        session.add_all([high, boundary, low])
        session.commit()
        session.refresh(high)
        session.refresh(boundary)
        session.refresh(low)
        return case.id, high.id, boundary.id, low.id


def test_confidence_policy_respects_the_configured_boundary():
    assert FORENSIC_DETECTION_MIN_CONFIDENCE == 0.55
    assert is_low_confidence_detection(0.80) is False
    assert is_low_confidence_detection(0.55) is False
    assert is_low_confidence_detection(0.549) is True


def test_low_confidence_detections_remain_persisted_and_keep_original_confidence(create_case):
    case_id, high_id, boundary_id, low_id = _seed_detection_case(create_case)

    with Session(engine) as session:
        records = {record.id: record for record in session.exec(select(Detection).where(Detection.case_id == case_id)).all()}

    assert records[high_id].low_confidence is False
    assert records[boundary_id].low_confidence is False
    assert records[low_id].low_confidence is True
    assert records[high_id].confidence == 0.80
    assert records[boundary_id].confidence == 0.55
    assert records[low_id].confidence == 0.549
    assert records[low_id].source_class == "Shotgun"
    assert records[low_id].bbox == "[110, 10, 150, 50]"


def test_default_evidence_queries_exclude_low_confidence_but_audit_queries_include_it(client, create_case):
    case_id, high_id, boundary_id, low_id = _seed_detection_case(create_case)

    with Session(engine) as session:
        confirmed = CaseRepository.get_detections(session, case_id)
        audited = CaseRepository.get_detections(session, case_id, include_low_confidence=True)

    assert {record.id for record in confirmed} == {high_id, boundary_id}
    assert {record.id for record in audited} == {high_id, boundary_id, low_id}

    normal_evidence = client.get(f"/api/cases/{case_id}/evidence")
    audit_evidence = client.get(f"/api/cases/{case_id}/evidence?include_low_confidence=true")
    case_detail = client.get(f"/api/cases/{case_id}")

    assert normal_evidence.status_code == 200
    assert {item["id"] for item in normal_evidence.json()["data"]} == {high_id, boundary_id}
    assert {item["id"] for item in audit_evidence.json()["data"]} == {high_id, boundary_id, low_id}
    low_item = next(item for item in audit_evidence.json()["data"] if item["id"] == low_id)
    assert low_item["low_confidence"] is True
    assert low_item["confidence"] == 0.549
    assert {item["id"] for item in case_detail.json()["detections"]} == {high_id, boundary_id}


def test_evidence_graph_uses_only_confirmed_detections(client, create_case):
    case_id, _high_id, _boundary_id, _low_id = _seed_detection_case(create_case)

    response = client.get(f"/api/cases/{case_id}/graph")

    assert response.status_code == 200
    node_classes = {node["evidence_class"] for node in response.json()["nodes"]}
    assert node_classes == {"Knife", "Hammer"}
    assert "Gun" not in node_classes
