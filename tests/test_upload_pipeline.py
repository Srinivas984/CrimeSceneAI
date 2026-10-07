import time

from backend.config.settings import MAX_UPLOAD_FILE_BYTES


def upload_file(client, filename, content, content_type):
    return client.post("/api/upload", files=[("files", (filename, content, content_type))])


def wait_for_job(client, job_id):
    for _ in range(50):
        job = client.get(f"/api/jobs/{job_id}").json()
        if job["status"] in {"COMPLETED", "FAILED", "CANCELLED"}:
            return job
        time.sleep(0.05)
    raise AssertionError("job did not reach a terminal state")


def test_valid_image_upload_creates_case_image_and_detection(client, valid_image_bytes):
    response = upload_file(client, "evidence.png", valid_image_bytes, "image/png")

    assert response.status_code == 201
    payload = response.json()
    assert payload["images_uploaded"] == 1
    assert payload["detections"] == []
    assert payload["job_id"]
    assert wait_for_job(client, payload["job_id"])["status"] == "COMPLETED"

    case_response = client.get(f"/api/cases/{payload['case_id']}")
    assert case_response.status_code == 200
    assert case_response.json()["case"]["status"] == "COMPLETED"
    assert case_response.json()["validation"]["status"] == "VALIDATED"
    assert len(case_response.json()["images"]) == 1
    assert len(case_response.json()["detections"]) == 1
    assert case_response.json()["detections"][0]["object_name"] == "Unknown"


def test_upload_rejects_invalid_mime_type(client, valid_image_bytes):
    response = upload_file(client, "evidence.png", valid_image_bytes, "text/plain")

    assert response.status_code == 422
    assert "PNG and JPEG images only" in response.json()["detail"]


def test_upload_rejects_oversized_file(client):
    response = upload_file(client, "evidence.jpg", b"x" * (MAX_UPLOAD_FILE_BYTES + 1), "image/jpeg")

    assert response.status_code == 413
    assert "file exceeds" in response.json()["detail"]


def test_upload_rejects_path_traversal_filename(client, valid_image_bytes):
    response = upload_file(client, "../../outside.png", valid_image_bytes, "image/png")

    assert response.status_code == 422
    assert "invalid filename" in response.json()["detail"]


def test_upload_rejects_invalid_image_content(client):
    response = upload_file(client, "evidence.png", b"not-a-real-png", "image/png")

    assert response.status_code == 422
    assert "invalid image content" in response.json()["detail"]
