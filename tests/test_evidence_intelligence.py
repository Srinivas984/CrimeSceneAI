from sqlmodel import Session, select


def seed_completed_case_with_detections(create_case):
    from backend.database.engine import engine
    from backend.models.detection import Detection
    from backend.models.image import Image

    case = create_case(status="COMPLETED", image_count=1)
    with Session(engine) as session:
        image = Image(
            case_id=case.id,
            file_name="scene.png",
            file_path="/tmp/scene.png",
            file_type="image/png",
            file_size=128,
        )
        session.add(image)
        session.flush()
        session.add(Detection(
            case_id=case.id,
            image_id=image.id,
            object_name="Human",
            source_class="person",
            confidence=0.92,
            bbox="[10, 10, 50, 50]",
        ))
        session.add(Detection(
            case_id=case.id,
            image_id=image.id,
            object_name="Knife",
            source_class="knife",
            confidence=0.84,
            bbox="[65, 15, 100, 55]",
        ))
        session.commit()
    return case.id


def test_completed_case_persists_deterministic_evidence_graph(client, create_case):
    case_id = seed_completed_case_with_detections(create_case)

    graph_response = client.get(f"/api/cases/{case_id}/graph")

    assert graph_response.status_code == 200
    graph = graph_response.json()
    assert graph["case_id"] == case_id
    assert {node["evidence_class"] for node in graph["nodes"]} == {"Human", "Knife"}
    assert {node["original_detector_class"] for node in graph["nodes"]} == {"person", "knife"}
    relationship_types = {edge["relationship"] for edge in graph["relationships"]}
    assert "NEAR" in relationship_types
    assert relationship_types & {"LEFT_OF", "RIGHT_OF"}
    assert relationship_types & {"ABOVE", "BELOW"}
    assert graph["statistics"]["node_count"] == 2
    assert graph["statistics"]["relationship_count"] == len(graph["relationships"])
    assert graph["statistics"]["nearest_neighbors"]
    assert any(item["event"] == "Evidence Graph Built" for item in graph["timeline"])

    second_response = client.get(f"/api/cases/{case_id}/graph")
    assert second_response.status_code == 200
    assert second_response.json()["id"] == graph["id"]

    from backend.evidence.graph.service import EvidenceGraphService
    from backend.database.engine import engine

    with Session(engine) as session:
        rebuilt_graph = EvidenceGraphService.rebuild(session, case_id)
        assert rebuilt_graph.id == graph["id"]

    from backend.models.evidence_graph import EvidenceGraph

    with Session(engine) as session:
        assert len(session.exec(select(EvidenceGraph).where(EvidenceGraph.case_id == case_id)).all()) == 1


def test_relationship_statistics_and_timeline_endpoints(client, create_case):
    case_id = seed_completed_case_with_detections(create_case)

    relationships = client.get(f"/api/cases/{case_id}/relationships")
    statistics = client.get(f"/api/cases/{case_id}/statistics")
    timeline = client.get(f"/api/cases/{case_id}/timeline")

    assert relationships.status_code == 200
    assert relationships.json()["relationships"]
    assert statistics.status_code == 200
    assert statistics.json()["statistics"]["relationship_counts"]
    assert timeline.status_code == 200
    assert timeline.json()["timeline"][-1]["event"] == "Spatial Analysis Finished"


def test_intelligence_requires_completed_case(client, create_case):
    case = create_case(status="UPLOADED")

    response = client.get(f"/api/cases/{case.id}/graph")

    assert response.status_code == 409
    assert "after reconstruction is completed" in response.json()["detail"]
