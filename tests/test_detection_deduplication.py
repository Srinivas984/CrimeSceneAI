from datetime import datetime, timedelta

from sqlmodel import Session

from backend.detection.deduplication import deduplicate_same_image_detections


def test_same_image_same_class_overlap_keeps_only_highest_confidence_observation():
    observations = [
        {"id": "hammer-high", "image_id": "image-1", "class": "Hammer", "confidence": 0.91, "bbox": "[0, 0, 100, 100]"},
        {"id": "hammer-low", "image_id": "image-1", "class": "Hammer", "confidence": 0.72, "bbox": "[5, 5, 95, 95]"},
        {"id": "hammer-other-image", "image_id": "image-2", "class": "Hammer", "confidence": 0.81, "bbox": "[5, 5, 95, 95]"},
    ]

    result = deduplicate_same_image_detections(observations, 0.70)

    assert [item["id"] for item in result] == ["hammer-high", "hammer-other-image"]


def test_graph_excludes_same_image_duplicate_and_preserves_image_axis_direction(client, create_case):
    from backend.database.engine import engine
    from backend.models.detection import Detection
    from backend.models.image import Image

    case = create_case(status="COMPLETED", image_count=1)
    created_at = datetime(2026, 1, 1, 12, 0, 0)
    with Session(engine) as session:
        image = Image(case_id=case.id, file_name="scene.png", file_path="/tmp/scene.png", file_type="image/png", file_size=100)
        session.add(image)
        session.flush()
        gun = Detection(case_id=case.id, image_id=image.id, object_name="Gun", source_class="Handgun", confidence=0.90, bbox="[10, 60, 50, 100]", created_at=created_at)
        hammer_high = Detection(case_id=case.id, image_id=image.id, object_name="Hammer", source_class="Hammer", confidence=0.88, bbox="[60, 10, 110, 60]", created_at=created_at + timedelta(seconds=1))
        hammer_low = Detection(case_id=case.id, image_id=image.id, object_name="Hammer", source_class="Hammer", confidence=0.61, bbox="[63, 13, 108, 58]", created_at=created_at + timedelta(seconds=2))
        session.add(gun)
        session.add(hammer_high)
        session.add(hammer_low)
        session.commit()
        gun_id = gun.id
        hammer_high_id = hammer_high.id
        hammer_low_id = hammer_low.id

    response = client.get(f"/api/cases/{case.id}/graph")

    assert response.status_code == 200
    graph = response.json()
    assert len(graph["nodes"]) == 2
    retained_detection_ids = {node["metadata"]["detection_id"] for node in graph["nodes"]}
    assert hammer_high_id in retained_detection_ids
    assert hammer_low_id not in retained_detection_ids

    node_by_detection_id = {node["metadata"]["detection_id"]: node["id"] for node in graph["nodes"]}
    relationships = {
        relationship["relationship"]
        for relationship in graph["relationships"]
        if relationship["source_node_id"] == node_by_detection_id[gun_id]
        and relationship["target_node_id"] == node_by_detection_id[hammer_high_id]
    }
    # Image Y increases downwards: the gun's centre is lower than the hammer's.
    assert {"LEFT_OF", "BELOW"} <= relationships
