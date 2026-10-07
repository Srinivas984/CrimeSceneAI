"""Opt-in, geometry-only observations for a stored detector region.

This module intentionally does not use an injury classifier or infer a medical or
legal conclusion.  It only measures the selected image region and maps a small
set of contour heuristics to the restricted vocabulary persisted by the model.
"""

from __future__ import annotations

import json
import math
from datetime import datetime
from pathlib import Path

import cv2
import numpy as np
from sqlmodel import Session

from backend.models.detection import Detection
from backend.models.image import Image
from backend.models.injury_analysis import (
    GEOMETRY_OBSERVATION_DISCLAIMER,
    INJURY_TYPES,
    InjuryAnalysis,
)
from backend.repositories.injury_analysis_repository import InjuryAnalysisRepository


# These terms can never enter the generated descriptive or weapon-hint fields.
# The required disclaimer is intentionally separate and fixed.
_PROHIBITED_CLAIM_TERMS = (
    "homicide",
    "suicide",
    "accident",
    "natural death",
    "murder",
    "killer",
    "attacker",
    "perpetrator",
    "cause of death",
)


class InjuryAnalysisService:
    """Creates one conservative, rules-based result when a user explicitly asks."""

    @staticmethod
    def analyze_detection(session: Session, detection_id: str) -> InjuryAnalysis | None:
        detection = session.get(Detection, detection_id)
        if detection is None:
            return None
        image = session.get(Image, detection.image_id)
        if image is None:
            raise ValueError("Detection source image is unavailable")

        result = _measure_region(Path(image.file_path), detection.bbox)
        _validate_result(result)

        analysis = InjuryAnalysisRepository.get_for_detection(session, detection_id)
        if analysis is None:
            analysis = InjuryAnalysis(
                detection_id=detection_id,
                injury_type=result["injury_type"],
                weapon_class_hint=result["weapon_class_hint"],
                confidence=result["confidence"],
                measured_features=json.dumps(result["measured_features"], sort_keys=True),
                description=result["description"],
                disclaimer=GEOMETRY_OBSERVATION_DISCLAIMER,
            )
        else:
            analysis.injury_type = result["injury_type"]
            analysis.weapon_class_hint = result["weapon_class_hint"]
            analysis.confidence = result["confidence"]
            analysis.measured_features = json.dumps(result["measured_features"], sort_keys=True)
            analysis.description = result["description"]
            analysis.disclaimer = GEOMETRY_OBSERVATION_DISCLAIMER
            analysis.updated_at = datetime.utcnow()
        return InjuryAnalysisRepository.save(session, analysis)

    @staticmethod
    def list_case_results(session: Session, case_id: str) -> list[dict[str, object]]:
        results: list[dict[str, object]] = []
        for analysis in InjuryAnalysisRepository.list_for_case(session, case_id):
            detection = session.get(Detection, analysis.detection_id)
            if detection is None:
                continue
            image = session.get(Image, detection.image_id)
            if image is None:
                continue
            results.append(_serialize(analysis, detection, image))
        return results

    @staticmethod
    def get_detection_result(session: Session, detection_id: str) -> dict[str, object] | None:
        analysis = InjuryAnalysisRepository.get_for_detection(session, detection_id)
        if analysis is None:
            return None
        detection = session.get(Detection, analysis.detection_id)
        image = session.get(Image, detection.image_id) if detection else None
        return _serialize(analysis, detection, image) if detection and image else None

    @staticmethod
    def build_briefing_findings(results: list[dict[str, object]], graph: dict[str, object]) -> list[dict[str, object]]:
        """Attach persisted graph citations to opt-in injury findings without changing either source."""

        nodes_by_detection = {
            node.get("metadata", {}).get("detection_id"): node
            for node in graph.get("nodes", [])
            if isinstance(node.get("metadata"), dict) and node["metadata"].get("detection_id")
        }
        relationships = graph.get("relationships", [])
        findings: list[dict[str, object]] = []
        for result in results:
            detection_id = result["detection_id"]
            node = nodes_by_detection.get(detection_id)
            evidence_ids = [node["id"]] if node else []
            relationship_ids = [
                relationship["id"] for relationship in relationships
                if node and node["id"] in {relationship["source_node_id"], relationship["target_node_id"]}
            ]
            findings.append({
                "id": result["id"],
                "detection_id": detection_id,
                "evidence_ids": evidence_ids,
                "relationship_ids": relationship_ids,
                "injury_type": result["injury_type"],
                "weapon_class_hint": result["weapon_class_hint"],
                "confidence": result["confidence"],
                "description": result["description"],
                "disclaimer": GEOMETRY_OBSERVATION_DISCLAIMER,
            })
        return findings


