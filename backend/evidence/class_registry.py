import json
import re
from functools import lru_cache

from backend.config.settings import EVIDENCE_CLASSES_FILE


@lru_cache(maxsize=1)
def get_evidence_classes() -> tuple[dict[str, object], ...]:
    with EVIDENCE_CLASSES_FILE.open(encoding="utf-8") as source:
        payload = json.load(source)

    classes = payload.get("classes", [])
    if not isinstance(classes, list) or not classes:
        raise ValueError("Evidence class configuration must define at least one class")

    return tuple(classes)


def map_evidence_label(source_label: str) -> str:
    match = resolve_evidence_label(source_label)
    return match["evidence_class"] if match else "Unknown"


def resolve_evidence_label(source_label: str) -> dict[str, str] | None:
    """Return the configured evidence-class match without changing unknown labels."""
    normalized_label = _normalize_label(source_label)

    for evidence_class in get_evidence_classes():
        evidence_name = str(evidence_class["name"])
        if normalized_label == _normalize_label(evidence_name):
            return {"evidence_class": evidence_name, "match": "exact"}
        aliases = [_normalize_label(str(alias)) for alias in evidence_class.get("aliases", [])]
        if normalized_label in aliases:
            return {"evidence_class": evidence_name, "match": "alias"}

    return None


def _normalize_label(value: str) -> str:
    """Accept COCO, Roboflow, and human-entered label separators consistently."""
    return re.sub(r"[\s_-]+", " ", value.strip().casefold())


def evidence_classes_payload() -> list[dict[str, object]]:
    return [dict(evidence_class) for evidence_class in get_evidence_classes()]
