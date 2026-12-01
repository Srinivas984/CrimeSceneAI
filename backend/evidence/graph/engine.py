import json
import math
from collections import Counter, defaultdict
from datetime import datetime
from itertools import combinations
from uuid import NAMESPACE_URL, uuid5

from backend.evidence.class_registry import map_evidence_label
from backend.evidence.graph.registration import associate_detection_coordinates
from backend.evidence.graph.entity_linking import shared_track_groups
from backend.detection.deduplication import deduplicate_same_image_detections
from backend.config.settings import FORENSIC_DETECTION_DEDUPLICATION_IOU
from backend.models.evidence_graph import EvidenceGraphNode, EvidenceGraphRelationship


EVIDENCE_GRAPH_BUILD_VERSION = 4


def build_evidence_graph(detections, images, case, reconstruction) -> tuple[list[EvidenceGraphNode], list[EvidenceGraphRelationship], dict[str, object], list[dict[str, str]]]:
    image_names = {image.id: image.file_name for image in images}
    detections = deduplicate_same_image_detections(detections, FORENSIC_DETECTION_DEDUPLICATION_IOU)
    coordinates = associate_detection_coordinates(detections, images, case.id, reconstruction)
    inferred = {item: _stable_id("track-group", case.id, *group)
                for group in shared_track_groups(detections, coordinates) for item in group}
    nodes = []
    for detection in sorted(detections, key=lambda item: (item.created_at, item.id)):
        original_class = detection.source_class or detection.object_name
        evidence_class = map_evidence_label(original_class)
        bounding_box = _parse_box(detection.bbox)
        center = _box_center(bounding_box)
        coordinate = coordinates[detection.id]
        nodes.append(EvidenceGraphNode(
            id=_stable_id("node", detection.id),
            graph_id="",
            detection_id=detection.id,
            evidence_class=evidence_class,
            original_detector_class=original_class,
            confidence=detection.confidence,
            bounding_box=json.dumps(bounding_box) if bounding_box else None,
            source_image=image_names.get(detection.image_id),
            source_image_id=detection.image_id,
            coordinate_x=coordinate.x,
            coordinate_y=coordinate.y,
            coordinate_z=coordinate.z,
            coordinate_source=coordinate.source,
            coordinate_confidence=coordinate.confidence,
            metadata_json=json.dumps({
                "detection_id": detection.id,
                "entity_id": detection.entity_id,
                "estimated_track_group": inferred.get(detection.id),
                "created_at": detection.created_at.isoformat(),
                "processed_image": detection.processed_image,
                "image_plane_coordinates": {"x": center[0], "y": center[1]} if center else None,
                "colmap_observation_count": coordinate.observation_count,
            }),
        ))

    relationships = _build_relationships(nodes)
    cluster_summary = _assign_clusters(nodes, relationships)
    statistics = _build_statistics(nodes, relationships, cluster_summary)
    timeline = _build_timeline(case, images, detections, reconstruction)
    return nodes, relationships, statistics, timeline


def _build_relationships(nodes: list[EvidenceGraphNode]) -> list[EvidenceGraphRelationship]:
    relationships = []
    for first, second in combinations(nodes, 2):
        same_image = first.source_image_id == second.source_image_id
        first_position = _image_plane_position(first)
        second_position = _image_plane_position(second)
        if same_image and first_position is not None and second_position is not None:
            distance = math.dist(first_position, second_position)
            pair_confidence = min(first.confidence, second.confidence)
            first_box = _parse_box(first.bounding_box)
            second_box = _parse_box(second.bounding_box)
            diagonal = max((_box_diagonal(first_box) + _box_diagonal(second_box)) / 2, 1.0)
            _add_relationship(relationships, first, second, "NEAR" if distance <= diagonal * 2.5 else "FAR", distance, pair_confidence, True)

            if abs(first_position[0] - second_position[0]) >= 1:
                relation = "LEFT_OF" if first_position[0] < second_position[0] else "RIGHT_OF"
                _add_relationship(relationships, first, second, relation, distance, pair_confidence, True)
            if abs(first_position[1] - second_position[1]) >= 1:
                relation = "ABOVE" if first_position[1] < second_position[1] else "BELOW"
                _add_relationship(relationships, first, second, relation, distance, pair_confidence, True)

            overlap = _intersection_over_union(first_box, second_box)
            if overlap > 0:
                _add_relationship(relationships, first, second, "OVERLAPS", distance, round(pair_confidence * overlap, 4), True, {"iou": overlap})
            if _contains(first_box, second_box):
                _add_relationship(relationships, second, first, "INSIDE", distance, pair_confidence, True)
            elif _contains(second_box, first_box):
                _add_relationship(relationships, first, second, "INSIDE", distance, pair_confidence, True)
        elif first.evidence_class == second.evidence_class and first.evidence_class != "Unknown":
            _add_relationship(relationships, first, second, "CONNECTED_TO", None, round(min(first.confidence, second.confidence) * 0.75, 4), False)
    return relationships


