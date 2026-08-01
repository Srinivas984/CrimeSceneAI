import csv
import io
import json
from datetime import datetime
from pathlib import Path

from sqlmodel import Session, select

from backend.config.settings import RAW_DIRECTORY
from backend.models.evaluation import CaseEvaluation
from backend.models.job import JobStage, ProcessingJob
from backend.repositories.case_repository import CaseRepository
from backend.repositories.investigation_repository import InvestigationRepository
from backend.reconstruction.intelligence import inspect_reconstruction


class EvaluationService:
    @staticmethod
    def record_upload_duration(session: Session, case_id: str, seconds: float) -> None:
        evaluation = session.exec(select(CaseEvaluation).where(CaseEvaluation.case_id == case_id)).first() or CaseEvaluation(case_id=case_id)
        evaluation.upload_duration_seconds = round(seconds, 4)
        evaluation.updated_at = datetime.utcnow()
        session.add(evaluation); session.commit()

    @staticmethod
    def record_case(session: Session, case_id: str, pdf_duration_seconds: float | None = None) -> CaseEvaluation | None:
        case = CaseRepository.get_case_by_id(session, case_id)
        if case is None:
            return None
        evaluation = session.exec(select(CaseEvaluation).where(CaseEvaluation.case_id == case_id)).first() or CaseEvaluation(case_id=case_id)
        job = session.exec(select(ProcessingJob).where(ProcessingJob.case_id == case_id)).first()
        stages = {stage.name: stage for stage in session.exec(select(JobStage).where(JobStage.job_id == job.id)).all()} if job else {}
        reconstruction = CaseRepository.get_reconstruction(session, case_id)
        intelligence = inspect_reconstruction(case_id, CaseRepository.get_images(session, case_id), reconstruction) if reconstruction else {"statistics": {}}
        stats = intelligence.get("statistics", {})
        point_cloud = Path(RAW_DIRECTORY / case_id / "dense" / "fused.ply")
        investigation = InvestigationRepository.get_latest(session, case_id)
        result = json.loads(investigation.result_json) if investigation else {}
        statements = [entry for key in ("observations", "possible_sequence", "alternative_sequence", "evidence_gaps", "recommendations") for entry in result.get(key, [])]
        cited = {identifier for entry in statements for identifier in entry.get("evidence_ids", [])}
        graph_nodes = int(result.get("supporting_evidence", {}).get("evidence_ids") and len(result["supporting_evidence"]["evidence_ids"]) or 0)
        evaluation.upload_duration_seconds = None
        evaluation.yolo_duration_seconds = _duration(stages.get("YOLO_DETECTION"))
        evaluation.colmap_duration_seconds = _duration(stages.get("RECONSTRUCTION"))
        evaluation.graph_duration_seconds = _duration(stages.get("EVIDENCE_GRAPH"))
        evaluation.ai_duration_seconds = _duration(stages.get("AI_INVESTIGATION"))
        evaluation.pdf_duration_seconds = pdf_duration_seconds if pdf_duration_seconds is not None else evaluation.pdf_duration_seconds
        evaluation.total_processing_seconds = _job_duration(job)
        evaluation.registered_images = int(stats.get("registered_images", 0))
        evaluation.sparse_points = int(stats.get("sparse_points", 0))
        evaluation.dense_points = int(stats.get("dense_points", 0))
        evaluation.point_cloud_size_bytes = point_cloud.stat().st_size if point_cloud.is_file() else 0
        evaluation.reconstruction_status = reconstruction.status if reconstruction else "PENDING"
        evaluation.reconstruction_success = bool(reconstruction and reconstruction.status == "COMPLETED")
        evaluation.reasoning_latency_seconds = evaluation.ai_duration_seconds
        evaluation.evidence_coverage = round(len(cited) / graph_nodes, 4) if graph_nodes else None
        evaluation.grounded_statement_count = len(statements)
        evaluation.rejected_statement_count = 0
        confidences = [float(entry.get("confidence", 0)) for entry in statements if isinstance(entry, dict)]
        evaluation.average_confidence = round(sum(confidences) / len(confidences), 4) if confidences else None
        evaluation.updated_at = datetime.utcnow()
        session.add(evaluation); session.commit(); session.refresh(evaluation)
        return evaluation

    @staticmethod
    def overview(session: Session) -> dict[str, object]:
        rows = list(session.exec(select(CaseEvaluation).order_by(CaseEvaluation.updated_at.desc())).all())
        completed = [row for row in rows if row.reconstruction_success]
        average = lambda values: round(sum(values) / len(values), 3) if values else 0
        return {"case_count": len(rows), "reconstruction_success_rate": round(len(completed) / len(rows), 4) if rows else 0, "average_processing_seconds": average([row.total_processing_seconds for row in rows if row.total_processing_seconds is not None]), "average_dense_points": average([row.dense_points for row in completed]), "average_ai_latency_seconds": average([row.reasoning_latency_seconds for row in rows if row.reasoning_latency_seconds is not None]), "processing_time_trends": [{"case_id": row.case_id, "value": row.total_processing_seconds or 0, "updated_at": row.updated_at} for row in rows[:30]], "reconstruction": {"completed": len(completed), "failed": len([row for row in rows if row.reconstruction_status == "FAILED"])}, "dataset_statistics": {"evaluated_cases": len(rows), "total_dense_points": sum(row.dense_points for row in rows), "total_point_cloud_bytes": sum(row.point_cloud_size_bytes for row in rows)}, "rows": [EvaluationService.serialize(row) for row in rows]}

    @staticmethod
    def serialize(row: CaseEvaluation) -> dict[str, object]:
        return {column: getattr(row, column) for column in CaseEvaluation.model_fields if column != "id"}

    @staticmethod
    def export_csv(session: Session) -> bytes:
        rows = EvaluationService.overview(session)["rows"]
        output = io.StringIO(); writer = csv.DictWriter(output, fieldnames=list(rows[0].keys()) if rows else ["case_id"]); writer.writeheader(); writer.writerows(rows)
        return output.getvalue().encode("utf-8")


def _duration(stage: JobStage | None) -> float | None:
    return stage.duration_seconds if stage else None


def _job_duration(job: ProcessingJob | None) -> float | None:
    if not job or not job.started_at or not job.completed_at: return None
    return round((job.completed_at - job.started_at).total_seconds(), 4)
