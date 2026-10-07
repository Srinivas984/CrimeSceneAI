import logging

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from sqlmodel import Session

from backend.database.engine import engine
from backend.services.case_service import CaseService
from backend.reports.pdf_report import build_case_report_pdf
from backend.schemas import CaseDetailRead, CaseRead
from backend.api.dependencies import require_roles
from backend.models.user import User

router = APIRouter(
    prefix="/api/cases",
    tags=["Cases"],
)
logger = logging.getLogger("forensic.api.cases")


read_access = Depends(require_roles("ADMIN", "INVESTIGATOR", "VIEWER"))


@router.get("", response_model=list[CaseRead])
def get_all_cases(_user: User = read_access):

    with Session(engine) as session:

        cases, _total = CaseService.get_all_cases(session)

        return cases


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
def get_case_evidence(
    case_id: str,
    include_low_confidence: bool = Query(default=False),
    _user: User = read_access,
):
    """Return confirmed evidence by default; preserve low-confidence audit records on request."""
    with Session(engine) as session:
        if CaseService.get_case_details(session, case_id) is None:
            raise HTTPException(status_code=404, detail="Case not found")
        return {
            "success": True,
            "message": "Evidence retrieved",
            "data": [CaseService.serialize_detection(item) for item in CaseService.get_case_detections(session, case_id, include_low_confidence)],
            "errors": [],
        }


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

            pdf_bytes = build_case_report_pdf(case)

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
