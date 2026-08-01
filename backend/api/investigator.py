from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlmodel import Session

from backend.ai.reasoning.providers import ProviderError
from backend.ai.reasoning.service import InvestigationService
from backend.database.engine import engine
from backend.api.dependencies import require_roles
from backend.models.user import User


router = APIRouter(prefix="/api/cases", tags=["AI Investigator"])


class InvestigationRequest(BaseModel):
    instruction: str | None = Field(default=None, max_length=1000)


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
