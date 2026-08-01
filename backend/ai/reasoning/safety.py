import re


UNSAFE_PATTERNS = (
    r"\bsuspect\b",
    r"\bidentify (?:the |a )?(?:person|individual|suspect)\b",
    r"\bguilt?\b",
    r"\bguilt determination\b",
    r"\blegal conclusion\b",
    r"\bconvict(?:ion)?\b",
    r"\bculpab(?:le|ility)\b",
)


def validate_instruction(instruction: str | None) -> None:
    if not instruction:
        return
    if any(re.search(pattern, instruction, flags=re.IGNORECASE) for pattern in UNSAFE_PATTERNS):
        raise ValueError("Investigator requests cannot identify people, determine guilt, or provide legal conclusions")


def validate_grounding(report: dict[str, object], graph: dict[str, object]) -> None:
    evidence_ids = {node["id"] for node in graph["nodes"]}
    relationship_ids = {relationship["id"] for relationship in graph["relationships"]}
    required_sections = ("scene_summary", "observations", "possible_sequence", "alternative_sequence", "evidence_gaps", "recommendations")
    if any(section not in report for section in required_sections):
        raise ValueError("Investigator output omitted a required grounded section")
    global_confidence = report.get("confidence")
    if not isinstance(global_confidence, (int, float)) or not 0 <= global_confidence <= 1:
        raise ValueError("Investigator output requires a bounded overall confidence score")
    supporting_evidence = report.get("supporting_evidence")
    if not isinstance(supporting_evidence, dict):
        raise ValueError("Investigator output requires supporting evidence")
    if not set(supporting_evidence.get("evidence_ids", [])) <= evidence_ids or not set(supporting_evidence.get("relationship_ids", [])) <= relationship_ids:
        raise ValueError("Investigator output referenced evidence that is not in the case graph")
    for section in required_sections:
        statements = report.get(section, [])
        if isinstance(statements, dict):
            statements = [statements]
        for statement in statements:
            if not isinstance(statement, dict):
                raise ValueError(f"Unsupported investigator statement in {section}")
            text = str(statement.get("text", ""))
            if not text or any(re.search(pattern, text, flags=re.IGNORECASE) for pattern in UNSAFE_PATTERNS):
                raise ValueError("Investigator output contains an unsupported or unsafe claim")
            cited_evidence = set(statement.get("evidence_ids", []))
            cited_relationships = set(statement.get("relationship_ids", []))
            if not cited_evidence and not cited_relationships:
                raise ValueError("Every investigator statement requires supporting evidence")
            if not cited_evidence <= evidence_ids or not cited_relationships <= relationship_ids:
                raise ValueError("Investigator output referenced evidence that is not in the case graph")
            confidence = statement.get("confidence")
            if not isinstance(confidence, (int, float)) or not 0 <= confidence <= 1:
                raise ValueError("Every investigator statement requires a bounded confidence score")
