"""Read-only scene projection. Observations, geometry and hypotheses stay distinct.

COLMAP's world frame has arbitrary scale and orientation. No metric scale, floor,
object surface, or physical identity is assumed by this adapter.
"""
import json
import math
import struct
from pathlib import Path

from backend.config.settings import POINT_CLOUD_DIRECTORY, RAW_DIRECTORY
from backend.evidence.graph.registration import _find_sparse_directory, _unpack, _read_c_string
from backend.reconstruction.intelligence import inspect_reconstruction, _read_ply_vertex_count
from backend.models.job import ProcessingJob
from sqlmodel import select
from backend.repositories.case_repository import CaseRepository
from backend.repositories.evidence_graph_repository import EvidenceGraphRepository
from backend.reconstruction.scene_structure import add_scene_structure
from backend.reconstruction.scene_queries import metric_question


def rotation_matrix(q):
    norm = math.sqrt(sum(v * v for v in q))
    if not math.isfinite(norm) or norm < 1e-12:
        raise ValueError("Invalid camera quaternion")
    w, x, y, z = (v / norm for v in q)
    return [[1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)],
            [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)],
            [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)]]


def camera_pose(q, t):
    """COLMAP: Xcamera = R Xworld + t; camera looks +Z, up is -Y."""
    r = rotation_matrix(q)
    return {"position": [-sum(r[j][i]*t[j] for j in range(3)) for i in range(3)],
            "forward": r[2], "up": [-v for v in r[1]]}


def read_scene_cameras(directory, images):
    if directory is None:
        return [], []
    by_name = {Path(i.file_path).name.casefold(): i for i in images}
    by_name.update({i.file_name.casefold(): i for i in images})
    intrinsics, cameras, warnings = {}, [], []
    # Parameter counts defined by COLMAP sensor/models.h; fail closed on unknown models.
    counts = {0: 3, 1: 4, 2: 4, 3: 5, 4: 8, 5: 8, 6: 12, 7: 5, 8: 4, 9: 5, 10: 12, 11: 16}
    try:
        with (directory / "cameras.bin").open("rb") as stream:
            for _ in range(_unpack(stream, "<Q")[0]):
                camera_id, model_id, width, height = _unpack(stream, "<iiQQ")
                if model_id not in counts:
                    raise ValueError("Unknown COLMAP camera model")
                parameters = list(_unpack(stream, "<" + "d" * counts[model_id]))
                intrinsics[camera_id] = {"model_id": model_id, "width": width, "height": height, "parameters": parameters}
    except (OSError, ValueError, struct.error) as error:
        warnings.append(f"Camera intrinsics unavailable: {type(error).__name__}")
    try:
        with (directory / "images.bin").open("rb") as stream:
            for _ in range(_unpack(stream, "<Q")[0]):
                image_id = _unpack(stream, "<i")[0]
                q, t = _unpack(stream, "<dddd"), _unpack(stream, "<ddd")
                camera_id = _unpack(stream, "<i")[0]
                name = _read_c_string(stream)
                count = _unpack(stream, "<Q")[0]
                stream.seek(count * 24, 1)
                image = by_name.get(Path(name).name.casefold())
                pose = camera_pose(q, t)
                if not all(math.isfinite(v) for values in pose.values() for v in values):
                    raise ValueError("Nonfinite camera pose")
                cameras.append({"id": str(image_id), "image_id": image.id if image else None,
                                "name": image.file_name if image else Path(name).name,
                                "intrinsics": intrinsics.get(camera_id), "status": "ESTIMATED",
                                "source": "colmap_registered_camera", **pose})
    except (OSError, ValueError, struct.error):
        cameras = []
        warnings.append("Registered camera poses could not be read; no poses were invented.")
    return sorted(cameras, key=lambda c: int(c["id"])), warnings


