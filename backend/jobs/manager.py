import logging
import threading
from concurrent.futures import ThreadPoolExecutor

from sqlmodel import Session, select

from backend.config.settings import JOB_MAX_CONCURRENT_RECONSTRUCTIONS
from backend.database.engine import engine
from backend.models.job import ProcessingJob


logger = logging.getLogger("forensic.jobs")


class JobManager:
    def __init__(self) -> None:
        self.executor = ThreadPoolExecutor(max_workers=max(1, JOB_MAX_CONCURRENT_RECONSTRUCTIONS), thread_name_prefix="forensic-worker")
        self.running: set[str] = set()
        self.lock = threading.Lock()

    def enqueue(self, job_id: str) -> None:
        with self.lock:
            if job_id in self.running:
                return
            if getattr(self.executor, "_shutdown", False):
                self.executor = ThreadPoolExecutor(max_workers=max(1, JOB_MAX_CONCURRENT_RECONSTRUCTIONS), thread_name_prefix="forensic-worker")
            self.running.add(job_id)
        self.executor.submit(self._run, job_id)

    def _run(self, job_id: str) -> None:
        try:
            from backend.jobs.worker import process_job
            process_job(job_id)
        except Exception:
            logger.exception("job_worker_crashed job_id=%s", job_id)
        finally:
            with self.lock:
                self.running.discard(job_id)

    def recover(self) -> None:
        with Session(engine) as session:
            jobs = session.exec(select(ProcessingJob).where(ProcessingJob.status.in_(["QUEUED", "STARTING", "RUNNING"]))).all()
            for job in jobs:
                if job.cancel_requested:
                    job.status = "CANCELLED"
                else:
                    job.status = "QUEUED"
                    job.current_stage = None
                session.add(job)
            session.commit()
        for job in jobs:
            if not job.cancel_requested:
                self.enqueue(job.id)

    def shutdown(self) -> None:
        self.executor.shutdown(wait=False, cancel_futures=False)


job_manager = JobManager()
