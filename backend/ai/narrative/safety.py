import re

from backend.models.evidence_narrative import NARRATIVE_DISCLAIMER


# This deliberately contains the geometry-observation blocklist plus explicit
# narrative-only phrasing that could imply a role, causation, or manner of death.
PROHIBITED_NARRATIVE_PATTERNS = (
    r"\bhomicide\b",
    r"\bsuicide\b",
    r"\baccident\b",
    r"\bnatural death\b",
    r"\bmurder\b",
    r"\bkiller\b",
    r"\battacker\b",
    r"\bperpetrator\b",
    r"\bcause of death\b",
    r"\bvictim\b",
    r"\bkilled by\b",
    r"\bcommitted (?:a |the )?crime\b",
    r"\bguilt(?:y)?\b",
)


class NarrativeSafetyError(ValueError):
    """Safety rejection with machine-readable, non-sensitive diagnostic reasons."""

    def __init__(self, reasons: list[str]):
        self.reasons = tuple(reasons)
        super().__init__("; ".join(self.reasons))


def validate_narrative_output(
    text: str,
    allowed_citation_labels: set[str],
    unlinked_repeated_classes: set[str] | None = None,
    required_disclaimer: str = NARRATIVE_DISCLAIMER,
) -> str:
    """Reject unsafe or malformed LLM output before persistence or display."""

    normalized = " ".join(str(text or "").split())
    if not normalized:
        raise NarrativeSafetyError(["empty_output"])

    reasons: list[str] = []
    if not normalized.endswith(required_disclaimer):
        reasons.append("missing_required_evidence_only_disclaimer")

    matched_patterns = [
        pattern for pattern in PROHIBITED_NARRATIVE_PATTERNS
        if re.search(pattern, normalized, flags=re.IGNORECASE)
    ]
    if matched_patterns:
        reasons.append(f"prohibited_claim_patterns={','.join(matched_patterns)}")

    if allowed_citation_labels and not any(re.search(rf"\b{re.escape(label)}\b", normalized) for label in allowed_citation_labels):
        reasons.append("missing_evidence_or_relationship_reference_label")
    # Providers may emit a regular, non-breaking, or narrow non-breaking space
    # before "%". Treat those typography-only variants as the same percentage.
    if not re.search(r"\b\d+(?:\.\d+)?[ \u00a0\u202f]?%", normalized):
        reasons.append("missing_confidence_percentage")

    for evidence_class in sorted(unlinked_repeated_classes or set(), key=str.casefold):
        if _claims_unlinked_object_count(normalized, evidence_class):
            reasons.append(f"unlinked_observation_count_claim={evidence_class.casefold()}")

    if reasons:
        raise NarrativeSafetyError(reasons)
    return normalized


def _claims_unlinked_object_count(text: str, evidence_class: str) -> bool:
    """Reject a physical-object count when repeated observations remain unlinked."""

    forms = _class_forms(evidence_class)
    class_pattern = "(?:" + "|".join(re.escape(value) for value in forms) + ")"
    count_pattern = r"(?:two|three|four|five|six|seven|eight|nine|ten|\d+|multiple|several|a\s+pair\s+of)"
    return bool(
        re.search(rf"\b{count_pattern}\s+(?:distinct\s+|physical\s+)?{class_pattern}\b", text, flags=re.IGNORECASE)
        or re.search(rf"\b(?:a|the)\s+(?:second|another)\s+{class_pattern}\b", text, flags=re.IGNORECASE)
    )


def _class_forms(evidence_class: str) -> tuple[str, ...]:
    singular = str(evidence_class).strip().casefold()
    if singular.endswith("fe"):
        plural = singular[:-2] + "ves"
    elif singular.endswith("y") and len(singular) > 1 and singular[-2] not in "aeiou":
        plural = singular[:-1] + "ies"
    elif singular.endswith(("s", "x", "z", "ch", "sh")):
        plural = singular + "es"
    else:
        plural = singular + "s"
    return tuple(sorted({singular, plural}, key=len, reverse=True))
