import struct

from sqlmodel import Session


def _write_sparse_model(case_id):
    from backend.config.settings import RAW_DIRECTORY

    sparse = RAW_DIRECTORY / case_id / "sparse" / "0"
    sparse.mkdir(parents=True, exist_ok=True)
    with (sparse / "images.bin").open("wb") as stream:
        stream.write(struct.pack("<Q", 1))
        stream.write(struct.pack("<i", 1))
        stream.write(struct.pack("<ddddddd", 1, 0, 0, 0, 0, 0, 0))
        stream.write(struct.pack("<i", 1))
        stream.write(b"scene.png\x00")
        stream.write(struct.pack("<Q", 3))
        stream.write(struct.pack("<ddq", 25.0, 25.0, 1))
        stream.write(struct.pack("<ddq", 35.0, 30.0, 2))
        stream.write(struct.pack("<ddq", 90.0, 90.0, 3))
    with (sparse / "points3D.bin").open("wb") as stream:
        stream.write(struct.pack("<Q", 3))
        for point_id, coordinate, error in ((1, (1.0, 2.0, 3.0), 0.2), (2, (3.0, 4.0, 5.0), 0.4), (3, (9.0, 9.0, 9.0), 0.1)):
            stream.write(struct.pack("<QdddBBBdQ", point_id, *coordinate, 255, 255, 255, error, 1))
            stream.write(struct.pack("<ii", 1, point_id - 1))


def _seed_detection_case(create_case, bbox="[10, 10, 50, 50]"):
    from backend.config.settings import RAW_DIRECTORY
    from backend.database.engine import engine
    from backend.models.detection import Detection
    from backend.models.image import Image

    case = create_case(status="COMPLETED", image_count=1)
    _write_sparse_model(case.id)
    with Session(engine) as session:
        image = Image(case_id=case.id, file_name="scene.png", file_path=str(RAW_DIRECTORY / case.id / "scene.png"), file_type="image/png", file_size=128)
        session.add(image)
        session.flush()
        detection = Detection(case_id=case.id, image_id=image.id, object_name="Knife", source_class="knife", confidence=0.91, bbox=bbox)
        session.add(detection)
        session.commit()
        session.refresh(detection)
        return case.id, detection.id


def test_associates_a_detection_with_visible_colmap_points(create_case):
    from backend.database.engine import engine
    from backend.evidence.graph.registration import associate_detection_coordinates
    from backend.repositories.case_repository import CaseRepository

    case_id, detection_id = _seed_detection_case(create_case)
    with Session(engine) as session:
        coordinate = associate_detection_coordinates(
            CaseRepository.get_detections(session, case_id),
            CaseRepository.get_images(session, case_id),
            case_id,
            CaseRepository.get_reconstruction(session, case_id),
        )[detection_id]

    assert coordinate.source == "reconstructed_3d"
    assert (coordinate.x, coordinate.y, coordinate.z) == (2.0, 3.0, 4.0)
    assert coordinate.observation_count == 2
    assert 0 < coordinate.confidence <= 1


def test_uses_deterministic_image_plane_fallback_without_enough_observations(create_case):
    from backend.database.engine import engine
    from backend.evidence.graph.registration import associate_detection_coordinates
    from backend.repositories.case_repository import CaseRepository

    case_id, detection_id = _seed_detection_case(create_case, bbox="[20, 20, 29, 29]")
    with Session(engine) as session:
        first = associate_detection_coordinates(CaseRepository.get_detections(session, case_id), CaseRepository.get_images(session, case_id), case_id, None)[detection_id]
        second = associate_detection_coordinates(CaseRepository.get_detections(session, case_id), CaseRepository.get_images(session, case_id), case_id, None)[detection_id]

    assert first == second
    assert first.source == "image_plane_fallback"
    assert (first.x, first.y, first.z, first.confidence) == (24.5, 24.5, None, 0.0)


def test_flythrough_exposes_reconstructed_coordinate_provenance(client, create_case):
    case_id, _ = _seed_detection_case(create_case)

    response = client.get(f"/api/cases/{case_id}/flythrough")

    assert response.status_code == 200
    waypoint = response.json()["waypoints"][0]
    assert waypoint["coordinate_source"] == "reconstructed_3d"
    assert 0 < waypoint["coordinate_confidence"] <= 1
    assert waypoint["position"] == {"x": 2.0, "y": 3.0, "z": 4.0}
    assert "feature-supported reconstructed 3D location" in waypoint["caption"]
    assert all(term not in waypoint["caption"].lower() for term in ("before", "after", "caused", "suspect", "guilt"))

    graph = client.get(f"/api/cases/{case_id}/graph")
    assert graph.status_code == 200
    persisted_node = graph.json()["nodes"][0]
    assert persisted_node["coordinate_source"] == "reconstructed_3d"
    assert persisted_node["coordinate_confidence"] == waypoint["coordinate_confidence"]
