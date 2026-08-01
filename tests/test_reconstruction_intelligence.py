from sqlmodel import Session


def test_completed_case_exposes_reconstruction_intelligence(client, create_case):
    from backend.database.engine import engine
    from backend.models.reconstruction import Reconstruction

    case = create_case(status="COMPLETED")
    with Session(engine) as session:
        session.add(Reconstruction(case_id=case.id, status="COMPLETED", point_cloud_path="/assets/point-clouds/test/fused.ply"))
        session.commit()

    response = client.get(f"/api/cases/{case.id}/reconstruction-intelligence")

    assert response.status_code == 200
    payload = response.json()
    assert len(payload["pipeline"]) == 9
    assert payload["pipeline"][0]["name"] == "Images Uploaded"
    assert {"images", "cameras", "sparse", "dense", "final"} <= set(payload["views"])
    assert "quality_metrics" in payload


def test_reconstruction_intelligence_requires_completed_reconstruction(client, create_case):
    case = create_case(status="UPLOADED")

    response = client.get(f"/api/cases/{case.id}/reconstruction-intelligence")

    assert response.status_code == 409
