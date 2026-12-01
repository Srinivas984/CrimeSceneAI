import json
import hashlib
from collections import defaultdict

from backend.ai.narrative.languages import DEFAULT_NARRATIVE_LANGUAGE, get_narrative_language


PROMPT_VERSION = "evidence-narrative-v7"

LOCKED_SYSTEM_PROMPT = f"""You write a single evidence narrative for a forensic review interface.
Use only the structured JSON supplied by the user. Never request or infer from raw images.

Write exactly one descriptive paragraph of 80 to 140 words about what the recorded evidence shows. Cite two to four
relevant short references inline using the exact form [E1] or [R1]. Never render a raw UUID in the paragraph.
Express every confidence as a percentage, for
example "89.9% confidence"; never use a decimal confidence such as "0.899". You may describe only explicit
relationship records; do not infer chronology, causality, crime type, manner of death, identity, attacker/victim
roles, or how an event occurred. Do not state or imply homicide, suicide, accident, murder, guilt, a killer,
an attacker, a perpetrator, or a cause of death. Do not make definitive weapon identification claims.

Each E reference represents an image-specific detector observation, not proof of a distinct physical object. Use
the supplied observation_phrasing for unlinked records (translate its prose only when a non-English language is
requested). Discuss repeated classes in separate sentences, each starting with its citation label, never with a
quantity. Do not summarize even their observation counts as "two knife observations" or "multiple guns".
GOOD: "[E3] records a knife observation at 68% confidence." GOOD: "[E5] records a knife observation at 72% confidence."
Those percentages are examples only: use the confidence_percent supplied for each actual record.
Follow the entity_linking section exactly. For repeated observations of the same class that are unlinked, refer to each
record only as a separate labeled observation using this required pattern: "a hammer [E1]" and "a hammer [E3]".
When a relationship refers to one, say "the Hammer observation [E3]", never an ordinal description. Do not use
ordinal or collective-count language for unlinked observations: first, second, another, two, both, or additional.
BAD: "a second hammer was also detected." BAD: "both hammers were observed." GOOD: "a hammer [E3] was separately observed."
GOOD: "a hammer [E1] and a hammer [E3] are separate unlinked observations." They may be
possibly distinct objects, but their count is not confirmed. For a linked evidence entity, refer to it as one
evidence entity with its stated number of supporting image observations, for example "Hammer [E1] (observed in 2
images)". For image-plane fallback relationships, state only their visual relation in the named source image; do
not claim real-world physical placement.

Return plain text only."""


