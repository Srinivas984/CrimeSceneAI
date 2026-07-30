from fastapi import APIRouter, HTTPException
from sqlmodel import Session

from backend.database.engine import engine
from backend.services.case_service import CaseService

router = APIRouter(
    prefix="/api/cases",
    tags=["Cases"],
)


@router.get("")
def get_all_cases():

    with Session(engine) as session:

        cases = CaseService.get_all_cases(session)

        return cases


@router.get("/{case_id}")
def get_case(case_id: str):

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