def _measure_region(image_path: Path, bbox_value: str | None) -> dict[str, object]:
    bbox = _parse_bbox(bbox_value)
    source = cv2.imread(str(image_path), cv2.IMREAD_COLOR)
    if source is None or bbox is None:
        return _undetermined_result("The selected detection region could not be measured from its source image.")

    image_height, image_width = source.shape[:2]
    left, top, right, bottom = _clamp_bbox(bbox, image_width, image_height)
    if right - left < 4 or bottom - top < 4:
        return _undetermined_result("The selected detection region is too small for a geometry observation.")

    region = source[top:bottom, left:right]
    features = _extract_features(region, left, top, right, bottom, image_width, image_height)
    injury_type, hint, confidence = _classify(features)
    description = _describe(features, injury_type)
    return {
        "injury_type": injury_type,
        "weapon_class_hint": hint,
        "confidence": confidence,
        "measured_features": features,
        "description": description,
    }


def _extract_features(region: np.ndarray, left: int, top: int, right: int, bottom: int, image_width: int, image_height: int) -> dict[str, object]:
    height, width = region.shape[:2]
    gray = cv2.cvtColor(region, cv2.COLOR_BGR2GRAY)
    edges = cv2.Canny(gray, 60, 160)
    contours, _ = cv2.findContours(edges, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
    valid_contours = [contour for contour in contours if cv2.contourArea(contour) >= 4]
    largest = max(valid_contours, key=cv2.contourArea, default=None)

    edge_density = float(np.count_nonzero(edges)) / float(max(width * height, 1))
    contour_area = float(cv2.contourArea(largest)) if largest is not None else 0.0
    perimeter = float(cv2.arcLength(largest, True)) if largest is not None else 0.0
    hull_area = float(cv2.contourArea(cv2.convexHull(largest))) if largest is not None else 0.0
    regularity = contour_area / hull_area if hull_area > 0 else 0.0
    compactness = (4 * math.pi * contour_area / (perimeter * perimeter)) if perimeter > 0 else 0.0
    orientation = _orientation_degrees(largest)
    maximum_area = max(contour_area, 1.0)
    small_contours = [contour for contour in valid_contours if 4 <= cv2.contourArea(contour) <= maximum_area * 0.08]
    stippling_proxy = min(1.0, len(small_contours) / 30.0)
    aspect_ratio = round(max(width, height) / max(min(width, height), 1), 4)
    center_x = (left + right) / 2 / max(image_width, 1)
    center_y = (top + bottom) / 2 / max(image_height, 1)

    return {
        "bbox_xyxy": [left, top, right, bottom],
        "size_pixels": {"width": width, "height": height, "area": width * height},
        "aspect_ratio": aspect_ratio,
        "edge_density": round(edge_density, 4),
        "edge_regularity": round(max(0.0, min(1.0, regularity)), 4),
        "contour_compactness": round(max(0.0, min(1.0, compactness)), 4),
        "contour_count": len(valid_contours),
        "stippling_proxy": round(stippling_proxy, 4),
        "orientation_degrees": round(orientation, 2),
        "relative_image_position": _position_label(center_x, center_y),
        "measurement_method": "rules-based contour geometry v1",
    }


def _classify(features: dict[str, object]) -> tuple[str, str | None, float]:
    aspect_ratio = float(features["aspect_ratio"])
    regularity = float(features["edge_regularity"])
    compactness = float(features["contour_compactness"])
    stippling_proxy = float(features["stippling_proxy"])
    edge_density = float(features["edge_density"])

    # These are deliberately conservative, low-confidence geometry cues.  They
    # are not medical or ballistic validation and do not identify a weapon.
    if aspect_ratio >= 3.0 and regularity >= 0.78 and edge_density >= 0.02:
        return "puncture/stab-pattern", "consistent with single-edge blade", 0.38
    if aspect_ratio >= 2.0 and regularity < 0.78 and edge_density >= 0.02:
        return "laceration", "consistent with edged-contact pattern", 0.32
    if aspect_ratio <= 1.35 and stippling_proxy >= 0.35 and edge_density >= 0.08:
        return "gunshot-pattern", "consistent with close-range gunshot", 0.28
    if aspect_ratio <= 1.8 and regularity < 0.65 and compactness < 0.58:
        return "blunt-trauma-pattern", "consistent with blunt-contact pattern", 0.25
    return "undetermined", None, 0.12


def _describe(features: dict[str, object], injury_type: str) -> str:
    size = features["size_pixels"]
    return (
        f"Selected region is {size['width']}×{size['height']} pixels in the "
        f"{features['relative_image_position']} of the source image, with aspect ratio "
        f"{features['aspect_ratio']}, edge regularity {features['edge_regularity']}, and "
        f"orientation {features['orientation_degrees']}°. Geometry cue category: {injury_type}. "
        "No physical scale, diagnosis, or event interpretation is inferred."
    )


def _undetermined_result(description: str) -> dict[str, object]:
    return {
        "injury_type": "undetermined",
        "weapon_class_hint": None,
        "confidence": 0.0,
        "measured_features": {"measurement_method": "rules-based contour geometry v1", "measurement_status": "unavailable"},
        "description": description,
    }


def _validate_result(result: dict[str, object]) -> None:
    if result["injury_type"] not in INJURY_TYPES:
        raise ValueError("Unsupported injury observation category")
    confidence = float(result["confidence"])
    if not 0.0 <= confidence <= 1.0:
        raise ValueError("Observation confidence must be within 0 and 1")
    generated_text = " ".join(str(result.get(field) or "") for field in ("weapon_class_hint", "description")).casefold()
    if any(term in generated_text for term in _PROHIBITED_CLAIM_TERMS):
        raise ValueError("Generated observation contains a prohibited conclusion")


def _serialize(analysis: InjuryAnalysis, detection: Detection, image: Image) -> dict[str, object]:
    try:
        features = json.loads(analysis.measured_features)
    except (TypeError, json.JSONDecodeError):
        features = {}
    return {
        "id": analysis.id,
        "detection_id": analysis.detection_id,
        "injury_type": analysis.injury_type,
        "weapon_class_hint": analysis.weapon_class_hint,
        "confidence": analysis.confidence,
        "measured_features": features,
        "description": analysis.description,
        "disclaimer": GEOMETRY_OBSERVATION_DISCLAIMER,
        "created_at": analysis.created_at,
        "updated_at": analysis.updated_at,
        "detection": {
            "id": detection.id,
            "case_id": detection.case_id,
            "object_name": detection.object_name,
            "source_class": detection.source_class,
            "confidence": detection.confidence,
            "bbox": detection.bbox,
            "low_confidence": detection.low_confidence,
        },
        "source_image": {
            "id": image.id,
            "file_name": image.file_name,
            "file_type": image.file_type,
            "file_size": image.file_size,
        },
    }


def _parse_bbox(value: str | None) -> tuple[float, float, float, float] | None:
    if not value:
        return None
    try:
        parsed = json.loads(value)
        if not isinstance(parsed, list) or len(parsed) != 4:
            return None
        left, top, right, bottom = (float(item) for item in parsed)
        return (left, top, right, bottom) if right > left and bottom > top else None
    except (TypeError, ValueError, json.JSONDecodeError):
        return None


def _clamp_bbox(bbox: tuple[float, float, float, float], width: int, height: int) -> tuple[int, int, int, int]:
    left, top, right, bottom = bbox
    return (
        max(0, min(int(math.floor(left)), width)),
        max(0, min(int(math.floor(top)), height)),
        max(0, min(int(math.ceil(right)), width)),
        max(0, min(int(math.ceil(bottom)), height)),
    )


def _orientation_degrees(contour) -> float:
    if contour is None or len(contour) < 5:
        return 0.0
    _, _, angle = cv2.fitEllipse(contour)
    return float(angle)


def _position_label(x: float, y: float) -> str:
    horizontal = "left" if x < 1 / 3 else "right" if x > 2 / 3 else "center"
    vertical = "upper" if y < 1 / 3 else "lower" if y > 2 / 3 else "middle"
    return f"{vertical}-{horizontal}"
