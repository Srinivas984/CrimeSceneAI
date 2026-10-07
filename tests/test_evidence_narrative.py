from pathlib import Path

import pytest
from sqlmodel import Session

from backend.models.evidence_narrative import NARRATIVE_DISCLAIMER
from backend.models.injury_analysis import GEOMETRY_OBSERVATION_DISCLAIMER, InjuryAnalysis


def _seed_completed_case_with_injury(create_case, tmp_path):
    from backend.database.engine import engine
    from backend.models.detection import Detection
    from backend.models.image import Image

    case = create_case(status="COMPLETED", image_count=1)
    source = Path(tmp_path) / "scene.png"
    source.write_bytes(b"not-used-by-this-test")
    with Session(engine) as session:
        image = Image(case_id=case.id, file_name="scene.png", file_path=str(source), file_type="image/png", file_size=32)
        session.add(image)
        session.flush()
        knife = Detection(case_id=case.id, image_id=image.id, object_name="Knife", source_class="knife", confidence=0.84, bbox="[10, 10, 80, 30]")
        hammer = Detection(case_id=case.id, image_id=image.id, object_name="Hammer", source_class="hammer", confidence=0.80, bbox="[100, 10, 160, 60]")
        session.add(knife)
        session.add(hammer)
        session.flush()
        session.add(InjuryAnalysis(
            detection_id=knife.id,
            injury_type="puncture/stab-pattern",
            weapon_class_hint="consistent with single-edge blade",
            confidence=0.58,
            measured_features="{}",
            description="Selected region has an elongated measured contour.",
            disclaimer=GEOMETRY_OBSERVATION_DISCLAIMER,
        ))
        session.commit()
        return case.id, knife.id


def test_briefing_adds_opt_in_injury_findings_without_changing_statement_generation(client, create_case, monkeypatch, tmp_path):
    monkeypatch.setenv("AI_PROVIDER", "rules")
    case_id, detection_id = _seed_completed_case_with_injury(create_case, tmp_path)

    response = client.post(f"/api/cases/{case_id}/investigate")

    assert response.status_code == 201
    report = response.json()
    assert report["provider"] == "deterministic-grounded"
    assert report["injury_findings"] == [{
        "id": report["injury_findings"][0]["id"],
        "detection_id": detection_id,
        "evidence_ids": report["injury_findings"][0]["evidence_ids"],
        "relationship_ids": report["injury_findings"][0]["relationship_ids"],
        "injury_type": "puncture/stab-pattern",
        "weapon_class_hint": "consistent with single-edge blade",
        "confidence": 0.58,
        "description": "Selected region has an elongated measured contour.",
        "disclaimer": GEOMETRY_OBSERVATION_DISCLAIMER,
    }]
    assert all("injury" not in statement["text"].lower() for statement in report["observations"])


def test_evidence_narrative_uses_structured_prompt_and_caches_validated_output(client, create_case, monkeypatch, tmp_path):
    from backend.ai.narrative import service as narrative_service

    case_id, detection_id = _seed_completed_case_with_injury(create_case, tmp_path)
    captured = {"calls": 0, "payload": None}

    class Response:
        def raise_for_status(self):
            return None

        def json(self):
            return {"choices": [{"message": {"content": f"Evidence #1 (Knife) [E1] has a geometry-only puncture/stab-pattern finding (58% confidence) alongside 84% detector confidence. {NARRATIVE_DISCLAIMER}"}}]}

    def fake_post(url, headers, json, timeout):
        captured["calls"] += 1
        captured["payload"] = json
        assert url == "https://api.groq.com/openai/v1/chat/completions"
        return Response()

    monkeypatch.setattr(narrative_service, "EVIDENCE_NARRATIVE_PROVIDER", "openai")
    monkeypatch.setattr(narrative_service, "EVIDENCE_NARRATIVE_OPENAI_MODEL", "test-model")
    monkeypatch.setattr(narrative_service, "EVIDENCE_NARRATIVE_OPENAI_BASE_URL", "https://api.groq.com/openai/v1")
    monkeypatch.setattr(narrative_service, "EVIDENCE_NARRATIVE_REASONING_EFFORT", "low")
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    monkeypatch.setattr(narrative_service.requests, "post", fake_post)

    first = client.post(f"/api/cases/{case_id}/evidence-narrative")
    second = client.post(f"/api/cases/{case_id}/evidence-narrative")

    assert first.status_code == 200
    assert first.json()["status"] == "COMPLETED"
    assert first.json()["narrative"].endswith(NARRATIVE_DISCLAIMER)
    assert second.status_code == 200
    assert captured["calls"] == 1
    assert captured["payload"]["model"] == "test-model"
    assert captured["payload"]["temperature"] == 0
    assert captured["payload"]["max_tokens"] == 1500
    assert captured["payload"]["reasoning_effort"] == "low"
    prompt = captured["payload"]["messages"][1]["content"]
    assert "evidence_observations" in prompt
    assert "E1" in prompt
    assert detection_id not in prompt
    assert "raw image" not in prompt
    assert detection_id in {item.get("detection_id") for item in first.json()["citation_map"].values()}


