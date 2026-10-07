from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session

from backend.database.engine import engine
from backend.evidence.graph.flythrough import EvidenceFlythroughService
from backend.evidence.graph.service import EvidenceGraphService
from backend.api.dependencies import require_roles
from backend.models.user import User


router = APIRouter(prefix="/api/cases", tags=["Evidence Intelligence"])


def _intelligence_response(case_id: str, method_name: str):
    with Session(engine) as session:
        try:
            result = getattr(EvidenceGraphService, method_name)(session, case_id)
        except ValueError as error:
            raise HTTPException(status_code=409, detail=str(error)) from error
        if result is None:
            raise HTTPException(status_code=404, detail="Case not found")
        return result


@router.get("/{case_id}/graph")
def get_evidence_graph(case_id: str, _user: User = Depends(require_roles("ADMIN", "INVESTIGATOR", "VIEWER"))):
    return _intelligence_response(case_id, "get_or_build")


@router.get("/{case_id}/relationships")
def get_relationships(case_id: str, _user: User = Depends(require_roles("ADMIN", "INVESTIGATOR", "VIEWER"))):
    return _intelligence_response(case_id, "get_relationships")


@router.get("/{case_id}/statistics")
def get_statistics(case_id: str, _user: User = Depends(require_roles("ADMIN", "INVESTIGATOR", "VIEWER"))):
    return _intelligence_response(case_id, "get_statistics")


@router.get("/{case_id}/timeline")
def get_timeline(case_id: str, _user: User = Depends(require_roles("ADMIN", "INVESTIGATOR", "VIEWER"))):
    return _intelligence_response(case_id, "get_timeline")


@router.get("/{case_id}/flythrough")
def get_flythrough(case_id: str, _user: User = Depends(require_roles("ADMIN", "INVESTIGATOR", "VIEWER"))):
    with Session(engine) as session:
        try:
            result = EvidenceFlythroughService.get_waypoints(session, case_id)
        except ValueError as error:
            raise HTTPException(status_code=409, detail=str(error)) from error
        if result is None:
            raise HTTPException(status_code=404, detail="Case not found")
        return result
