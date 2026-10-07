"""Deterministic, evidence-grounded camera waypoints for completed cases."""

import json
import math
import re

from sqlmodel import Session

from backend.ai.reasoning.safety import UNSAFE_PATTERNS
from backend.evidence.graph.service import EvidenceGraphService
from backend.repositories.investigation_repository import InvestigationRepository


CAMERA_OFFSET = (1.5, 1.5, 1.5)


class EvidenceFlythroughService:
    """Build a deterministic spatial route without asserting event chronology."""

    @staticmethod
    def get_waypoints(session: Session, case_id: str) -> dict[str, object] | None:
        graph = EvidenceGraphService.get_or_build(session, case_id)
        if graph is None:
            return None

        captions = _grounded_captions(session, case_id, {node["id"] for node in graph["nodes"]})
        cluster_order = _cluster_order(graph["statistics"].get("cluster_summary", []))
        relationships_by_node = _relationship_ids_by_node(graph["relationships"])
        ordered_nodes = sorted(
            (node for node in graph["nodes"] if _position_for(node) is not None),
            key=lambda node: _spatial_sort_key(node, cluster_order),
        )

        waypoints = []
        for node in ordered_nodes:
            position = _position_for(node)
            if position is None:
                continue
            relationship_ids = relationships_by_node.get(node["id"], [])
            waypoints.append({
                "evidence_id": node["id"],
                "evidence_class": node["evidence_class"],
                "position": position,
                "camera_position": {
                    "x": round(position["x"] + CAMERA_OFFSET[0], 4),
                    "y": round(position["y"] + CAMERA_OFFSET[1], 4),
                    "z": round(position["z"] + CAMERA_OFFSET[2], 4),
                },
                "look_at": position,
                "caption": captions.get(node["id"]) or _fallback_caption(node, position),
                "cluster_id": node.get("cluster_id"),
                "relationship_ids": relationship_ids,
                "coordinate_source": node.get("coordinate_source", "image_plane_fallback"),
                "coordinate_confidence": _bounded_confidence(node.get("coordinate_confidence")),
            })

        return {
            "case_id": case_id,
            "graph_id": graph["id"],
            "ordering": "Deterministic spatial ordering by persisted cluster centroid, evidence position, and evidence ID. This is not an event chronology.",
            "waypoints": waypoints,
        }


def _position_for(node: dict[str, object]) -> dict[str, float] | None:
    coordinates = node.get("coordinates")
    if not isinstance(coordinates, dict):
        return None
    try:
        x = float(coordinates["x"])
        y = float(coordinates["y"])
        z = float(coordinates.get("z") if coordinates.get("z") is not None else 0.0)
    except (KeyError, TypeError, ValueError):
        return None
    if not all(math.isfinite(value) for value in (x, y, z)):
        return None
    return {"x": round(x, 4), "y": round(y, 4), "z": round(z, 4)}


def _cluster_order(clusters: list[dict[str, object]]) -> dict[str, int]:
    def cluster_key(cluster: dict[str, object]) -> tuple[float, float, str]:
        centroid = cluster.get("centroid")
        if not isinstance(centroid, dict):
            return (math.inf, math.inf, str(cluster.get("id", "")))
        return (float(centroid.get("y", math.inf)), float(centroid.get("x", math.inf)), str(cluster.get("id", "")))

    return {str(cluster.get("id")): index for index, cluster in enumerate(sorted(clusters, key=cluster_key))}


def _spatial_sort_key(node: dict[str, object], cluster_order: dict[str, int]) -> tuple[int, float, float, float, str]:
    position = _position_for(node) or {"x": math.inf, "y": math.inf, "z": math.inf}
    cluster_id = node.get("cluster_id")
    return (
        cluster_order.get(str(cluster_id), len(cluster_order)),
        position["y"],
        position["x"],
        position["z"],
        str(node["id"]),
    )


def _relationship_ids_by_node(relationships: list[dict[str, object]]) -> dict[str, list[str]]:
    values: dict[str, list[str]] = {}
    for relationship in relationships:
        relationship_id = str(relationship["id"])
        for node_id in (str(relationship["source_node_id"]), str(relationship["target_node_id"])):
            values.setdefault(node_id, []).append(relationship_id)
    return {node_id: sorted(ids) for node_id, ids in values.items()}


def _grounded_captions(session: Session, case_id: str, evidence_ids: set[str]) -> dict[str, str]:
    investigation = InvestigationRepository.get_latest(session, case_id)
    if investigation is None:
        return {}
    try:
        report = json.loads(investigation.result_json)
    except (TypeError, ValueError, json.JSONDecodeError):
        return {}

    captions: dict[str, str] = {}
    statements = report.get("observations", [])
    if isinstance(statements, dict):
        statements = [statements]
    if not isinstance(statements, list):
        return captions
    for statement in statements:
        if not isinstance(statement, dict):
            continue
        text = statement.get("text")
        cited_ids = statement.get("evidence_ids", [])
        if not isinstance(text, str) or not isinstance(cited_ids, list) or not _is_safe_caption(text):
            continue
        for evidence_id in sorted(str(value) for value in cited_ids if str(value) in evidence_ids):
            captions.setdefault(evidence_id, text)
    return captions


def _is_safe_caption(text: str) -> bool:
    return bool(text.strip()) and not any(re.search(pattern, text, flags=re.IGNORECASE) for pattern in UNSAFE_PATTERNS)


def _fallback_caption(node: dict[str, object], position: dict[str, float]) -> str:
    if node.get("coordinate_source") == "reconstructed_3d":
        return f"{node['evidence_class']} detected at a feature-supported reconstructed 3D location."
    source_image = node.get("source_image")
    location = (
        f"image-plane coordinates ({position['x']:.2f}, {position['y']:.2f})"
        if source_image is None
        else f"{source_image} at image-plane coordinates ({position['x']:.2f}, {position['y']:.2f})"
    )
    return f"{node['evidence_class']} detected at {location}."


def _bounded_confidence(value) -> float:
    try:
        return round(min(1.0, max(0.0, float(value))), 4)
    except (TypeError, ValueError):
        return 0.0
