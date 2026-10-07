def test_health_returns_expected_schema(client):
    response = client.get("/health")

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] in {"healthy", "degraded"}
    assert payload["components"]["database"]["status"] == "healthy"
    assert payload["components"]["storage"]["status"] == "healthy"


def test_colmap_health_requires_successful_invocation(monkeypatch):
    import backend.app as application

    monkeypatch.setattr(application, "get_colmap_executable", lambda: "colmap")
    monkeypatch.setattr(application.shutil, "which", lambda _value: "C:/bin/colmap.exe")

    class Result:
        returncode = 0
        stdout = "COLMAP 4.1.1"
        stderr = ""

    monkeypatch.setattr(application.subprocess, "run", lambda *_args, **_kwargs: Result())

    status = application._colmap_health()

    assert status == {"status": "healthy", "readiness": "READY", "configured": True, "executable": "C:/bin/colmap.exe", "version": "COLMAP 4.1.1"}


def test_colmap_health_distinguishes_missing_configuration_and_unavailable_binary(monkeypatch):
    import backend.app as application

    monkeypatch.setattr(application, "get_colmap_executable", lambda: (_ for _ in ()).throw(RuntimeError("COLMAP_EXECUTABLE is not configured")))
    assert application._colmap_health()["readiness"] == "DEGRADED"

    monkeypatch.setattr(application, "get_colmap_executable", lambda: "not-a-colmap-binary")
    monkeypatch.setattr(application.shutil, "which", lambda _value: None)
    status = application._colmap_health()
    assert status["status"] == "unhealthy"
    assert status["readiness"] == "UNAVAILABLE"


def test_cases_can_be_created_listed_and_fetched(client, create_case):
    created_case = create_case(title="Warehouse evidence", status="UPLOADED", image_count=2)

    listed_response = client.get("/api/cases")
    detail_response = client.get(f"/api/cases/{created_case.id}")

    assert listed_response.status_code == 200
    assert [item["id"] for item in listed_response.json()] == [created_case.id]
    assert detail_response.status_code == 200
    assert detail_response.json()["case"]["title"] == "Warehouse evidence"
    assert detail_response.json()["images"] == []


def test_unknown_case_returns_not_found(client):
    response = client.get("/api/cases/not-a-real-case")

    assert response.status_code == 404
    assert response.json() == {"detail": "Case not found"}
