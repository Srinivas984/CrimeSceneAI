import zipfile
from io import BytesIO

import pytest

from backend.evidence.class_registry import map_evidence_label


def make_archive(files: dict[str, bytes | str]) -> bytes:
    output = BytesIO()
    with zipfile.ZipFile(output, "w") as archive:
        for path, content in files.items():
            archive.writestr(path, content)
    return output.getvalue()


def import_dataset(client, archive: bytes, **fields):
    return client.post(
        "/api/datasets/import",
        files={"file": ("scene.zip", archive, "application/zip")},
        data=fields,
    )


def test_dataset_crud_import_and_validation(client, valid_image_bytes):
    created = client.post("/api/datasets", json={"name": "Empty forensic set", "format": "YOLO"})

    assert created.status_code == 201
    assert created.json()["total_images"] == 0

    archive = make_archive({
        "images/train/evidence.png": valid_image_bytes,
        "labels/train/evidence.txt": "0 0.5 0.5 0.4 0.4\n",
        "data.yaml": "names: ['Knife']\n",
    })
    imported = import_dataset(client, archive, name="Knife reference", dataset_format="YOLO")

    assert imported.status_code == 201
    payload = imported.json()
    assert payload["format"] == "YOLO"
    assert payload["total_images"] == 1
    assert payload["total_annotations"] == 1
    assert payload["class_distribution"] == {"Class 0": 1}
    assert payload["split_distribution"] == {"train": 1}
    assert payload["validation_status"] == "VALID"

    listed = client.get("/api/datasets")
    assert listed.status_code == 200
    assert {item["id"] for item in listed.json()} == {created.json()["id"], payload["id"]}

    validated = client.post(f"/api/datasets/{payload['id']}/validate")
    assert validated.status_code == 200
    assert validated.json()["validation_report"]["is_valid"] is True

    deleted = client.delete(f"/api/datasets/{payload['id']}")
    assert deleted.status_code == 204
    assert client.get(f"/api/datasets/{payload['id']}").status_code == 404


def test_dataset_validation_reports_missing_images_and_labels(client, valid_image_bytes):
    archive = make_archive({
        "images/train/without-label.png": valid_image_bytes,
        "labels/train/missing-image.txt": "0 0.5 0.5 0.4 0.4\n",
        "data.yaml": "names: ['Knife']\n",
    })

    response = import_dataset(client, archive, name="Invalid reference", dataset_format="YOLO")

    assert response.status_code == 201
    report = response.json()["validation_report"]
    assert response.json()["validation_status"] == "ISSUES_FOUND"
    assert report["missing_labels"] == ["images/train/without-label.png"]
    assert report["missing_images"] == ["labels/train/missing-image.txt"]


def test_evidence_classes_are_json_backed_and_include_defaults(client):
    response = client.get("/api/datasets/evidence-classes")

    assert response.status_code == 200
    assert {item["name"] for item in response.json()} >= {"Knife", "Gun", "Hammer", "Mobile Phone", "Unknown"}
    assert map_evidence_label("Hammer") == "Hammer"


@pytest.mark.parametrize(
    ("dataset_format", "files"),
    [
        ("COCO", lambda image: {
            "images/evidence.png": image,
            "annotations.json": '{"images":[{"id":1,"file_name":"images/evidence.png"}],"annotations":[{"id":1,"image_id":1,"category_id":1}],"categories":[{"id":1,"name":"Knife"}]}'
        }),
        ("PASCAL_VOC", lambda image: {
            "JPEGImages/evidence.png": image,
            "Annotations/evidence.xml": "<annotation><filename>evidence.png</filename><object><name>Knife</name></object></annotation>",
        }),
        ("CUSTOM_JSON", lambda image: {
            "evidence.png": image,
            "annotations.json": '{"images":[{"file_name":"evidence.png","annotations":[{"class":"Knife"}]}]}',
        }),
    ],
)
def test_supported_dataset_formats_validate(client, valid_image_bytes, dataset_format, files):
    response = import_dataset(client, make_archive(files(valid_image_bytes)), name=f"{dataset_format} reference", dataset_format=dataset_format)

    assert response.status_code == 201
    assert response.json()["format"] == dataset_format
    assert response.json()["total_images"] == 1
    assert response.json()["total_annotations"] == 1
    assert response.json()["validation_status"] == "VALID"


def test_dataset_validation_detects_duplicate_and_unsupported_files(client, valid_image_bytes):
    archive = make_archive({
        "images/train/first.png": valid_image_bytes,
        "images/train/second.png": valid_image_bytes,
        "labels/train/first.txt": "0 0.5 0.5 0.4 0.4\n",
        "labels/train/second.txt": "0 0.5 0.5 0.4 0.4\n",
        "data.yaml": "names: ['Knife']\n",
        "untrusted.exe": b"not executable",
    })

    response = import_dataset(client, archive, name="Validation coverage", dataset_format="YOLO")

    assert response.status_code == 201
    report = response.json()["validation_report"]
    assert report["duplicate_files"] == [["images/train/first.png", "images/train/second.png"]]
    assert report["unsupported_files"] == ["untrusted.exe"]
