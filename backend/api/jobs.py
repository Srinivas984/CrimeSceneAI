from fastapi import APIRouter, Depends, HTTPException, Query
from sqlmodel import Session, select

from backend.api.dependencies import require_roles
from backend.database.engine import engine
from backend.jobs.manager import job_manager
from backend.jobs.service import serialize_job
from backend.models.job import ProcessingJob
from backend.models.user import User


router = APIRouter(prefix="/api/jobs", tags=["Processing jobs"])
read_access = Depends(require_roles("ADMIN", "INVESTIGATOR", "VIEWER"))
write_access = Depends(require_roles("ADMIN", "INVESTIGATOR"))


@router.get("")
def list_jobs(page: int = Query(default=1, ge=1), page_size: int = Query(default=25, ge=1, le=100), _user: User = read_access):
    with Session(engine) as session:
        total = len(session.exec(select(ProcessingJob.id)).all())
        jobs = session.exec(select(ProcessingJob).order_by(ProcessingJob.created_at.desc()).offset((page - 1) * page_size).limit(page_size)).all()
        return {"success": True, "message": "Jobs retrieved", "data": [serialize_job(session, item) for item in jobs], "pagination": {"page": page, "page_size": page_size, "total": total, "pages": (total + page_size - 1) // page_size}, "errors": []}


@router.post("")
def create_job_placeholder(_user: User = write_access):
    raise HTTPException(status_code=422, detail="Jobs are created by evidence upload to preserve evidence integrity")


@router.get("/{job_id}")
def get_job(job_id: str, _user: User = read_access):
    with Session(engine) as session:
        job = session.get(ProcessingJob, job_id)
        if job is None: raise HTTPException(status_code=404, detail="Job not found")
        return serialize_job(session, job)


@router.delete("/{job_id}")
def delete_job(job_id: str, _user: User = write_access):
    with Session(engine) as session:
        job = session.get(ProcessingJob, job_id)
        if job is None: raise HTTPException(status_code=404, detail="Job not found")
        if job.status not in {"COMPLETED", "FAILED", "CANCELLED"}: raise HTTPException(status_code=409, detail="Cancel an active job before deletion")
        session.delete(job); session.commit()
    return {"success": True, "message": "Job deleted", "data": None, "errors": []}


@router.post("/{job_id}/cancel")
def cancel_job(job_id: str, _user: User = write_access):
    with Session(engine) as session:
        job = session.get(ProcessingJob, job_id)
        if job is None: raise HTTPException(status_code=404, detail="Job not found")
        if job.status in {"COMPLETED", "FAILED", "CANCELLED"}: raise HTTPException(status_code=409, detail="Job is already terminal")
        job.cancel_requested = True
        if job.status == "QUEUED": job.status = "CANCELLED"
        session.add(job); session.commit(); session.refresh(job)
        return serialize_job(session, job)
