from statistics import mean

from backend.ai.reasoning.prompt_builder import PROMPT_VERSION, build_investigation_prompt
from backend.ai.reasoning.providers import ProviderError, generate_with_provider
from backend.ai.reasoning.safety import validate_grounding


class ReasoningEngine:
    @staticmethod
    def investigate(graph: dict[str, object], instruction: str | None = None) -> tuple[dict[str, object], str, str | None]:
        prompt = build_investigation_prompt(graph, instruction)
        try:
            report, provider, model = generate_with_provider(prompt)
        except ProviderError as error:
            if str(error) != "No external LLM provider is configured":
                raise
            report, provider, model = _deterministic_report(graph), "deterministic-grounded", None
        validate_grounding(report, graph)
        report["prompt_version"] = PROMPT_VERSION
        return report, provider, model


def _statement(text, evidence_ids, relationship_ids=(), confidence=0.0):
    return {"text": text, "evidence_ids": list(evidence_ids), "relationship_ids": list(relationship_ids), "confidence": round(float(confidence), 4)}


def _deterministic_report(graph: dict[str, object]) -> dict[str, object]:
    nodes = graph["nodes"]
    relationships = graph["relationships"]
    statistics = graph["statistics"]
    node_ids = [node["id"] for node in nodes]
    relationship_ids = [relationship["id"] for relationship in relationships]
    confidence = mean([node["confidence"] for node in nodes]) if nodes else 0.0
    clusters = statistics.get("cluster_summary", [])
    summary = _statement(f"The structured evidence graph contains {len(nodes)} evidence item(s), {len(relationships)} spatial relationship(s), and {len(clusters)} cluster(s).", node_ids, relationship_ids, confidence)
    observations = []
    for evidence_class, count in statistics.get("top_evidence_classes", {}).items():
        matching = [node for node in nodes if node["evidence_class"] == evidence_class]
        observations.append(_statement(f"{count} recorded evidence item(s) are classified as {evidence_class}.", [node["id"] for node in matching], confidence=mean([node["confidence"] for node in matching])))
    for relationship in relationships:
        source = next(node for node in nodes if node["id"] == relationship["source_node_id"])
        target = next(node for node in nodes if node["id"] == relationship["target_node_id"])
        relation = relationship["relationship"].replace("_", " ").lower()
        observations.append(_statement(f"{source['evidence_class']} is recorded as {relation} {target['evidence_class']} in the structured spatial analysis.", [source["id"], target["id"]], [relationship["id"]], relationship["confidence"]))
    gaps = [_statement("No per-item 3D coordinates are stored for the current evidence graph; spatial distances use image geometry where available.", node_ids, relationship_ids, confidence)] if nodes and all((node.get("coordinates") or {}).get("z") is None for node in nodes) else []
    possible_sequence = [_statement("The factual timeline records upload, detection, reconstruction, and graph-analysis completion; it does not establish the sequence of any real-world event.", node_ids, relationship_ids, confidence)]
    alternative = [_statement("An alternative interpretation is that the recorded spatial links describe only image-plane placement, not physical contact or causation.", node_ids, relationship_ids, confidence)]
    recommendations = [_statement("Review cited source images and their bounding boxes before drawing investigative conclusions from the spatial analysis.", node_ids, relationship_ids, confidence)]
    return {"scene_summary": summary, "observations": observations, "possible_sequence": possible_sequence, "alternative_sequence": alternative, "evidence_gaps": gaps, "recommendations": recommendations, "confidence": round(confidence, 4), "supporting_evidence": {"evidence_ids": node_ids, "relationship_ids": relationship_ids}}