def _add_relationship(collection, source, target, relationship, distance, confidence, same_image, metadata=None):
    collection.append(EvidenceGraphRelationship(
        id=_stable_id("relationship", source.id, target.id, relationship),
        graph_id="",
        source_node_id=source.id,
        target_node_id=target.id,
        relationship=relationship,
        distance=round(distance, 4) if distance is not None else None,
        confidence=confidence,
        same_image=same_image,
        metadata_json=json.dumps(metadata or {}),
    ))


def _assign_clusters(nodes, relationships) -> list[dict[str, object]]:
    parents = {node.id: node.id for node in nodes}

    def find(node_id):
        while parents[node_id] != node_id:
            parents[node_id] = parents[parents[node_id]]
            node_id = parents[node_id]
        return node_id

    def union(first_id, second_id):
        first_root, second_root = find(first_id), find(second_id)
        if first_root != second_root:
            parents[second_root] = first_root

    for relationship in relationships:
        if relationship.relationship in {"NEAR", "OVERLAPS", "INSIDE", "CONNECTED_TO"}:
            union(relationship.source_node_id, relationship.target_node_id)

    components = defaultdict(list)
    for node in nodes:
        components[find(node.id)].append(node)

    summaries = []
    for index, members in enumerate(sorted(components.values(), key=lambda items: min(item.id for item in items)), start=1):
        cluster_id = f"cluster-{index:03d}"
        for node in members:
            node.cluster_id = cluster_id
        coordinate_nodes = [(node, _image_plane_position(node)) for node in members]
        coordinate_nodes = [(node, position) for node, position in coordinate_nodes if position is not None]
        centroid = {
            "x": round(sum(position[0] for _, position in coordinate_nodes) / len(coordinate_nodes), 4),
            "y": round(sum(position[1] for _, position in coordinate_nodes) / len(coordinate_nodes), 4),
        } if coordinate_nodes else None
        summaries.append({
            "id": cluster_id,
            "node_count": len(members),
            "classes": dict(sorted(Counter(node.evidence_class for node in members).items())),
            "centroid": centroid,
            "node_ids": [node.id for node in sorted(members, key=lambda item: item.id)],
        })
    return summaries


def _build_statistics(nodes, relationships, cluster_summary):
    coordinate_nodes = [(node, _image_plane_position(node)) for node in nodes]
    coordinate_nodes = [(node, position) for node, position in coordinate_nodes if position is not None]
    scene_centroid = {
        "x": round(sum(position[0] for _, position in coordinate_nodes) / len(coordinate_nodes), 4),
        "y": round(sum(position[1] for _, position in coordinate_nodes) / len(coordinate_nodes), 4),
    } if coordinate_nodes else None
    dimensions = _scene_dimensions(coordinate_nodes)
    nearest_neighbors, distance_matrix = _spatial_matrix(nodes)
    histogram = Counter(_confidence_bin(node.confidence) for node in nodes)
    return {
        "build_version": EVIDENCE_GRAPH_BUILD_VERSION,
        "node_count": len(nodes),
        "relationship_count": len(relationships),
        "top_evidence_classes": dict(sorted(Counter(node.evidence_class for node in nodes).items(), key=lambda item: (-item[1], item[0]))),
        "object_frequency": dict(sorted(Counter(node.evidence_class for node in nodes).items())),
        "evidence_heat_map": [{"node_id": node.id, "image_id": node.source_image_id, "x": position[0], "y": position[1], "class": node.evidence_class, "confidence": node.confidence} for node, position in coordinate_nodes],
        "confidence_histogram": {label: histogram[label] for label in ["0.0-0.2", "0.2-0.4", "0.4-0.6", "0.6-0.8", "0.8-1.0"]},
        "relationship_counts": dict(sorted(Counter(item.relationship for item in relationships).items())),
        "cluster_summary": cluster_summary,
        "nearest_neighbors": nearest_neighbors,
        "distance_matrix": distance_matrix,
        "scene_centroid": scene_centroid,
        "scene_dimensions": dimensions,
        "object_density": round(len(coordinate_nodes) / max(dimensions["width"] * dimensions["height"], 1), 8) if dimensions else 0,
        "three_d_registration": {
            "registered_count": sum(node.coordinate_source == "reconstructed_3d" for node in nodes),
            "fallback_count": sum(node.coordinate_source != "reconstructed_3d" for node in nodes),
        },
    }