def test_evidence_narrative_prompt_requires_percent_confidence_and_exact_disclaimer():
    from backend.ai.narrative.prompt_builder import LOCKED_SYSTEM_PROMPT, build_evidence_narrative_prompt

    assert "80 to 140 words" in LOCKED_SYSTEM_PROMPT
    assert '"89.9% confidence"' in LOCKED_SYSTEM_PROMPT
    assert '"0.899"' in LOCKED_SYSTEM_PROMPT
    assert 'required pattern: "a hammer [E1]" and "a hammer [E3]"' in LOCKED_SYSTEM_PROMPT
    assert 'BAD: "a second hammer was also detected."' in LOCKED_SYSTEM_PROMPT
    assert 'GOOD: "a hammer [E3] was separately observed."' in LOCKED_SYSTEM_PROMPT
    prompt = build_evidence_narrative_prompt({"nodes": [], "relationships": []}, [], "en")
    assert "Copy and append this exact final sentence" in prompt["system"]
    assert NARRATIVE_DISCLAIMER in prompt["system"]


@pytest.mark.parametrize("language_code", ["en", "hi", "kn"])
def test_evidence_narrative_accepts_each_supported_language(client, create_case, monkeypatch, tmp_path, language_code):
    from backend.ai.narrative import service as narrative_service
    from backend.ai.narrative.languages import get_narrative_language

    case_id, _ = _seed_completed_case_with_injury(create_case, tmp_path)
    expected_language = get_narrative_language(language_code)
    captured_system_prompts = []

    class Response:
        def raise_for_status(self):
            return None

        def json(self):
            return {"choices": [{"message": {"content": f"Evidence [E1] is recorded at 84% confidence. {expected_language.disclaimer}"}}]}

    def fake_post(_url, headers, json, timeout):
        captured_system_prompts.append(json["messages"][0]["content"])
        return Response()

    monkeypatch.setattr(narrative_service, "EVIDENCE_NARRATIVE_PROVIDER", "openai")
    monkeypatch.setattr(narrative_service, "EVIDENCE_NARRATIVE_OPENAI_MODEL", "test-model")
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    monkeypatch.setattr(narrative_service.requests, "post", fake_post)

    response = client.post(f"/api/cases/{case_id}/evidence-narrative", json={"language": language_code})

    assert response.status_code == 200
    assert response.json()["status"] == "COMPLETED"
    assert response.json()["language_code"] == language_code
    assert response.json()["language_name"] == expected_language.name
    assert f"Generate the evidence narrative in {expected_language.name}." in captured_system_prompts[0]
    assert "never translate, rename, omit, or create citation" in captured_system_prompts[0]


def test_evidence_narrative_rejects_unsupported_language(client, create_case):
    case = create_case(status="COMPLETED")

    response = client.post(f"/api/cases/{case.id}/evidence-narrative", json={"language": "fr"})

    assert response.status_code == 422
    assert "Unsupported narrative language" in str(response.json()["detail"])


