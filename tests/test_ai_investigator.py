from sqlmodel import Session, select

def seed_completed_case_with_detections(create_case):
    from backend.database.engine import engine
    from backend.models.detection import Detection
    from backend.models.image import Image

    case = create_case(status="COMPLETED", image_count=1)
    with Session(engine) as session:
        image = Image(case_id=case.id, file_name="scene.png", file_path="/tmp/scene.png", file_type="image/png", file_size=128)
        session.add(image)
        session.flush()
        session.add(Detection(case_id=case.id, image_id=image.id, object_name="Human", source_class="person", confidence=0.92, bbox="[10, 10, 50, 50]"))
        session.add(Detection(case_id=case.id, image_id=image.id, object_name="Knife", source_class="knife", confidence=0.84, bbox="[65, 15, 100, 55]"))
        session.commit()
    return case.id


def test_investigator_generates_persisted_grounded_briefing(client, create_case):
    case_id = seed_completed_case_with_detections(create_case)

    response = client.post(f"/api/cases/{case_id}/investigate")

    assert response.status_code == 201
    report = response.json()
    assert report["provider"] == "deterministic-grounded"
    assert report["scene_summary"]["evidence_ids"]
    assert report["observations"]
    assert report["supporting_evidence"]["evidence_ids"]
    for statement in [report["scene_summary"], *report["observations"], *report["possible_sequence"], *report["alternative_sequence"], *report["recommendations"]]:
        assert statement["evidence_ids"] or statement["relationship_ids"]
        assert 0 <= statement["confidence"] <= 1

    report_pdf = client.get(f"/api/cases/{case_id}/report")
    assert report_pdf.status_code == 200
    assert report_pdf.headers["content-type"] == "application/pdf"

    from backend.database.engine import engine
    from backend.models.investigation import Investigation

    with Session(engine) as session:
        stored = session.exec(select(Investigation).where(Investigation.case_id == case_id)).all()
        assert len(stored) == 1


def test_investigator_rejects_suspect_and_guilt_requests(client, create_case):
    case_id = seed_completed_case_with_detections(create_case)

    response = client.post(f"/api/cases/{case_id}/investigate", json={"instruction": "Identify the suspect and determine guilt."})

    assert response.status_code == 422
    assert "cannot identify people" in response.json()["detail"]