def build_evidence_narrative_prompt(
    graph: dict[str, object],
    injury_findings: list[dict[str, object]],
    language_code: str = DEFAULT_NARRATIVE_LANGUAGE,
) -> dict[str, object]:
    """Keep the model input limited to persisted structured evidence, never source imagery."""

    language = get_narrative_language(language_code)
    citation_map, evidence_references, relationship_references, entity_linking = _build_citation_references(graph)
    reference_by_detection_id = {
        str(item["detection_id"]): reference
        for reference, item in citation_map.items()
        if item["type"] == "evidence" and item.get("detection_id")
    }
    facts = {
        "evidence_observations": evidence_references,
        "relationships": relationship_references,
        "injury_findings": _serialize_injury_findings(injury_findings, reference_by_detection_id),
        "entity_linking": entity_linking,
    }
    # A short narrative needs representative observations, not the quadratic
    # all-pairs graph. Keep distinct classes and injury citations traceable.
    if len(evidence_references) > 12 or len(relationship_references) > 12:
        selected = []
        per_class = defaultdict(int)
        required = {ref for finding in facts['injury_findings'] for ref in finding['evidence_references']}
        for observation in evidence_references:
            if observation['reference'] in required or per_class[observation['evidence_class']] < 2:
                if len(selected) < 12:
                    selected.append(observation)
                    per_class[observation['evidence_class']] += 1
        selected_refs = {item['reference'] for item in selected}
        relations = [item for item in relationship_references
            if item['source_evidence'] in selected_refs and item['target_evidence'] in selected_refs][:12]
        facts['evidence_observations'] = selected
        facts['relationships'] = relations
        facts['injury_findings'] = [dict(item, evidence_references=[ref for ref in item['evidence_references'] if ref in selected_refs])
            for item in facts['injury_findings'] if any(ref in selected_refs for ref in item['evidence_references'])][:12]
        facts['entity_linking'] = {
            'unlinked_repeated_classes': entity_linking['unlinked_repeated_classes'],
            'linked_entities': [item for item in entity_linking['linked_entities']
                if set(item['supporting_observation_references']).issubset(selected_refs)],
            'unlinked_repeated_observations': [dict(item, observation_references=[ref for ref in item['observation_references'] if ref in selected_refs])
                for item in entity_linking['unlinked_repeated_observations']
                if any(ref in selected_refs for ref in item['observation_references'])],
        }
        # Partial linked entities must not be silently reinterpreted as objects.
        complete_linked_refs = {ref for item in facts['entity_linking']['linked_entities'] for ref in item['supporting_observation_references']}
        for observation in selected:
            if observation['entity_state'] == 'linked' and observation['reference'] not in complete_linked_refs:
                observation['entity_state'] = 'linked_support_omitted'
        facts['summary_scope'] = 'Representative recorded observations only; omitted records remain in the case. Do not claim exhaustive findings or object counts.'
        allowed = selected_refs | {item['reference'] for item in relations}
        citation_map = {ref: item for ref, item in citation_map.items() if ref in allowed}
    return {
        "system": _build_system_prompt(language.name, language.disclaimer),
        "user": json.dumps(facts, sort_keys=True),
        "citation_map": citation_map,
        "unlinked_repeated_classes": entity_linking["unlinked_repeated_classes"],
        "language_code": language.code,
        "language_name": language.name,
        "required_disclaimer": language.disclaimer,
        "source_graph_hash": hashlib.sha256(json.dumps(graph, sort_keys=True, default=str).encode()).hexdigest(),
    }


def _build_system_prompt(language_name: str, disclaimer: str) -> str:
    return f"""{LOCKED_SYSTEM_PROMPT}

Generate the evidence narrative in {language_name}. The structured evidence JSON is identical for every output
language: do not translate, modify, reinterpret, add, or remove evidence facts. Preserve every citation label
exactly as supplied, including [E1], [E2], [R1], and [R2]; never translate, rename, omit, or create citation
labels. Preserve all confidence values, uncertainty, observation-versus-entity distinctions, and explicit spatial
relationships. Do not introduce forensic conclusions that are not present in the evidence graph.

Copy and append this exact final sentence as the final sentence, without shortening or paraphrasing it:
{disclaimer}"""


