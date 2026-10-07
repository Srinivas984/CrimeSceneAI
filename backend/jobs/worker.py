import logging
from datetime import UTC, datetime
from pathlib import Path

from sqlmodel import Session

from backend.database.engine import engine
from backend.config.settings import is_low_confidence_detection
from backend.detection.detector import detect_objects
from backend.evidence.class_registry import map_evidence_label
from backend.evidence.graph.service import EvidenceGraphService
from backend.ai.reasoning.service import InvestigationService
from backend.jobs.service import log, set_stage
from backend.models.detection import Detection
from backend.models.job import ProcessingJob
from backend.models.reconstruction import Reconstruction
from backend.reconstruction.reconstructor import reconstruct
from backend.repositories.case_repository import CaseRepository
from backend.services.evaluation_service import EvaluationService
from backend.services.case_validation import CaseValidationService


logger = logging.getLogger("forensic.jobs.worker")


def _cancelled(session: Session, job: ProcessingJob) -> bool:
    session.refresh(job)
    return job.cancel_requested


def _finish_cancelled(session: Session, job: ProcessingJob) -> None:
    job.status = "CANCELLED"; job.completed_at = datetime.now(UTC); job.updated_at = job.completed_at
    log(session, job.id, "WARNING", "Cancellation completed at a safe stage boundary")
    session.add(job); session.commit()


def process_job(job_id: str) -> None:
    with Session(engine) as session:
        job = session.get(ProcessingJob, job_id)
        if job is None or job.status in {"COMPLETED", "CANCELLED"}:
            return
        job.status = "STARTING"; job.started_at = job.started_at or datetime.now(UTC); session.add(job); session.commit(); session.refresh(job)
        case = CaseRepository.get_case_by_id(session, job.case_id)
        if case is None:
            job.status = "FAILED"; job.error = "Case record is unavailable"; job.completed_at = datetime.now(UTC); session.add(job); session.commit(); return
        try:
            job.status = "RUNNING"; case.status = "DETECTING"; session.add_all([job, case]); session.commit()
            set_stage(session, job, "YOLO_DETECTION", "RUNNING", 5); log(session, job.id, "INFO", "YOLO detection started"); session.commit()
            images = CaseRepository.get_images(session, case.id)
            for index, image in enumerate(images, start=1):
                if _cancelled(session, job): _finish_cancelled(session, job); return
                result = detect_objects(image.file_path, image.id)
                for item in result["detections"]:
                    CaseRepository.add_detection(session, Detection(case_id=case.id, image_id=image.id, object_name=map_evidence_label(item["class"]), source_class=item["class"], confidence=item["confidence"], low_confidence=item.get("low_confidence", is_low_confidence_detection(item["confidence"])), bbox=item["bbox"], processed_image=result["processed_image"]))
                set_stage(session, job, "YOLO_DETECTION", "RUNNING", 5 + int(index / max(len(images), 1) * 35))
            set_stage(session, job, "YOLO_DETECTION", "COMPLETED", 40); log(session, job.id, "INFO", "YOLO detection completed"); session.commit()
            if _cancelled(session, job): _finish_cancelled(session, job); return
            if len(images) >= 5:
                case.status = "RECONSTRUCTING"; session.add(case); session.commit(); set_stage(session, job, "RECONSTRUCTION", "RUNNING", 45); log(session, job.id, "INFO", "COLMAP reconstruction started"); session.commit()
                result = reconstruct(str(Path(images[0].file_path).parent), case.id)
                session.add(Reconstruction(case_id=case.id, status="COMPLETED", sparse_path=result["sparse_path"], model_path=result["dense_path"], dense_path=result["dense_path"], point_cloud_path=result["point_cloud"], created_at=datetime.now(UTC), updated_at=datetime.now(UTC)))
                set_stage(session, job, "RECONSTRUCTION", "COMPLETED", 75)
            else:
                set_stage(session, job, "RECONSTRUCTION", "COMPLETED", 75); log(session, job.id, "INFO", "Reconstruction skipped: fewer than five images")
            case.status = "COMPLETED"; session.add(case); session.commit()
            set_stage(session, job, "EVIDENCE_GRAPH", "RUNNING", 80); EvidenceGraphService.get_or_build(session, case.id); set_stage(session, job, "EVIDENCE_GRAPH", "COMPLETED", 88)
            run_optional_investigation(session, job, case.id)
            validation = CaseValidationService.apply_processing_result(session, case.id)
            if validation and not validation["is_showcase_ready"]:
                log(session, job.id, "WARNING", "Case processing completed with evidence validation warnings")
                session.commit()
            set_stage(session, job, "REPORT_PREPARATION", "COMPLETED", 100); log(session, job.id, "INFO", "Report is ready for on-demand generation")
            job.status = "COMPLETED"; job.progress = 100; job.completed_at = datetime.now(UTC); job.updated_at = job.completed_at; session.add(job); session.commit()
            EvaluationService.record_case(session, case.id)
        except Exception as error:
            logger.exception("job_failed job_id=%s", job.id)
            if case.status == "RECONSTRUCTING":
                case.status = "RECONSTRUCTION_FAILED"
                if CaseRepository.get_reconstruction(session, case.id) is None:
                    session.add(Reconstruction(case_id=case.id, status="FAILED", error="Reconstruction failed. Review job logs for details.", created_at=datetime.now(UTC), updated_at=datetime.now(UTC)))
            else:
                case.status = "PROCESSING_FAILED"
            job.status = "FAILED"; job.error = str(error); job.completed_at = datetime.now(UTC); job.updated_at = job.completed_at
            log(session, job.id, "ERROR", str(error)); session.add_all([case, job]); session.commit()
            EvaluationService.record_case(session, case.id)


def run_optional_investigation(session, job, case_id):
    """An empty confirmed graph cannot support a briefing; preserve geometry results."""
    if not CaseRepository.get_detections(session, case_id):
        reason = "Skipped: no confirmed detection observations support an investigator briefing."
        set_stage(session, job, "AI_INVESTIGATION", "SKIPPED", 96, error=reason)
        log(session, job.id, "WARNING", reason)
        session.commit()
        return
    set_stage(session, job, "AI_INVESTIGATION", "RUNNING", 90)
    InvestigationService.investigate(session, case_id)
    set_stage(session, job, "AI_INVESTIGATION", "COMPLETED", 96)