def test_language_prompts_keep_structured_evidence_identical_and_preserve_citation_labels():
    from backend.ai.narrative.prompt_builder import build_evidence_narrative_prompt

    graph = {
        "nodes": [{"id": "node-1", "evidence_class": "Knife", "confidence": 0.84, "source_image": "scene.jpg", "coordinate_source": "image_plane_fallback", "metadata": {"detection_id": "det-1", "entity_id": None}}],
        "relationships": [],
    }
    english = build_evidence_narrative_prompt(graph, [], "en")
    hindi = build_evidence_narrative_prompt(graph, [], "hi")
    kannada = build_evidence_narrative_prompt(graph, [], "kn")

    assert english["user"] == hindi["user"] == kannada["user"]
    assert english["citation_map"] == hindi["citation_map"] == kannada["citation_map"]
    assert "Generate the evidence narrative in Hindi." in hindi["system"]
    assert "Generate the evidence narrative in Kannada." in kannada["system"]


@pytest.mark.parametrize("language_code, text", [
    ("hi", "साक्ष्य [E1] और संबंध [R1] 84% विश्वास के साथ दर्ज हैं।"),
    ("kn", "ಸಾಕ್ಷ್ಯ [E1] ಮತ್ತು ಸಂಬಂಧ [R1] 84% ವಿಶ್ವಾಸದೊಂದಿಗೆ ದಾಖಲಿಸಲಾಗಿದೆ."),
])
def test_citation_validation_accepts_hindi_and_kannada_labels(language_code, text):
    from backend.ai.narrative.languages import get_narrative_language
    from backend.ai.narrative.safety import validate_narrative_output

    language = get_narrative_language(language_code)
    assert validate_narrative_output(
        f"{text} {language.disclaimer}",
        {"E1", "R1"},
        required_disclaimer=language.disclaimer,
    ).endswith(language.disclaimer)


@pytest.mark.parametrize("confidence", ["84%", "84 %", "84\u00a0%", "84\u202f%"])
def test_safety_accepts_typographic_percentage_spacing(confidence):
    from backend.ai.narrative.safety import validate_narrative_output

    text = f"Evidence [E1] is recorded with {confidence} confidence. {NARRATIVE_DISCLAIMER}"

    validated = validate_narrative_output(text, {"E1"})
    assert "84 % confidence" in validated or "84% confidence" in validated
    assert validated.endswith(NARRATIVE_DISCLAIMER)


def test_prompt_marks_repeated_unlinked_observations_as_uncertain_object_count():
    from backend.ai.narrative.prompt_builder import build_evidence_narrative_prompt

    prompt = build_evidence_narrative_prompt({
        "nodes": [
            {"id": "node-1", "evidence_class": "Hammer", "confidence": 0.9, "source_image": "left.png", "coordinate_source": "image_plane_fallback", "metadata": {"detection_id": "det-1", "entity_id": None}},
            {"id": "node-2", "evidence_class": "Hammer", "confidence": 0.8, "source_image": "right.png", "coordinate_source": "image_plane_fallback", "metadata": {"detection_id": "det-2", "entity_id": None}},
        ],
        "relationships": [],
    }, [])

    assert prompt["unlinked_repeated_classes"] == ["Hammer"]
    import json
    from backend.ai.narrative.safety import validate_narrative_output
    observations = json.loads(prompt["user"])["evidence_observations"]
    assert observations[0]["observation_phrasing"] == "[E1] records a Hammer observation at 90.0% confidence."
    assert observations[1]["observation_phrasing"] == "[E2] records a Hammer observation at 80.0% confidence."
    text = " ".join(item["observation_phrasing"] for item in observations) + " " + NARRATIVE_DISCLAIMER
    assert validate_narrative_output(text, {"E1", "E2"}, {"Hammer"}) == text
    assert "possibly distinct physical objects" in prompt["user"]
    assert "det-1" not in prompt["user"]


