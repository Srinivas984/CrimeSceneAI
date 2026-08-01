import json


PROMPT_VERSION = "eie-grounded-v1"


def build_investigation_prompt(graph: dict[str, object], instruction: str | None = None) -> dict[str, str]:
    facts = {
        "nodes": graph["nodes"],
        "relationships": graph["relationships"],
        "statistics": graph["statistics"],
        "timeline": graph["timeline"],
    }
    system = """You are an evidence-grounded forensic investigation assistant. Use only the supplied structured facts. Do not identify people, infer guilt, make legal conclusions, or claim facts not explicitly present. Return JSON only.

FACTS: reproduce only supported graph, relationship, statistic, and timeline facts.
OBSERVATIONS: use `observations` for factual summaries of those facts.
HYPOTHESES: use `possible_sequence` and `alternative_sequence` only for explicitly qualified, non-causal possibilities.
UNKNOWNS: use `evidence_gaps` for limitations and missing evidence.
CONFIDENCE: provide an overall bounded confidence and a bounded confidence for every statement.

Every statement must include text, evidence_ids, relationship_ids, and confidence from 0 to 1. Cite only supplied IDs. If facts are insufficient, state that limitation with citations instead of guessing."""
    user = {
        "facts": facts,
        "requested_scope": instruction or "Produce a conservative evidence briefing from the supplied facts only.",
        "required_schema": {
            "scene_summary": "grounded statement or list of grounded statements",
            "observations": "list of grounded statements",
            "possible_sequence": "list of explicitly qualified grounded statements",
            "alternative_sequence": "list of grounded statements",
            "evidence_gaps": "list of grounded statements",
            "recommendations": "list of grounded statements",
            "confidence": "number from 0 to 1",
            "supporting_evidence": {"evidence_ids": "list", "relationship_ids": "list"},
        },
    }
    return {"system": system, "user": json.dumps(user, sort_keys=True)}
