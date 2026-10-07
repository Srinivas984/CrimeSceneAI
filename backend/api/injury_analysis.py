from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Session

from backend.api.dependencies import require_roles
from backend.database.engine import engine
from backend.models.detection import Detection
from backend.models.user import User
from backend.repositories.case_repository import CaseRepository
from backend.services.injury_analysis_service import InjuryAnalysisService


router = APIRouter(prefix="/api", tags=["Injury geometry observations"])
read_access = Depends(require_roles("ADMIN", "INVESTIGATOR", "VIEWER"))
write_access = Depends(require_roles("ADMIN", "INVESTIGATOR"))


@router.get("/cases/{case_id}/injury-analysis")
def get_case_injury_analysis(case_id: str, _user: User = read_access):
    """Read only persisted, opt-in geometry observations for this case."""

    with Session(engine) as session:
        if CaseRepository.get_case_by_id(session, case_id) is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Case not found")
        return {
            "case_id": case_id,
            "items": InjuryAnalysisService.list_case_results(session, case_id),
        }


@router.post("/detections/{detection_id}/injury-analysis", status_code=status.HTTP_201_CREATED)
def create_detection_injury_analysis(detection_id: str, _user: User = write_access):
    """Explicitly run the rules-based geometry observation for one detection."""

    with Session(engine) as session:
        if session.get(Detection, detection_id) is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Detection not found")
        try:
            InjuryAnalysisService.analyze_detection(session, detection_id)
        except ValueError as error:
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(error)) from error
        result = InjuryAnalysisService.get_detection_result(session, detection_id)
        if result is None:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Injury analysis could not be persisted")
        return result
