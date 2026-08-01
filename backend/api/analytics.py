import json

from fastapi import APIRouter, Depends, Response
from sqlmodel import Session, select

from backend.api.dependencies import require_roles
from backend.database.engine import engine
from backend.models.case import Case
from backend.models.user import User
from backend.services.evaluation_service import EvaluationService


router = APIRouter(prefix="/api/analytics", tags=["Evaluation and benchmarks"])
read_access = Depends(require_roles("ADMIN", "INVESTIGATOR", "VIEWER"))
admin_access = Depends(require_roles("ADMIN"))


@router.get("")
def analytics_overview(_user: User = read_access):
    with Session(engine) as session:
        return EvaluationService.overview(session)


@router.get("/export.json")
def export_json(_user: User = read_access):
    with Session(engine) as session:
        return Response(content=json.dumps(EvaluationService.overview(session), default=str), media_type="application/json", headers={"Content-Disposition": "attachment; filename=forensic-benchmarks.json"})


@router.get("/export.csv")
def export_csv(_user: User = read_access):
    with Session(engine) as session:
        return Response(content=EvaluationService.export_csv(session), media_type="text/csv", headers={"Content-Disposition": "attachment; filename=forensic-benchmarks.csv"})


@router.post("/backfill")
def backfill_metrics(_user: User = admin_access):
    with Session(engine) as session:
        cases = session.exec(select(Case)).all()
        recorded = sum(1 for case in cases if EvaluationService.record_case(session, case.id))
        return {"success": True, "message": "Evaluation metrics refreshed", "data": {"records": recorded}, "errors": []}
