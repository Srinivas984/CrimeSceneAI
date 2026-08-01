import sqlite3
import struct
from pathlib import Path

from backend.config.settings import RAW_DIRECTORY


def inspect_reconstruction(case_id: str, images, reconstruction) -> dict[str, object]:
    case_directory = _case_directory(case_id)
    sparse_directory = _find_sparse_directory(case_directory, reconstruction.sparse_path if reconstruction else None)
    dense_directory = case_directory / "dense"
    database_path = case_directory / "database.db"
    cameras = _read_colmap_images(sparse_directory / "images.bin") if sparse_directory else []
    sparse_points = _read_sparse_points(sparse_directory / "points3D.bin") if sparse_directory else {"count": 0, "bounds": None, "preview_points": []}
    database_metrics = _read_database_metrics(database_path)
    dense_ply = dense_directory / "fused.ply"
    dense_points = _read_ply_vertex_count(dense_ply)
    total_seconds = _duration_seconds(reconstruction)
    image_count = len(images)
    registered_count = len(cameras)

    statistics = {
        "images_processed": image_count,
        "registered_images": registered_count,
        "feature_count": database_metrics["feature_count"],
        "match_count": database_metrics["match_count"],
        "sparse_points": sparse_points["count"],
        "dense_points": dense_points,
        "execution_time_seconds": total_seconds,
        "bounding_box": sparse_points["bounds"],
        "scene_dimensions": _dimensions(sparse_points["bounds"]),
    }
    quality_metrics = {
        "registration_rate": round(registered_count / image_count, 4) if image_count else 0,
        "sparse_points_per_registered_image": round(sparse_points["count"] / registered_count, 2) if registered_count else 0,
        "dense_to_sparse_ratio": round(dense_points / sparse_points["count"], 2) if sparse_points["count"] else None,
        "dense_reconstruction_available": dense_ply.is_file(),
    }
    stages = _pipeline_stages(case_directory, sparse_directory, dense_directory, database_path, images, reconstruction, statistics, total_seconds)
    return {
        "case_id": case_id,
        "status": reconstruction.status if reconstruction else "PENDING",
        "pipeline": stages,
        "statistics": statistics,
        "quality_metrics": quality_metrics,
        "views": {
            "images": {"available": image_count > 0, "image_count": image_count, "mode": "metadata-preview"},
            "cameras": {"available": bool(cameras), "mode": "metadata-preview", "cameras": cameras, "capture_path": [camera["id"] for camera in cameras]},
            "sparse": {"available": bool(sparse_points["count"]), "mode": "point-cloud-preview", "point_count": sparse_points["count"], "bounding_box": sparse_points["bounds"], "points": sparse_points["preview_points"], "notice": "Rendered directly from sparse COLMAP binary coordinates; a separate sparse PLY artifact was not produced."},
            "dense": {"available": dense_ply.is_file(), "mode": "point-cloud", "point_count": dense_points, "point_cloud_path": reconstruction.point_cloud_path if reconstruction and dense_ply.is_file() else None},
            "final": {"available": bool(reconstruction and reconstruction.point_cloud_path), "mode": "point-cloud", "point_count": dense_points, "point_cloud_path": reconstruction.point_cloud_path if reconstruction else None},
        },
    }


def _case_directory(case_id: str) -> Path:
    directory = (RAW_DIRECTORY / case_id).resolve()
    if RAW_DIRECTORY.resolve() not in directory.parents:
        raise ValueError("Invalid reconstruction case path")
    return directory


def _find_sparse_directory(case_directory: Path, persisted_path: str | None) -> Path | None:
    candidates = [Path(persisted_path)] if persisted_path else []
    candidates.extend([case_directory / "sparse" / "0", case_directory / "sparse"])
    for candidate in candidates:
        if candidate and (candidate / "images.bin").is_file() and (candidate / "points3D.bin").is_file():
            return candidate
    return None


def _read_database_metrics(database_path: Path) -> dict[str, int]:
    if not database_path.is_file():
        return {"feature_count": 0, "match_count": 0}
    try:
        with sqlite3.connect(f"file:{database_path.as_posix()}?mode=ro", uri=True) as connection:
            feature_count = connection.execute("SELECT COALESCE(SUM(rows), 0) FROM keypoints").fetchone()[0] or 0
            match_count = connection.execute("SELECT COALESCE(SUM(rows), 0) FROM matches").fetchone()[0] or 0
        return {"feature_count": int(feature_count), "match_count": int(match_count)}
    except sqlite3.Error:
        return {"feature_count": 0, "match_count": 0}


def _read_colmap_images(path: Path) -> list[dict[str, object]]:
    if not path.is_file():
        return []
    cameras = []
    try:
        with path.open("rb") as file:
            count = _unpack(file, "Q")
            for index in range(count):
                image_id = _unpack(file, "i")
                quaternion = _unpack(file, "dddd")
                translation = _unpack(file, "ddd")
                _unpack(file, "i")
                name = _read_c_string(file)
                points_count = _unpack(file, "Q")
                file.seek(points_count * 24, 1)
                cameras.append({"id": image_id, "order": index + 1, "name": name, "position": _camera_center(quaternion, translation)})
    except (OSError, struct.error):
        return []
    return cameras