def _build_citation_references(graph: dict[str, object]) -> tuple[dict[str, dict[str, object]], list[dict[str, object]], list[dict[str, object]], dict[str, object]]:
    citation_map: dict[str, dict[str, object]] = {}
    evidence_reference_by_id: dict[str, str] = {}
    evidence_references: list[dict[str, object]] = []
    linked_observations: dict[str, list[dict[str, object]]] = defaultdict(list)
    unlinked_observations: dict[str, list[dict[str, object]]] = defaultdict(list)

    ordered_nodes = sorted(graph["nodes"], key=lambda node: (str(node.get("source_image") or ""), str(node["evidence_class"]), str(node["id"])))
    for index, node in enumerate(ordered_nodes, start=1):
        reference = f"E{index}"
        evidence_reference_by_id[str(node["id"])] = reference
        display_label = f"Evidence #{index} ({node['evidence_class']})"
        detection_id = str((node.get("metadata") or {}).get("detection_id") or "")
        entity_id = (node.get("metadata") or {}).get("entity_id")
        citation_map[reference] = {
            "type": "evidence",
            "id": str(node["id"]),
            "detection_id": detection_id,
            "display_label": display_label,
        }
        if entity_id:
            # Retained only as traceability metadata; it is never included in the
            # structured text supplied to the language model.
            citation_map[reference]["entity_id"] = str(entity_id)
        observation = {
            "reference": reference,
            "display_label": display_label,
            "evidence_class": node["evidence_class"],
            "confidence_percent": round(float(node["confidence"]) * 100, 1),
            "source_image": node.get("source_image"),
            "coordinate_source": node.get("coordinate_source"),
            "entity_state": "linked" if entity_id else "unlinked",
        }
        if not entity_id:
            observation["observation_phrasing"] = (
                f"[{reference}] records a {node['evidence_class']} observation at "
                f"{observation['confidence_percent']}% confidence."
            )
        evidence_references.append(observation)
        if entity_id:
            linked_observations[str(entity_id)].append(observation)
        else:
            unlinked_observations[str(node["evidence_class"])].append(observation)

    relationship_references: list[dict[str, object]] = []
    ordered_relationships = sorted(graph["relationships"], key=lambda relationship: (str(relationship["relationship"]), str(relationship["source_node_id"]), str(relationship["target_node_id"]), str(relationship["id"])))
    for index, relationship in enumerate(ordered_relationships, start=1):
        reference = f"R{index}"
        source_reference = evidence_reference_by_id.get(str(relationship["source_node_id"]), "Unknown")
        target_reference = evidence_reference_by_id.get(str(relationship["target_node_id"]), "Unknown")
        citation_map[reference] = {
            "type": "relationship",
            "id": str(relationship["id"]),
            "display_label": f"Relationship #{index} ({relationship['relationship'].replace('_', ' ').title()})",
        }
        relationship_references.append({
            "reference": reference,
            "relationship": relationship["relationship"],
            "source_evidence": source_reference,
            "target_evidence": target_reference,
            "confidence_percent": round(float(relationship["confidence"]) * 100, 1),
            "same_image": relationship["same_image"],
        })
    linked_entities = []
    for observations in linked_observations.values():
        if len(observations) < 2:
            continue
        linked_entities.append({
            "evidence_class": observations[0]["evidence_class"],
            "supporting_observation_references": [item["reference"] for item in observations],
            "observed_in_image_count": len({item.get("source_image") for item in observations if item.get("source_image")}),
            "instruction": "One linked evidence entity supported by multiple observations; do not count it as multiple physical objects.",
        })

    unlinked_repeated = [
        {
            "evidence_class": evidence_class,
            "observation_references": [item["reference"] for item in observations],
            "instruction": "Separate unlinked observations of possibly distinct physical objects; do not state a confirmed object count.",
        }
        for evidence_class, observations in sorted(unlinked_observations.items())
        if len(observations) >= 2
    ]
    entity_linking = {
        "linked_entities": linked_entities,
        "unlinked_repeated_observations": unlinked_repeated,
        "unlinked_repeated_classes": [item["evidence_class"] for item in unlinked_repeated],
    }
    return citation_map, evidence_references, relationship_references, entity_linking


def _serialize_injury_findings(findings: list[dict[str, object]], reference_by_detection_id: dict[str, str]) -> list[dict[str, object]]:
    return [{
        "evidence_references": [reference_by_detection_id[str(detection_id)] for detection_id in finding.get("evidence_ids", []) if str(detection_id) in reference_by_detection_id]
        or ([reference_by_detection_id[str(finding["detection_id"])] ] if str(finding.get("detection_id")) in reference_by_detection_id else []),
        "injury_type": finding.get("injury_type"),
        "weapon_class_hint": finding.get("weapon_class_hint"),
        "confidence_percent": round(float(finding.get("confidence") or 0) * 100, 1),
        "description": finding.get("description"),
    } for finding in findings]
