import time

from backend.jobs import worker


def upload_images(client, image_bytes, count=5):
    return client.post(
        "/api/upload",
        files=[("files", (f"evidence-{index}.png", image_bytes, "image/png")) for index in range(count)],
    )


def wait_for_job(client, job_id):
    for _ in range(80):
        job = client.get(f"/api/jobs/{job_id}").json()
        if job["status"] in {"COMPLETED", "FAILED", "CANCELLED"}:
            return job
        time.sleep(0.05)
    raise AssertionError("job did not reach a terminal state")


def test_report_returns_pdf_with_attachment_header(client, create_case):
    case = create_case()

    response = client.get(f"/api/cases/{case.id}/report")

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("application/pdf")
    assert response.headers["content-disposition"] == f'attachment; filename="case_{case.id}_report.pdf"'
    assert response.content.startswith(b"%PDF")


def test_report_returns_not_found_for_unknown_case(client):
    response = client.get("/api/cases/missing/report")

    assert response.status_code == 404
    assert response.json() == {"detail": "Case not found"}


def test_reconstruction_success_persists_completed_status(client, monkeypatch, valid_image_bytes):
    monkeypatch.setattr(worker, "reconstruct", lambda _folder, case_id: {
        "sparse_path": f"/temporary/{case_id}/sparse/0",
        "dense_path": f"/temporary/{case_id}/dense",
        "point_cloud": f"/assets/point-clouds/{case_id}/fused.ply",
    })

    response = upload_images(client, valid_image_bytes)

    assert response.status_code == 201
    case_id = response.json()["case_id"]
    assert wait_for_job(client, response.json()["job_id"])["status"] == "COMPLETED"
    detail = client.get(f"/api/cases/{case_id}").json()
    assert detail["case"]["status"] == "COMPLETED"
    assert detail["reconstruction"]["status"] == "COMPLETED"
    assert detail["reconstruction"]["point_cloud_path"] == f"/api/assets/point-clouds/{case_id}/fused.ply"


def test_reconstruction_failure_persists_failed_status(client, monkeypatch, valid_image_bytes):
    def fail_reconstruction(_folder, _case_id):
        raise RuntimeError("COLMAP unavailable")

    monkeypatch.setattr(worker, "reconstruct", fail_reconstruction)

    response = upload_images(client, valid_image_bytes)

    assert response.status_code == 201
    case_id = response.json()["case_id"]
    assert wait_for_job(client, response.json()["job_id"])["status"] == "FAILED"
    detail = client.get(f"/api/cases/{case_id}").json()
    assert detail["case"]["status"] == "RECONSTRUCTION_FAILED"
    assert detail["reconstruction"]["status"] == "FAILED"
    assert detail["reconstruction"]["point_cloud_path"] is None
