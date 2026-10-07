"""Class-aware same-image detection deduplication for evidence observations."""

import json
from collections.abc import Mapping
from typing import Any


def deduplicate_same_image_detections(items: list[Any], iou_threshold: float) -> list[Any]:
    """Keep the highest-confidence overlapping observation per image and class.

    This intentionally never merges same-class observations from different source
    images: without reliable multi-view geometry, they may be distinct objects.
    """

    grouped: dict[tuple[str | None, str], list[tuple[int, Any]]] = {}
    for index, item in enumerate(items):
        key = (_value(item, "image_id"), _class_name(item).casefold())
        grouped.setdefault(key, []).append((index, item))

    suppressed_indexes: set[int] = set()
    for group in grouped.values():
        kept: list[Any] = []
        for index, item in sorted(group, key=lambda entry: (-_confidence(entry[1]), str(_value(entry[1], "id") or entry[0]))):
            box = _parse_box(_value(item, "bbox"))
            if box is not None and any(_intersection_over_union(box, kept_box) >= iou_threshold for kept_box in (_parse_box(_value(candidate, "bbox")) for candidate in kept) if kept_box is not None):
                suppressed_indexes.add(index)
                continue
            kept.append(item)

    return [item for index, item in enumerate(items) if index not in suppressed_indexes]


def _value(item: Any, name: str) -> Any:
    return item.get(name) if isinstance(item, Mapping) else getattr(item, name, None)


def _class_name(item: Any) -> str:
    return str(_value(item, "source_class") or _value(item, "class") or _value(item, "object_name") or "Unknown")


def _confidence(item: Any) -> float:
    try:
        return float(_value(item, "confidence") or 0)
    except (TypeError, ValueError):
        return 0.0


def _parse_box(value: Any) -> tuple[float, float, float, float] | None:
    try:
        parsed = json.loads(value) if isinstance(value, str) else value
        if not isinstance(parsed, (list, tuple)) or len(parsed) != 4:
            return None
        left, top, right, bottom = (float(component) for component in parsed)
        return (left, top, right, bottom) if right >= left and bottom >= top else None
    except (TypeError, ValueError, json.JSONDecodeError):
        return None


def _intersection_over_union(first: tuple[float, float, float, float], second: tuple[float, float, float, float]) -> float:
    left, top = max(first[0], second[0]), max(first[1], second[1])
    right, bottom = min(first[2], second[2]), min(first[3], second[3])
    intersection = max(0.0, right - left) * max(0.0, bottom - top)
    union = (first[2] - first[0]) * (first[3] - first[1]) + (second[2] - second[0]) * (second[3] - second[1]) - intersection
    return intersection / union if union > 0 else 0.0
