"""Read-only association of detector boxes with COLMAP sparse 3D observations."""

from __future__ import annotations

import math
import struct
from dataclasses import dataclass, replace
from pathlib import Path
from statistics import median

from backend.config.settings import RAW_DIRECTORY


MINIMUM_OBSERVATIONS = 2
SUPPORT_SATURATION = 6


@dataclass(frozen=True)
class EvidenceCoordinate:
    """A deterministic coordinate assignment for one detector record."""

    x: float | None
    y: float | None
    z: float | None
    source: str
    confidence: float
    observation_count: int = 0
    central_tracks: frozenset[int] = frozenset()


def associate_detection_coordinates(detections, images, case_id: str, reconstruction) -> dict[str, EvidenceCoordinate]:
    """Associate detections with observed COLMAP 3D points when evidence supports it.

    COLMAP observations are only considered when their 2D feature locations lie inside
    a detector bounding box in the matching registered source image.  The sparse model
    is read only; a missing or incomplete model deliberately returns image-plane
    fallback coordinates rather than estimating a position.
    """

    sparse_directory = _find_sparse_directory(case_id, reconstruction)
    return associate_detections_in_sparse_model(detections, images, sparse_directory)


def associate_detections_in_sparse_model(detections, images, sparse_directory):
    """Trusted internal adapter for a separately selected model; never writes data.

    Callers must establish image identity and choose the model directory themselves.
    The normal case entry point retains its existing case-directory boundary check.
    """
    image_by_id = {image.id: image for image in images}
    fallbacks = {
        detection.id: _image_plane_fallback(detection)
        for detection in detections
    }
    if sparse_directory is None:
        return fallbacks

    try:
        observations_by_name = _read_image_observations(sparse_directory / "images.bin")
        points = _read_points(sparse_directory / "points3D.bin")
    except (OSError, ValueError, struct.error):
        return fallbacks

    if not observations_by_name or not points:
        return fallbacks

    coordinates = dict(fallbacks)
    for detection in detections:
        bounding_box = _parse_box(detection.bbox)
        image = image_by_id.get(detection.image_id)
        if bounding_box is None or image is None:
            continue

        observation_set = _observations_for_image(observations_by_name, image)
        if observation_set is None:
            continue
        matches = [
            observation
            for observation in observation_set
            if observation[2] in points and _inside_box(observation[0], observation[1], bounding_box)
        ]
        if len(matches) < MINIMUM_OBSERVATIONS:
            coordinates[detection.id] = replace(fallbacks[detection.id], observation_count=len(matches))
            continue

        coordinates[detection.id] = _reconstructed_coordinate(matches, points, bounding_box)
    return coordinates


def _find_sparse_directory(case_id: str, reconstruction) -> Path | None:
    case_directory = (RAW_DIRECTORY / case_id).resolve()
    try:
        case_directory.relative_to(RAW_DIRECTORY.resolve())
    except ValueError:
        return None

    candidates = []
    persisted_path = getattr(reconstruction, "sparse_path", None)
    if persisted_path:
        candidate = Path(persisted_path).resolve()
        try:
            candidate.relative_to(case_directory)
            candidates.append(candidate)
        except ValueError:
            pass
    candidates.extend((case_directory / "sparse" / "0", case_directory / "sparse", case_directory / "dense" / "sparse"))
    for candidate in candidates:
        if (candidate / "images.bin").is_file() and (candidate / "points3D.bin").is_file():
            return candidate
    return None


def _read_image_observations(path: Path) -> dict[str, list[tuple[float, float, int]]]:
    """Read only the 2D feature observation fields required from COLMAP images.bin."""

    values: dict[str, list[tuple[float, float, int]]] = {}
    with path.open("rb") as stream:
        image_count = _unpack(stream, "<Q")[0]
        for _ in range(image_count):
            _unpack(stream, "<i")
            _unpack(stream, "<ddddddd")  # quaternion (4) and translation (3)
            _unpack(stream, "<i")
            image_name = _read_c_string(stream)
            point_count = _unpack(stream, "<Q")[0]
            observations = [
                (float(x), float(y), int(point_id))
                for x, y, point_id in (_unpack(stream, "<ddq") for _ in range(point_count))
                if point_id >= 0
            ]
            values[_normalise_name(image_name)] = observations
    return values


