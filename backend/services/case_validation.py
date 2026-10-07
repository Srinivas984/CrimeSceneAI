from __future__ import annotations

from backend.models.case import Case
from backend.repositories.case_repository import CaseRepository
from backend.repositories.evidence_graph_repository import EvidenceGraphRepository
from backend.repositories.investigation_repository import InvestigationRepository


COMPLETED_CASE_STATUSES = {"COMPLETED", "COMPLETED_WITH_WARNINGS"}


def is_completed_case(case: Case | None) -> bool:
    return bool(case and case.status in COMPLETED_CASE_STATUSES)


class CaseValidationService:
    """Evaluate persisted processing outputs without changing detections or assets.

    A validation result is intentionally derived from the stored case data.  The
    upload lifecycle is not gated by this assessment: callers may persist a
    warning status after processing, while the case, images and raw detections
    remain available for review.
    """

    @staticmethod
    def evaluate(session, case_id: str) -> dict[str, object] | None:
        case = CaseRepository.get_case_by_id(session, case_id)
        if case is None:
            return None

        audited_detections = CaseRepository.get_detections(session, case_id, include_low_confidence=True)
        confirmed_detections = CaseRepository.get_detections(session, case_id)
        images = CaseRepository.get_images(session, case_id)
        reconstruction = CaseRepository.get_reconstruction(session, case_id)
        graph = EvidenceGraphRepository.get_graph(session, case_id)
        graph_nodes = EvidenceGraphRepository.get_nodes(session, graph.id) if graph else []
        investigation = InvestigationRepository.get_latest(session, case_id)

        issues: list[str] = []
        if not confirmed_detections:
            issues.append("No detections meet the configured confirmation threshold.")
        if any(detection.low_confidence for detection in audited_detections):
            issues.append("One or more detections are below the configured confidence threshold and remain audit-only.")
        if reconstruction and reconstruction.status == "FAILED":
            issues.append("Dense reconstruction failed.")
        if len(images) >= 5 and (reconstruction is None or reconstruction.status != "COMPLETED" or not reconstruction.point_cloud_path):
            issues.append("A dense reconstruction artifact is unavailable.")
        if confirmed_detections and not graph_nodes:
            issues.append("Confirmed detections did not produce evidence graph nodes.")
        if confirmed_detections and investigation is None:
            issues.append("The grounded investigator briefing was not generated.")

        return {
            "status": "VALIDATED" if not issues else "VALIDATION_FAILED",
            "is_showcase_ready": not issues,
            "issues": issues,
            "image_count": len(images),
            "detection_count": len(audited_detections),
            "confirmed_detection_count": len(confirmed_detections),
            "low_confidence_detection_count": sum(detection.low_confidence for detection in audited_detections),
            "graph_node_count": len(graph_nodes),
            "reconstruction_status": reconstruction.status if reconstruction else None,
            "reasoning_available": investigation is not None,
        }

    @staticmethod
    def apply_processing_result(session, case_id: str) -> dict[str, object] | None:
        case = CaseRepository.get_case_by_id(session, case_id)
        result = CaseValidationService.evaluate(session, case_id)
        if case is None or result is None:
            return None

        case.status = "COMPLETED" if result["is_showcase_ready"] else "COMPLETED_WITH_WARNINGS"
        session.add(case)
        session.commit()
        session.refresh(case)
        return result