def test_prompt_groups_shared_entity_observations_without_exposing_entity_uuid():
    from backend.ai.narrative.prompt_builder import build_evidence_narrative_prompt

    prompt = build_evidence_narrative_prompt({
        "nodes": [
            {"id": "node-1", "evidence_class": "Hammer", "confidence": 0.9, "source_image": "left.png", "coordinate_source": "reconstructed_3d", "metadata": {"detection_id": "det-1", "entity_id": "entity-private-id"}},
            {"id": "node-2", "evidence_class": "Hammer", "confidence": 0.8, "source_image": "right.png", "coordinate_source": "reconstructed_3d", "metadata": {"detection_id": "det-2", "entity_id": "entity-private-id"}},
        ],
        "relationships": [],
    }, [])

    assert "observed_in_image_count" in prompt["user"]
    assert "entity-private-id" not in prompt["user"]
    assert prompt["citation_map"]["E1"]["entity_id"] == "entity-private-id"


def test_safety_rejects_physical_object_count_for_repeated_unlinked_observations():
    from backend.ai.narrative.safety import NarrativeSafetyError, validate_narrative_output

    with pytest.raises(NarrativeSafetyError, match="unlinked_observation_count_claim=hammer"):
        validate_narrative_output(
            f"Two hammers [E1] and [E2] were recorded at 80% confidence. {NARRATIVE_DISCLAIMER}",
            {"E1", "E2"},
            {"Hammer"},
        )


def test_unsafe_narrative_is_blocked_before_persistence_or_display(client, create_case, monkeypatch, tmp_path, caplog):
    from backend.ai.narrative import service as narrative_service
    from backend.database.engine import engine
    from backend.models.evidence_narrative import EvidenceNarrative

    case_id, _ = _seed_completed_case_with_injury(create_case, tmp_path)

    class Response:
        def raise_for_status(self):
            return None

        def json(self):
            return {"choices": [{"message": {"content": f"Evidence [E1] was involved in a murder with 84% confidence. {NARRATIVE_DISCLAIMER}"}}]}

    monkeypatch.setattr(narrative_service, "EVIDENCE_NARRATIVE_PROVIDER", "openai")
    monkeypatch.setattr(narrative_service, "EVIDENCE_NARRATIVE_OPENAI_MODEL", "test-model")
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    monkeypatch.setattr(narrative_service.requests, "post", lambda *_args, **_kwargs: Response())

    response = client.post(f"/api/cases/{case_id}/evidence-narrative")

    assert response.status_code == 200
    assert response.json()["status"] == "BLOCKED"
    assert response.json()["narrative"] is None
    assert response.json()["blocked_reason"] == "prohibited_claim_patterns=\\bmurder\\b"
    assert "raw_output='Evidence [E1] was involved in a murder" in caplog.text
    assert "reasons=['prohibited_claim_patterns=\\\\bmurder\\\\b']" in caplog.text
    with Session(engine) as session:
        stored = session.get(EvidenceNarrative, response.json()["id"])
        assert stored is not None
        assert stored.narrative is None


def test_empty_provider_completion_logs_full_diagnostic_payload(client, create_case, monkeypatch, tmp_path, caplog):
    from backend.ai.narrative import service as narrative_service

    case_id, _ = _seed_completed_case_with_injury(create_case, tmp_path)

    class Response:
        def raise_for_status(self):
            return None

        def json(self):
            return {
                "id": "chatcmpl-test",
                "choices": [{
                    "finish_reason": "length",
                    "message": {"content": "", "reasoning": "internal diagnostic reasoning"},
                }],
            }

    monkeypatch.setattr(narrative_service, "EVIDENCE_NARRATIVE_PROVIDER", "openai")
    monkeypatch.setattr(narrative_service, "EVIDENCE_NARRATIVE_OPENAI_MODEL", "test-model")
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    monkeypatch.setattr(narrative_service.requests, "post", lambda *_args, **_kwargs: Response())

    response = client.post(f"/api/cases/{case_id}/evidence-narrative")

    assert response.status_code == 200
    assert response.json()["status"] == "BLOCKED"
    assert "finish_reason='length'" in caplog.text
    assert "reasoning='internal diagnostic reasoning'" in caplog.text
    assert '"max_tokens": 1500' in caplog.text
    assert '"id": "chatcmpl-test"' in caplog.text