def _spatial_matrix(nodes):
    matrix = []
    nearest_neighbors = []
    for source in nodes:
        candidates = []
        values = []
        for target in nodes:
            if source.id == target.id:
                values.append(0)
            elif source.source_image_id == target.source_image_id and _image_plane_position(source) is not None and _image_plane_position(target) is not None:
                distance = math.dist(_image_plane_position(source), _image_plane_position(target))
                values.append(round(distance, 4))
                candidates.append((distance, target))
            else:
                values.append(None)
        matrix.append(values)
        if candidates:
            distance, target = min(candidates, key=lambda item: (item[0], item[1].id))
            nearest_neighbors.append({"node_id": source.id, "neighbor_id": target.id, "distance": round(distance, 4)})
    return nearest_neighbors, {"node_ids": [node.id for node in nodes], "values": matrix}


def _build_timeline(case, images, detections, reconstruction):
    events = [{"timestamp": case.created_at.isoformat(), "event": "Case Created", "detail": "Case record created", "type": "CASE_CREATED"}]
    if images:
        events.append({"timestamp": min(image.uploaded_at for image in images).isoformat(), "event": "Image Uploaded", "detail": f"{len(images)} source image(s) persisted", "type": "IMAGE_UPLOADED"})
    if detections:
        events.append({"timestamp": max(detection.created_at for detection in detections).isoformat(), "event": "Detection Completed", "detail": f"{len(detections)} evidence detection(s) persisted", "type": "DETECTION_COMPLETED"})
    if reconstruction and reconstruction.status == "COMPLETED":
        events.append({"timestamp": reconstruction.updated_at.isoformat(), "event": "Reconstruction Completed", "detail": "Dense reconstruction record completed", "type": "RECONSTRUCTION_COMPLETED"})
    now = datetime.utcnow().isoformat()
    events.extend([
        {"timestamp": now, "event": "Evidence Graph Built", "detail": "Deterministic evidence graph persisted", "type": "GRAPH_BUILT"},
        {"timestamp": now, "event": "Spatial Analysis Finished", "detail": "Deterministic spatial relationships persisted", "type": "SPATIAL_ANALYSIS_FINISHED"},
    ])
    return sorted(events, key=lambda item: (item["timestamp"], item["type"]))


def _parse_box(value):
    if not value:
        return None
    try:
        parsed = json.loads(value) if isinstance(value, str) else value
        if not isinstance(parsed, list) or len(parsed) != 4:
            return None
        box = [float(item) for item in parsed]
        if box[2] < box[0] or box[3] < box[1]:
            return None
        return box
    except (TypeError, ValueError, json.JSONDecodeError):
        return None


def _box_center(box):
    return ((box[0] + box[2]) / 2, (box[1] + box[3]) / 2) if box else None


def _box_diagonal(box):
    return math.hypot(box[2] - box[0], box[3] - box[1]) if box else 1.0


def _distance(first, second):
    if first.coordinate_z is not None and second.coordinate_z is not None:
        return math.dist((first.coordinate_x, first.coordinate_y, first.coordinate_z), (second.coordinate_x, second.coordinate_y, second.coordinate_z))
    return math.dist((first.coordinate_x, first.coordinate_y), (second.coordinate_x, second.coordinate_y))


def _intersection_over_union(first, second):
    if not first or not second:
        return 0
    left, top = max(first[0], second[0]), max(first[1], second[1])
    right, bottom = min(first[2], second[2]), min(first[3], second[3])
    intersection = max(0, right - left) * max(0, bottom - top)
    union = (first[2] - first[0]) * (first[3] - first[1]) + (second[2] - second[0]) * (second[3] - second[1]) - intersection
    return round(intersection / union, 6) if union > 0 else 0


def _contains(container, contained):
    return bool(container and contained and container[0] <= contained[0] and container[1] <= contained[1] and container[2] >= contained[2] and container[3] >= contained[3])


def _scene_dimensions(nodes):
    if not nodes:
        return None
    x_values = [position[0] for _, position in nodes]
    y_values = [position[1] for _, position in nodes]
    return {"min_x": min(x_values), "max_x": max(x_values), "min_y": min(y_values), "max_y": max(y_values), "width": round(max(x_values) - min(x_values), 4), "height": round(max(y_values) - min(y_values), 4)}


def _confidence_bin(confidence):
    index = min(int(max(confidence, 0) * 5), 4)
    return ["0.0-0.2", "0.2-0.4", "0.4-0.6", "0.6-0.8", "0.8-1.0"][index]


def _image_plane_position(node):
    try:
        metadata = json.loads(node.metadata_json or "{}")
        position = metadata.get("image_plane_coordinates")
        if isinstance(position, dict) and position.get("x") is not None and position.get("y") is not None:
            return (float(position["x"]), float(position["y"]))
    except (TypeError, ValueError, json.JSONDecodeError):
        pass
    if node.coordinate_source == "image_plane_fallback" and node.coordinate_x is not None and node.coordinate_y is not None:
        return (node.coordinate_x, node.coordinate_y)
    return None


def _stable_id(*parts):
    return str(uuid5(NAMESPACE_URL, ":".join(str(part) for part in parts)))
