from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, field_validator
from sqlmodel import Session

from backend.ai.reasoning.providers import ProviderError
from backend.ai.reasoning.service import InvestigationService
from backend.ai.narrative.service import EvidenceNarrativeService
from backend.ai.narrative.languages import DEFAULT_NARRATIVE_LANGUAGE, get_narrative_language, narrative_language_options
from backend.database.engine import engine
from backend.api.dependencies import require_roles
from backend.models.user import User


router = APIRouter(prefix="/api/cases", tags=["AI Investigator"])


class InvestigationRequest(BaseModel):
    instruction: str | None = Field(default=None, max_length=1000)


class EvidenceNarrativeRequest(BaseModel):
    language: str = Field(default=DEFAULT_NARRATIVE_LANGUAGE, min_length=2, max_length=8)
    regenerate: bool = False

    @field_validator("language")
    @classmethod
    def supported_language(cls, value: str) -> str:
        return get_narrative_language(value).code


@router.post("/{case_id}/investigate", status_code=201)
def investigate_case(case_id: str, request: InvestigationRequest | None = None, _user: User = Depends(require_roles("ADMIN", "INVESTIGATOR"))):
    with Session(engine) as session:
        try:
            result = InvestigationService.investigate(session, case_id, request.instruction if request else None)
        except ProviderError as error:
            raise HTTPException(status_code=503, detail=str(error)) from error
        except ValueError as error:
            raise HTTPException(status_code=422, detail=str(error)) from error
        if result is None:
            raise HTTPException(status_code=404, detail="Case not found")
        return result


@router.get("/{case_id}/evidence-narrative")
def get_evidence_narrative(case_id: str, language: str = DEFAULT_NARRATIVE_LANGUAGE, _user: User = Depends(require_roles("ADMIN", "INVESTIGATOR", "VIEWER"))):
    """Return only the cached evidence narrative; this endpoint never calls an LLM."""

    with Session(engine) as session:
        from backend.repositories.case_repository import CaseRepository

        if CaseRepository.get_case_by_id(session, case_id) is None:
            raise HTTPException(status_code=404, detail="Case not found")
        try:
            selected_language = get_narrative_language(language)
        except ValueError as error:
            raise HTTPException(status_code=422, detail=str(error)) from error
        cached = EvidenceNarrativeService.get_cached(session, case_id, selected_language.code)
        return cached or {
            "case_id": case_id,
            "status": "NOT_GENERATED",
            "language_code": selected_language.code,
            "language_name": selected_language.name,
            "language_display_name": selected_language.display_name,
            "supported_languages": narrative_language_options(),
        }


@router.post("/{case_id}/evidence-narrative")
def generate_evidence_narrative(
    case_id: str,
    request: EvidenceNarrativeRequest | None = None,
    regenerate: bool = False,
    _user: User = Depends(require_roles("ADMIN", "INVESTIGATOR")),
):
    """Generate or return the cached structured-evidence narrative for a case."""

    with Session(engine) as session:
        try:
            selected_language = (request.language if request else DEFAULT_NARRATIVE_LANGUAGE)
            result = EvidenceNarrativeService.generate(
                session,
                case_id,
                regenerate=regenerate or bool(request and request.regenerate),
                language_code=selected_language,
            )
        except ProviderError as error:
            raise HTTPException(status_code=503, detail=str(error)) from error
        except ValueError as error:
            raise HTTPException(status_code=409, detail=str(error)) from error
        if result is None:
            raise HTTPException(status_code=404, detail="Case not found")
        return result
