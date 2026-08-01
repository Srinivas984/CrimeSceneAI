from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session

from backend.database.engine import engine
from backend.reconstruction.intelligence import inspect_reconstruction
from backend.repositories.case_repository import CaseRepository
from backend.api.dependencies import require_roles
from backend.models.user import User


router = APIRouter(prefix="/api/cases", tags=["Reconstruction Intelligence"])


@router.get("/{case_id}/reconstruction-intelligence")
def get_reconstruction_intelligence(case_id: str, _user: User = Depends(require_roles("ADMIN", "INVESTIGATOR", "VIEWER"))):
    with Session(engine) as session:
        case = CaseRepository.get_case_by_id(session, case_id)
        if case is None:
            raise HTTPException(status_code=404, detail="Case not found")
        reconstruction = CaseRepository.get_reconstruction(session, case_id)
        if reconstruction is None or reconstruction.status != "COMPLETED":
            raise HTTPException(status_code=409, detail="Reconstruction intelligence is available after reconstruction is completed")
        return inspect_reconstruction(case_id, CaseRepository.get_images(session, case_id), reconstruction)
