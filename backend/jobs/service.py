from datetime import UTC, datetime

from sqlmodel import Session, select

from backend.models.job import JobLog, JobStage, ProcessingJob


STAGES = ["YOLO_DETECTION", "RECONSTRUCTION", "EVIDENCE_GRAPH", "AI_INVESTIGATION", "REPORT_PREPARATION"]


def create_job(session: Session, case_id: str) -> ProcessingJob:
    job = ProcessingJob(case_id=case_id, status="QUEUED")
    session.add(job); session.flush()
    for name in STAGES:
        session.add(JobStage(job_id=job.id, name=name))
    log(session, job.id, "INFO", "Job queued")
    session.commit(); session.refresh(job)
    return job


def log(session: Session, job_id: str, level: str, message: str) -> None:
    session.add(JobLog(job_id=job_id, level=level, message=message))


def set_stage(session: Session, job: ProcessingJob, name: str, status: str, percentage: int, error: str | None = None) -> None:
    stage = session.exec(select(JobStage).where(JobStage.job_id == job.id, JobStage.name == name)).first()
    now = datetime.utcnow()
    if stage:
        stage.status, stage.percentage, stage.error = status, percentage, error
        if status == "RUNNING": stage.started_at = stage.started_at or now
        if status in {"COMPLETED", "FAILED", "CANCELLED", "SKIPPED"}:
            stage.completed_at = now
            if stage.started_at: stage.duration_seconds = (now - stage.started_at).total_seconds()
        session.add(stage)
    job.current_stage, job.progress, job.updated_at = name, percentage, now
    session.add(job); session.commit(); session.refresh(job)


def serialize_job(session: Session, job: ProcessingJob) -> dict[str, object]:
    stages = session.exec(select(JobStage).where(JobStage.job_id == job.id).order_by(JobStage.id)).all()
    logs = session.exec(select(JobLog).where(JobLog.job_id == job.id).order_by(JobLog.created_at.desc()).limit(100)).all()
    elapsed = (datetime.utcnow() - job.started_at).total_seconds() if job.started_at and job.status in {"STARTING", "RUNNING"} else None
    return {"id": job.id, "case_id": job.case_id, "status": job.status, "progress": job.progress, "current_stage": job.current_stage, "retry_count": job.retry_count, "cancel_requested": job.cancel_requested, "error": job.error, "created_at": job.created_at, "started_at": job.started_at, "completed_at": job.completed_at, "elapsed_seconds": elapsed, "estimated_remaining_seconds": None, "stages": [{"name": item.name, "status": item.status, "percentage": item.percentage, "started_at": item.started_at, "completed_at": item.completed_at, "duration_seconds": item.duration_seconds, "error": item.error} for item in stages], "logs": [{"level": item.level, "message": item.message, "created_at": item.created_at} for item in logs]}
