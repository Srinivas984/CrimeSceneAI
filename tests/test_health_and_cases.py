def test_health_returns_expected_schema(client):
    response = client.get("/health")

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] in {"healthy", "degraded"}
    assert payload["components"]["database"]["status"] == "healthy"
    assert payload["components"]["storage"]["status"] == "healthy"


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
