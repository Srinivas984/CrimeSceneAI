import hashlib
import json
import logging
from urllib.parse import urlparse

import requests
from sqlmodel import Session

from backend.ai.narrative.prompt_builder import PROMPT_VERSION, build_evidence_narrative_prompt
from backend.ai.narrative.safety import NarrativeSafetyError, validate_narrative_output
from backend.ai.narrative.languages import DEFAULT_NARRATIVE_LANGUAGE, get_narrative_language, narrative_language_options
from backend.ai.reasoning.providers import ProviderError
from backend.config.settings import (
    EVIDENCE_NARRATIVE_OPENAI_BASE_URL,
    EVIDENCE_NARRATIVE_OPENAI_MODEL,
    EVIDENCE_NARRATIVE_PROVIDER,
    EVIDENCE_NARRATIVE_REASONING_EFFORT,
)
from backend.evidence.graph.service import EvidenceGraphService
from backend.models.evidence_narrative import EvidenceNarrative
from backend.repositories.evidence_narrative_repository import EvidenceNarrativeRepository
from backend.services.injury_analysis_service import InjuryAnalysisService


logger = logging.getLogger(__name__)


class EvidenceNarrativeService:
    @staticmethod
    def get_cached(session: Session, case_id: str, language_code: str = DEFAULT_NARRATIVE_LANGUAGE) -> dict[str, object] | None:
        language = get_narrative_language(language_code)
        narrative = EvidenceNarrativeRepository.get_for_case(session, case_id, language.code)
        return _serialize(narrative) if narrative else None

    @staticmethod
    def generate(
        session: Session,
        case_id: str,
        regenerate: bool = False,
        language_code: str = DEFAULT_NARRATIVE_LANGUAGE,
    ) -> dict[str, object] | None:
        language = get_narrative_language(language_code)
        graph = EvidenceGraphService.get_or_build(session, case_id)
        if graph is None:
            return None

        injury_results = InjuryAnalysisService.list_case_results(session, case_id)
        injury_findings = InjuryAnalysisService.build_briefing_findings(injury_results, graph)
        prompt = build_evidence_narrative_prompt(graph, injury_findings, language.code)
        input_hash = hashlib.sha256(json.dumps({"system": prompt["system"], "user": prompt["user"], "source_graph_hash": prompt["source_graph_hash"]}, sort_keys=True).encode("utf-8")).hexdigest()
        cached = EvidenceNarrativeRepository.get_for_case(session, case_id, language.code)
        if cached and not regenerate and cached.input_hash == input_hash:
            return _serialize(cached)

        provider, model, output = _generate_with_configured_provider(prompt)
        citation_labels = set(prompt["citation_map"])
        try:
            validated_output = validate_narrative_output(
                output,
                citation_labels,
                set(prompt["unlinked_repeated_classes"]),
                prompt["required_disclaimer"],
            )
        except NarrativeSafetyError as error:
            # Deliberately log, but never return or persist unsafe generated text.
            # %r retains the complete provider output, including whitespace, without
            # returning it through the API or storing it in the database.
            logger.warning(
                "Evidence narrative blocked by safety validation for case_id=%s reasons=%s raw_output=%r",
                case_id,
                list(error.reasons),
                output,
            )
            blocked = cached or EvidenceNarrative(case_id=case_id, language_code=language.code, input_hash=input_hash)
            blocked.status = "BLOCKED"
            blocked.provider = provider
            blocked.model = model
            blocked.prompt_version = PROMPT_VERSION
            blocked.input_hash = input_hash
            blocked.narrative = None
            blocked.citation_map_json = json.dumps(prompt["citation_map"], sort_keys=True)
            blocked.blocked_reason = str(error)
            return _serialize(EvidenceNarrativeRepository.save(session, blocked))

        completed = cached or EvidenceNarrative(case_id=case_id, language_code=language.code, input_hash=input_hash)
        completed.status = "COMPLETED"
        completed.provider = provider
        completed.model = model
        completed.prompt_version = PROMPT_VERSION
        completed.input_hash = input_hash
        completed.narrative = validated_output
        completed.citation_map_json = json.dumps(prompt["citation_map"], sort_keys=True)
        completed.blocked_reason = None
        return _serialize(EvidenceNarrativeRepository.save(session, completed))