def _read_points(path: Path) -> dict[int, tuple[float, float, float, float]]:
    """Read sparse point coordinates and reprojection errors from points3D.bin."""

    points: dict[int, tuple[float, float, float, float]] = {}
    with path.open("rb") as stream:
        point_count = _unpack(stream, "<Q")[0]
        for _ in range(point_count):
            point_id = int(_unpack(stream, "<Q")[0])
            x, y, z = _unpack(stream, "<ddd")
            _unpack(stream, "<BBB")
            error = float(_unpack(stream, "<d")[0])
            track_length = _unpack(stream, "<Q")[0]
            stream.seek(track_length * 8, 1)  # int32 image_id + int32 point2D_idx
            points[point_id] = (float(x), float(y), float(z), error)
    return points


def _reconstructed_coordinate(matches, points, bounding_box) -> EvidenceCoordinate:
    center_x = (bounding_box[0] + bounding_box[2]) / 2
    center_y = (bounding_box[1] + bounding_box[3]) / 2
    half_diagonal = max(math.hypot(bounding_box[2] - bounding_box[0], bounding_box[3] - bounding_box[1]) / 2, 1.0)
    selected_points = [points[point_id] for _, _, point_id in matches]
    proximity = sum(max(0.0, 1 - math.hypot(x - center_x, y - center_y) / half_diagonal) for x, y, _ in matches) / len(matches)
    support = min(len(matches) / SUPPORT_SATURATION, 1.0)
    reprojection_quality = sum(1 / (1 + max(point[3], 0)) for point in selected_points) / len(selected_points)
    confidence = min(1.0, 0.35 + 0.35 * support + 0.2 * proximity + 0.1 * reprojection_quality)
    return EvidenceCoordinate(
        x=round(float(median(point[0] for point in selected_points)), 6),
        y=round(float(median(point[1] for point in selected_points)), 6),
        z=round(float(median(point[2] for point in selected_points)), 6),
        source="reconstructed_3d",
        confidence=round(confidence, 4),
        observation_count=len(matches),
        central_tracks=frozenset(pid for x, y, pid in matches
            if abs(x-center_x) <= .35*(bounding_box[2]-bounding_box[0])
            and abs(y-center_y) <= .35*(bounding_box[3]-bounding_box[1])),
    )


def _image_plane_fallback(detection) -> EvidenceCoordinate:
    bounding_box = _parse_box(detection.bbox)
    if bounding_box is None:
        return EvidenceCoordinate(None, None, None, "image_plane_fallback", 0.0)
    return EvidenceCoordinate(
        x=round((bounding_box[0] + bounding_box[2]) / 2, 6),
        y=round((bounding_box[1] + bounding_box[3]) / 2, 6),
        z=None,
        source="image_plane_fallback",
        confidence=0.0,
    )


def _observations_for_image(observations_by_name, image):
    for candidate in (_normalise_name(image.file_path), _normalise_name(image.file_name)):
        if candidate in observations_by_name:
            return observations_by_name[candidate]
    return None


def _normalise_name(value) -> str:
    return Path(str(value)).name.casefold()


def _parse_box(value) -> tuple[float, float, float, float] | None:
    if not value:
        return None
    try:
        import json

        parsed = json.loads(value) if isinstance(value, str) else value
        if not isinstance(parsed, list) or len(parsed) != 4:
            return None
        left, top, right, bottom = (float(item) for item in parsed)
        return (left, top, right, bottom) if right >= left and bottom >= top else None
    except (TypeError, ValueError, json.JSONDecodeError):
        return None


def _inside_box(x: float, y: float, bounding_box: tuple[float, float, float, float]) -> bool:
    return bounding_box[0] <= x <= bounding_box[2] and bounding_box[1] <= y <= bounding_box[3]


def _read_c_string(stream) -> str:
    chunks = bytearray()
    while True:
        character = stream.read(1)
        if not character:
            raise ValueError("Unexpected end of COLMAP images.bin")
        if character == b"\x00":
            return chunks.decode("utf-8", errors="replace")
        chunks.extend(character)


def _unpack(stream, format_string: str):
    size = struct.calcsize(format_string)
    data = stream.read(size)
    if len(data) != size:
        raise ValueError("Unexpected end of COLMAP binary model")
    return struct.unpack(format_string, data)