def evidence_category(name):
    value = name.lower().replace("-", " ")
    for category, words in (("Weapons", ("gun", "knife", "blade", "hammer", "weapon", "shotgun")),
                            ("Blood evidence", ("blood",)), ("Body observations", ("body", "victim", "human")),
                            ("Footprints", ("footprint", "shoe print")), ("Fingerprints", ("finger",)),
                            ("Bullet evidence", ("bullet", "casing"))):
        if any(word in value for word in words):
            return category
    return "Other objects"


def _json(value, default):
    try:
        return json.loads(value) if value else default
    except (TypeError, ValueError):
        return default


def build_scene(session, case_id, include_low_confidence=False):
    case = CaseRepository.get_case_by_id(session, case_id)
    if case is None:
        return None
    images = CaseRepository.get_images(session, case_id)
    detections = CaseRepository.get_detections(session, case_id, include_low_confidence)
    reconstruction = CaseRepository.get_reconstruction(session, case_id)
    graph = EvidenceGraphRepository.get_graph(session, case_id)
    nodes = EvidenceGraphRepository.get_nodes(session, graph.id) if graph else []
    by_detection = {n.detection_id: n for n in nodes}
    directory = _find_sparse_directory(case_id, reconstruction)
    cameras, warnings = read_scene_cameras(directory, images)
    if case.description and case.description.startswith('DETECTION RECOVERY PREVIEW.'):
        warnings.insert(0, case.description)
    try:
        intelligence = inspect_reconstruction(case_id, images, reconstruction)
    except (OSError, ValueError, struct.error):
        intelligence = {"statistics": {}, "quality_metrics": {}, "views": {}}
        warnings.append("Reconstruction artifacts are incomplete or unreadable.")
    observations = []
    for i, detection in enumerate(sorted(detections, key=lambda d: (d.created_at, d.id)), 1):
        node = by_detection.get(detection.id)
        xyz = [node.coordinate_x, node.coordinate_y, node.coordinate_z] if node else None
        registered = bool(node and node.coordinate_source == "reconstructed_3d" and
                          all(v is not None and math.isfinite(v) for v in xyz))
        observations.append({"id": detection.id, "label": f"E{i:03}", "node_id": node.id if node else None,
                             "entity_id": detection.entity_id, "class": detection.object_name,
                             "source_class": detection.source_class, "category": evidence_category(detection.object_name),
                             "confidence": detection.confidence, "low_confidence": detection.low_confidence,
                             "image_id": detection.image_id, "bbox": _json(detection.bbox, None),
                             "position": xyz if registered else None,
                             "coordinate_source": "reconstructed_3d" if registered else "image_plane_fallback",
                             "coordinate_confidence": max(0, min(1, node.coordinate_confidence)) if registered else 0,
                             "status": "ESTIMATED" if registered else "UNKNOWN",
                             "segmentation": None, "dimensions": None})
    node_ids = {o["node_id"] for o in observations}
    for obs in observations:
        node = by_detection.get(obs["id"])
        if node and not obs["entity_id"]:
            group = _json(node.metadata_json, {}).get("estimated_track_group")
            if group:
                obs.update(entity_id=group, identity_status="ESTIMATED")
    relationships = [{"id": r.id, "source": r.source_node_id, "target": r.target_node_id,
                      "type": r.relationship, "confidence": r.confidence, "distance": r.distance,
                      "coordinate_frame": "source_image_pixels" if r.same_image else "semantic",
                      "same_image": r.same_image} for r in (EvidenceGraphRepository.get_relationships(session, graph.id) if graph else [])
                     if r.source_node_id in node_ids and r.target_node_id in node_ids]
    dense = POINT_CLOUD_DIRECTORY / case_id / "fused.ply"
    if not dense.is_file():
        dense = RAW_DIRECTORY / case_id / "dense" / "fused.ply"
    mesh = RAW_DIRECTORY / case_id / "dense" / "scene-mesh.ply"
    if dense.is_file():
        intelligence["statistics"]["dense_points"] = _read_ply_vertex_count(dense)
    if len(cameras) < 3:
        warnings.append("Fewer than three cameras registered: scene coverage is limited.")
    # A display-quality warning, not a forensic accuracy threshold.
    if intelligence["statistics"].get("dense_points", 0) < 10000:
        warnings.append("Insufficient dense geometry for a convincing room; use original evidence to inspect details.")
    warnings.append("COLMAP scale and gravity are uncalibrated. Measurements are reconstruction units, not metres or physical heights.")
    warnings.append("Registered evidence is a feature-supported location estimate; a bounding box may contain background points.")
    job = session.exec(select(ProcessingJob).where(ProcessingJob.case_id == case_id)).first()
    return add_scene_structure({"version": 1, "case_id": case.id, "title": case.title, "status": case.status,
            "processing": {"id":job.id,"status":job.status,"stage":job.current_stage,"progress":job.progress} if job else None,
            "provenance": "photographic_reconstruction", "units": "reconstruction units", "metric_scale": None,
            "up_axis": None, "warnings": warnings,
            "geometry": {"point_cloud_url": f"/api/assets/point-clouds/{case_id}/fused.ply" if dense.is_file() else None,
                         "mesh_url": f"/api/cases/{case_id}/scene/mesh" if mesh.is_file() else None,
                         "mesh_status": "ESTIMATED" if mesh.is_file() else "UNKNOWN",
                         "preview": intelligence["views"].get("sparse", {}).get("points", [])},
            "evidence": observations, "cameras": cameras, "relationships": relationships,
            "images": [{"id": i.id, "file_name": i.file_name,
                        "url": f"/api/assets/cases/{case_id}/images/{i.id}/raw"} for i in images],
            "quality": {**intelligence["statistics"], "registered_evidence": sum(o["position"] is not None for o in observations),
                        "observations": len(observations), "scene_coverage": None, "positional_error": None,
                        "average_coordinate_confidence": (sum(o["coordinate_confidence"] for o in observations if o["position"]) /
                                                          max(sum(o["position"] is not None for o in observations), 1))},
            "trajectories": [], "annotations": []})


