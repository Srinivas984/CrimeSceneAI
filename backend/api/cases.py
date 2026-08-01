import logging
import time

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from sqlmodel import Session

from backend.database.engine import engine
from backend.services.case_service import CaseService
from backend.ai.reasoning.service import InvestigationService
from backend.reports.pdf_report import build_case_report_pdf
from backend.schemas import CaseDetailRead, CaseRead
from backend.api.dependencies import require_roles
from backend.models.user import User
from backend.services.evaluation_service import EvaluationService
from backend.repositories.case_repository import CaseRepository
from backend.repositories.investigation_repository import InvestigationRepository

router = APIRouter(
    prefix="/api/cases",
    tags=["Cases"],
)
logger = logging.getLogger("forensic.api.cases")
read_access = Depends(require_roles("ADMIN", "INVESTIGATOR", "VIEWER"))


@router.get("")
def get_all_cases(page: int | None = Query(default=None, ge=1), page_size: int = Query(default=25, ge=1, le=100), sort: str = Query(default="created_at"), order: str = Query(default="desc", pattern="^(asc|desc)$"), _user: User = read_access):

    with Session(engine) as session:

        cases, total = CaseService.get_all_cases(session, page, page_size, sort, order)
        if page is None:
            return cases
        return {"success": True, "message": "Cases retrieved", "data": cases, "pagination": {"page": page, "page_size": page_size, "total": total, "pages": (total + page_size - 1) // page_size}, "errors": []}


@router.get("/{case_id}", response_model=CaseDetailRead)
def get_case(case_id: str, _user: User = read_access):

    with Session(engine) as session:

        case = CaseService.get_case_details(
            session,
            case_id,
        )

        if case is None:
            raise HTTPException(
                status_code=404,
                detail="Case not found",
            )

        return case


@router.get("/{case_id}/evidence")
def get_evidence(case_id: str, page: int = Query(default=1, ge=1), page_size: int = Query(default=25, ge=1, le=100), order: str = Query(default="desc", pattern="^(asc|desc)$"), _user: User = read_access):
    with Session(engine) as session:
        if CaseRepository.get_case_by_id(session, case_id) is None:
            raise HTTPException(status_code=404, detail="Case not found")
        items = CaseRepository.get_detections(session, case_id)
        if order == "desc":
            items.reverse()
        total = len(items)
        records = [CaseService.serialize_detection(item) for item in items[(page - 1) * page_size:page * page_size]]
        return {"success": True, "message": "Evidence retrieved", "data": records, "pagination": {"page": page, "page_size": page_size, "total": total, "pages": (total + page_size - 1) // page_size}, "errors": []}


@router.get("/{case_id}/investigations")
def get_investigations(case_id: str, page: int = Query(default=1, ge=1), page_size: int = Query(default=25, ge=1, le=100), order: str = Query(default="desc", pattern="^(asc|desc)$"), _user: User = read_access):
    with Session(engine) as session:
        if CaseRepository.get_case_by_id(session, case_id) is None:
            raise HTTPException(status_code=404, detail="Case not found")
        records, total = InvestigationRepository.list_for_case(session, case_id, page, page_size, order)
        data = [{"id": item.id, "case_id": item.case_id, "provider": item.provider, "model": item.model, "prompt_version": item.prompt_version, "created_at": item.created_at} for item in records]
        return {"success": True, "message": "Investigations retrieved", "data": data, "pagination": {"page": page, "page_size": page_size, "total": total, "pages": (total + page_size - 1) // page_size}, "errors": []}


@router.get("/{case_id}/report")
def download_case_report(case_id: str, _user: User = read_access):

    with Session(engine) as session:

        case = CaseService.get_case_details(
            session,
            case_id,
        )

        if case is None:
            raise HTTPException(
                status_code=404,
                detail="Case not found",
            )

        try:
            started = time.perf_counter()
            investigation = InvestigationService.get_latest(session, case_id)
            pdf_bytes = build_case_report_pdf(case, investigation)
            EvaluationService.record_case(session, case_id, time.perf_counter() - started)

        except Exception:
            logger.exception("report_generation_failed case_id=%s", case_id)

            raise HTTPException(
                status_code=500,
                detail="Report generation failed",
            )

        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={
                "Content-Disposition": f'attachment; filename="case_{case_id}_report.pdf"',
            },
        )
