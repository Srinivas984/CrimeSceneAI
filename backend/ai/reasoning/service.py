import json

from sqlmodel import Session

from backend.ai.reasoning.engine import ReasoningEngine
from backend.ai.reasoning.safety import validate_instruction
from backend.evidence.graph.service import EvidenceGraphService
from backend.models.investigation import Investigation
from backend.repositories.investigation_repository import InvestigationRepository
from backend.services.injury_analysis_service import InjuryAnalysisService


class InvestigationService:
    @staticmethod
    def investigate(session: Session, case_id: str, instruction: str | None = None) -> dict[str, object] | None:
        validate_instruction(instruction)
        graph = EvidenceGraphService.get_or_build(session, case_id)
        if graph is None:
            return None
        report, provider, model = ReasoningEngine.investigate(graph, instruction)
        report["timeline"] = graph["timeline"]
        # Add opt-in injury observations separately; the existing rule-based
        # scene summary and statement-generation logic remains unchanged.
        report["injury_findings"] = InjuryAnalysisService.build_briefing_findings(
            InjuryAnalysisService.list_case_results(session, case_id),
            graph,
        )
        investigation = Investigation(case_id=case_id, provider=provider, model=model, result_json=json.dumps(report, sort_keys=True))
        InvestigationRepository.add(session, investigation)
        session.commit()
        session.refresh(investigation)
        return {"id": investigation.id, "case_id": case_id, "provider": provider, "model": model, "created_at": investigation.created_at, **report}

    @staticmethod
    def get_latest(session: Session, case_id: str) -> dict[str, object] | None:
        investigation = InvestigationRepository.get_latest(session, case_id)
        if investigation is None:
            return None
        return {"id": investigation.id, "case_id": investigation.case_id, "provider": investigation.provider, "model": investigation.model, "created_at": investigation.created_at, **json.loads(investigation.result_json)}