def answer_scene_question(scene, question):
    """Retrieval-only assistant: no model guesses about crime, identity or chronology."""
    q = question.casefold()
    observations = scene["evidence"]
    if any(word in q for word in ("killed", "murder", "suicide", "caused", "attacker", "who did")):
        return {"answer": "The recorded scene does not establish causation, identity or manner of death.", "evidence_ids": []}
    if "camera" in q:
        return {"answer": f'{len(scene["cameras"])} registered camera poses are available. Open Cameras to visit them.', "evidence_ids": []}
    metric=metric_question(scene, question)
    if metric is not None:
        return metric
    if "low confidence" in q:
        found = [o for o in observations if o["low_confidence"]]
    elif "multiple" in q or "same object" in q:
        found = [o for o in observations if o.get("entity_id") and sum(p.get("entity_id") == o["entity_id"] for p in observations) > 1]
    elif "inferred" in q or "unknown" in q:
        found = [o for o in observations if o["position"] is None]
    elif "weapon" in q:
        found = [o for o in observations if o["category"] == "Weapons"]
    else:
        found = [o for o in observations if o["class"].casefold() in q or (o.get("source_class") or "___").casefold() in q]
    if not found:
        return {"answer": "No matching recorded observations were found. Unlinked observations do not establish a count of physical objects.", "evidence_ids": []}
    return {"answer": "; ".join(f'{o["label"]}: {o["class"]} observation, '
                                 + (f'{o["confidence"]:.0%} detection confidence, ' if o["confidence"] is not None else 'authored synthetic reference, not a prediction, ')
                                 + ((f'authored position {o["position"]}' if o.get('coordinate_source') == 'synthetic_ground_truth'
                                     else f'reconstructed position {o["position"]}') if o["position"] else '3D position unknown') for o in found),
            "evidence_ids": [o["id"] for o in found]}