def _generate_with_configured_provider(prompt: dict[str, str]) -> tuple[str, str, str]:
    if EVIDENCE_NARRATIVE_PROVIDER == "disabled":
        raise ProviderError("Evidence Narrative is disabled by EVIDENCE_NARRATIVE_PROVIDER")
    if EVIDENCE_NARRATIVE_PROVIDER != "openai":
        raise ProviderError("Evidence Narrative supports only the configured OpenAI provider")

    import os

    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key or not EVIDENCE_NARRATIVE_OPENAI_MODEL:
        raise ProviderError("OPENAI_API_KEY and EVIDENCE_NARRATIVE_OPENAI_MODEL are required for Evidence Narrative")
    request_payload = {
        "model": EVIDENCE_NARRATIVE_OPENAI_MODEL,
        "messages": [
            {"role": "system", "content": prompt["system"]},
            {"role": "user", "content": prompt["user"]},
        ],
        "temperature": 0,
        # A modest completion margin remains after GPT-OSS's low-effort reasoning
        # and the mandatory narrative disclaimer.
        "max_tokens": 1500,
    }
    if _uses_groq_chat_completions():
        request_payload["reasoning_effort"] = EVIDENCE_NARRATIVE_REASONING_EFFORT
    try:
        response = requests.post(
            f"{EVIDENCE_NARRATIVE_OPENAI_BASE_URL}/chat/completions",
            headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
            json=request_payload,
            timeout=60,
        )
        response.raise_for_status()
        response_payload = response.json()
        choices = response_payload.get("choices", [])
        first_choice = choices[0] if choices else {}
        message = first_choice.get("message", {}) if isinstance(first_choice, dict) else {}
        output = message.get("content") if isinstance(message, dict) else None
        usage = response_payload.get("usage") if isinstance(response_payload, dict) else {}
        usage = usage if isinstance(usage, dict) else {}
        completion_details = usage.get("completion_tokens_details")
        completion_details = completion_details if isinstance(completion_details, dict) else {}
        logger.info(
            "Evidence narrative provider completion finish_reason=%r completion_tokens=%r reasoning_tokens=%r prompt_tokens=%r",
            first_choice.get("finish_reason") if isinstance(first_choice, dict) else None,
            usage.get("completion_tokens"),
            completion_details.get("reasoning_tokens"),
            usage.get("prompt_tokens"),
        )
    except requests.RequestException as error:
        status = getattr(getattr(error, 'response', None), 'status_code', None)
        messages = {
            401: 'Evidence Narrative provider rejected the API credentials. Check the configured provider key.',
            403: 'Evidence Narrative provider denied access to the configured model.',
            413: 'Evidence Narrative request exceeds the provider input limit.',
            429: 'Evidence Narrative provider rate or quota limit reached. Wait briefly and retry.',
        }
        raise ProviderError(messages.get(status, "The configured Evidence Narrative provider could not be reached or rejected the request")) from error
    if not isinstance(output, str):
        raise ProviderError("The configured Evidence Narrative provider returned no text output")
    if not output.strip():
        logger.warning(
            "Evidence narrative provider returned empty completion finish_reason=%r reasoning=%r reasoning_content=%r "
            "request_payload=%s response_payload=%s",
            first_choice.get("finish_reason") if isinstance(first_choice, dict) else None,
            message.get("reasoning") if isinstance(message, dict) else None,
            message.get("reasoning_content") if isinstance(message, dict) else None,
            json.dumps(request_payload, ensure_ascii=False, sort_keys=True),
            json.dumps(response_payload, ensure_ascii=False, sort_keys=True),
        )
    return "openai-compatible-chat-grounded", EVIDENCE_NARRATIVE_OPENAI_MODEL, output


def _uses_groq_chat_completions() -> bool:
    """Avoid sending Groq-specific fields to another OpenAI-compatible endpoint."""

    return urlparse(EVIDENCE_NARRATIVE_OPENAI_BASE_URL).hostname == "api.groq.com"


def _serialize(narrative: EvidenceNarrative) -> dict[str, object]:
    language = get_narrative_language(narrative.language_code)
    return {
        "id": narrative.id,
        "case_id": narrative.case_id,
        "status": narrative.status,
        "provider": narrative.provider,
        "model": narrative.model,
        "prompt_version": narrative.prompt_version,
        "language_code": language.code,
        "language_name": language.name,
        "language_display_name": language.display_name,
        "supported_languages": narrative_language_options(),
        "narrative": narrative.narrative,
        "citation_map": json.loads(narrative.citation_map_json or "{}"),
        "blocked_reason": narrative.blocked_reason,
        "created_at": narrative.created_at,
        "updated_at": narrative.updated_at,
    }
