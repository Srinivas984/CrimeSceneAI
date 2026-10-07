from sqlmodel import Session


def seed_completed_case_with_detections(create_case):
    from backend.database.engine import engine
    from backend.models.detection import Detection
    from backend.models.image import Image

    case = create_case(status="COMPLETED", image_count=1)
    with Session(engine) as session:
        image = Image(case_id=case.id, file_name="scene.png", file_path="/tmp/scene.png", file_type="image/png", file_size=128)
        session.add(image)
        session.flush()
        session.add(Detection(case_id=case.id, image_id=image.id, object_name="Knife", source_class="knife", confidence=0.84, bbox="[65, 15, 100, 55]"))
        session.add(Detection(case_id=case.id, image_id=image.id, object_name="Human", source_class="person", confidence=0.92, bbox="[10, 10, 50, 50]"))
        session.commit()
    return case.id


def test_flythrough_requires_authentication(client, create_case):
    case = create_case(status="COMPLETED")
    authorization = client.headers.pop("Authorization")
    response = client.get(f"/api/cases/{case.id}/flythrough")
    client.headers["Authorization"] = authorization

    assert response.status_code == 401


def test_flythrough_returns_deterministic_grounded_waypoints(client, create_case):
    case_id = seed_completed_case_with_detections(create_case)

    response = client.get(f"/api/cases/{case_id}/flythrough")
    repeat_response = client.get(f"/api/cases/{case_id}/flythrough")

    assert response.status_code == 200
    payload = response.json()
    assert payload["case_id"] == case_id
    assert "not an event chronology" in payload["ordering"]
    assert [waypoint["evidence_class"] for waypoint in payload["waypoints"]] == ["Human", "Knife"]
    assert payload["waypoints"] == repeat_response.json()["waypoints"]
    for waypoint in payload["waypoints"]:
        assert {"evidence_id", "evidence_class", "position", "camera_position", "look_at", "caption", "cluster_id", "relationship_ids", "coordinate_source", "coordinate_confidence"} <= waypoint.keys()
        assert set(waypoint["position"]) == {"x", "y", "z"}
        assert set(waypoint["camera_position"]) == {"x", "y", "z"}
        assert set(waypoint["look_at"]) == {"x", "y", "z"}
        assert "detected at" in waypoint["caption"]
        assert waypoint["coordinate_source"] == "image_plane_fallback"
        assert waypoint["coordinate_confidence"] == 0
        assert all(term not in waypoint["caption"].lower() for term in ("before", "after", "caused", "suspect", "guilt"))


def test_flythrough_handles_completed_cases_without_evidence(client, create_case):
    case = create_case(status="COMPLETED")

    response = client.get(f"/api/cases/{case.id}/flythrough")

    assert response.status_code == 200
    assert response.json()["waypoints"] == []


def test_flythrough_reuses_persisted_grounded_observations(client, create_case):
    case_id = seed_completed_case_with_detections(create_case)
    investigation = client.post(f"/api/cases/{case_id}/investigate")

    response = client.get(f"/api/cases/{case_id}/flythrough")

    assert investigation.status_code == 201
    observations_by_evidence_id = {
        evidence_id: set()
        for statement in investigation.json()["observations"]
        for evidence_id in statement["evidence_ids"]
    }
    for statement in investigation.json()["observations"]:
        for evidence_id in statement["evidence_ids"]:
            observations_by_evidence_id[evidence_id].add(statement["text"])
    assert response.status_code == 200
    assert all(
        waypoint["caption"] in observations_by_evidence_id[waypoint["evidence_id"]]
        for waypoint in response.json()["waypoints"]
    )


def test_flythrough_returns_not_found_for_missing_case(client):
    response = client.get("/api/cases/missing-case/flythrough")

    assert response.status_code == 404