def _read_sparse_points(path: Path) -> dict[str, object]:
    if not path.is_file():
        return {"count": 0, "bounds": None, "preview_points": []}
    count = 0
    minimum = [float("inf")] * 3
    maximum = [float("-inf")] * 3
    preview_points = []
    try:
        with path.open("rb") as file:
            count = _unpack(file, "Q")
            for _ in range(count):
                _unpack(file, "Q")
                xyz = _unpack(file, "ddd")
                if len(preview_points) < 5000:
                    preview_points.append([round(value, 6) for value in xyz])
                for index, value in enumerate(xyz):
                    minimum[index] = min(minimum[index], value)
                    maximum[index] = max(maximum[index], value)
                file.seek(3, 1)
                _unpack(file, "d")
                track_length = _unpack(file, "Q")
                file.seek(track_length * 8, 1)
    except (OSError, struct.error):
        return {"count": 0, "bounds": None, "preview_points": []}
    return {"count": count, "bounds": {"min": minimum, "max": maximum} if count else None, "preview_points": preview_points}


def _read_ply_vertex_count(path: Path) -> int:
    if not path.is_file():
        return 0
    try:
        with path.open("rb") as file:
            for _ in range(100):
                line = file.readline().decode("ascii", errors="ignore").strip()
                if line.startswith("element vertex "):
                    return int(line.rsplit(" ", 1)[1])
                if line == "end_header":
                    break
    except OSError:
        return 0
    return 0


def _pipeline_stages(case_directory, sparse_directory, dense_directory, database_path, images, reconstruction, statistics, total_seconds):
    complete = reconstruction is not None and reconstruction.status == "COMPLETED"
    duration_label = f"{total_seconds:.1f}s total reconstruction duration" if total_seconds is not None else "Stage duration was not recorded by the existing pipeline"
    return [
        _stage("images", "Images Uploaded", bool(images), "Source photographs persisted for reconstruction.", [f"{len(images)} image record(s)"], {"images": len(images)}, "Not recorded"),
        _stage("features", "Feature Extraction", database_path.is_file(), "COLMAP feature database is present.", ["database.db"], {"features": statistics["feature_count"]}, "Not recorded"),
        _stage("matching", "Feature Matching", database_path.is_file(), "COLMAP image-match records are present.", ["database.db"], {"matches": statistics["match_count"]}, "Not recorded"),
        _stage("registration", "Camera Registration", bool(sparse_directory), "Sparse model recovered registered camera records.", ["sparse/images.bin"], {"registered_images": statistics["registered_images"]}, duration_label),
        _stage("sparse", "Sparse Reconstruction", bool(sparse_directory), "Sparse COLMAP model was recovered from existing artifacts.", ["sparse/0/points3D.bin"], {"sparse_points": statistics["sparse_points"]}, "Not recorded"),
        _stage("dense", "Dense Reconstruction", (dense_directory / "stereo").is_dir(), "Dense stereo workspace is present.", ["dense/stereo/"], {"dense_points": statistics["dense_points"]}, duration_label),
        _stage("point-cloud", "Point Cloud Generation", bool(reconstruction and reconstruction.point_cloud_path), "Fused dense point cloud is available through the public viewer asset.", ["dense/fused.ply"], {"points": statistics["dense_points"]}, duration_label),
        _stage("evidence-graph", "Evidence Graph", complete, "Persisted evidence graph can be inspected in the Intelligence tab.", [], {}, "Not recorded"),
        _stage("ai", "AI Investigation", complete, "Grounded investigator briefings use persisted graph data only.", [], {}, "On demand"),
    ]


def _stage(stage_id, name, available, description, outputs, metrics, execution_time):
    return {"id": stage_id, "name": name, "status": "COMPLETED" if available else "UNAVAILABLE", "description": description, "output_files": outputs, "statistics": metrics, "execution_time": execution_time}


def _duration_seconds(reconstruction):
    if reconstruction is None or reconstruction.updated_at is None or reconstruction.created_at is None:
        return None
    duration = (reconstruction.updated_at - reconstruction.created_at).total_seconds()
    return duration if duration > 0 else None


def _dimensions(bounds):
    if not bounds:
        return None
    return [round(bounds["max"][index] - bounds["min"][index], 4) for index in range(3)]


def _unpack(file, format_string):
    size = struct.calcsize("<" + format_string)
    data = file.read(size)
    if len(data) != size:
        raise struct.error("Unexpected end of COLMAP binary")
    values = struct.unpack("<" + format_string, data)
    return values[0] if len(values) == 1 else values


def _read_c_string(file):
    chunks = []
    while byte := file.read(1):
        if byte == b"\x00":
            break
        chunks.append(byte)
    return b"".join(chunks).decode("utf-8", errors="replace")


def _camera_center(quaternion, translation):
    qw, qx, qy, qz = quaternion
    rotation = [
        [1 - 2 * (qy * qy + qz * qz), 2 * (qx * qy - qz * qw), 2 * (qx * qz + qy * qw)],
        [2 * (qx * qy + qz * qw), 1 - 2 * (qx * qx + qz * qz), 2 * (qy * qz - qx * qw)],
        [2 * (qx * qz - qy * qw), 2 * (qy * qz + qx * qw), 1 - 2 * (qx * qx + qy * qy)],
    ]
    return [round(-sum(rotation[row][column] * translation[row] for row in range(3)), 5) for column in range(3)]
