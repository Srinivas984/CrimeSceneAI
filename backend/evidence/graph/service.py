import json
from uuid import NAMESPACE_URL, uuid5

from sqlmodel import Session

from backend.evidence.graph.engine import build_evidence_graph
from backend.evidence.graph.engine import EVIDENCE_GRAPH_BUILD_VERSION
from backend.models.evidence_graph import EvidenceGraph
from backend.repositories.case_repository import CaseRepository
from backend.repositories.evidence_graph_repository import EvidenceGraphRepository
from backend.services.case_validation import is_completed_case


class EvidenceGraphService:
    @staticmethod
    def get_or_build(session: Session, case_id: str) -> dict[str, object] | None:
        case = CaseRepository.get_case_by_id(session, case_id)
        if case is None:
            return None
        if not is_completed_case(case):
            raise ValueError("Evidence intelligence is available after reconstruction is completed")

        graph = EvidenceGraphRepository.get_graph(session, case_id)
        if graph is None or EvidenceGraphRepository.graph_contains_unconfirmed_detection(session, graph.id) or EvidenceGraphService._is_outdated(graph):
            graph = EvidenceGraphService.rebuild(session, case_id)
        return EvidenceGraphService.serialize_graph(session, graph)

    @staticmethod
    def rebuild(session: Session, case_id: str) -> EvidenceGraph:
        case = CaseRepository.get_case_by_id(session, case_id)
        if case is None:
            raise ValueError("Case not found")
        if not is_completed_case(case):
            raise ValueError("Evidence intelligence is available after reconstruction is completed")

        images = CaseRepository.get_images(session, case_id)
        detections = CaseRepository.get_detections(session, case_id)
        reconstruction = CaseRepository.get_reconstruction(session, case_id)
        nodes, relationships, statistics, timeline = build_evidence_graph(detections, images, case, reconstruction)

        EvidenceGraphRepository.clear_graph(session, EvidenceGraphRepository.get_graph(session, case_id))
        graph = EvidenceGraph(id=str(uuid5(NAMESPACE_URL, f"evidence-graph:{case_id}")), case_id=case_id, statistics=json.dumps(statistics, sort_keys=True), timeline=json.dumps(timeline))
        session.add(graph)
        session.flush()
        for node in nodes:
            node.graph_id = graph.id
            session.add(node)
        session.flush()
        for relationship in relationships:
            relationship.graph_id = graph.id
            session.add(relationship)
        session.flush()
        session.commit()
        session.refresh(graph)
        return graph

    @staticmethod
    def get_relationships(session: Session, case_id: str) -> dict[str, object] | None:
        graph = EvidenceGraphService._get_persisted_or_build(session, case_id)
        if graph is None:
            return None
        return {"case_id": case_id, "graph_id": graph.id, "relationships": [EvidenceGraphService._serialize_relationship(item) for item in EvidenceGraphRepository.get_relationships(session, graph.id)]}

    @staticmethod
    def get_statistics(session: Session, case_id: str) -> dict[str, object] | None:
        graph = EvidenceGraphService._get_persisted_or_build(session, case_id)
        if graph is None:
            return None
        return {"case_id": case_id, "graph_id": graph.id, "statistics": json.loads(graph.statistics)}

    @staticmethod
    def get_timeline(session: Session, case_id: str) -> dict[str, object] | None:
        graph = EvidenceGraphService._get_persisted_or_build(session, case_id)
        if graph is None:
            return None
        return {"case_id": case_id, "graph_id": graph.id, "timeline": json.loads(graph.timeline)}

    @staticmethod
    def _get_persisted_or_build(session: Session, case_id: str) -> EvidenceGraph | None:
        case = CaseRepository.get_case_by_id(session, case_id)
        if case is None:
            return None
        if not is_completed_case(case):
            raise ValueError("Evidence intelligence is available after reconstruction is completed")
        graph = EvidenceGraphRepository.get_graph(session, case_id)
        if graph is None or EvidenceGraphRepository.graph_contains_unconfirmed_detection(session, graph.id) or EvidenceGraphService._is_outdated(graph):
            return EvidenceGraphService.rebuild(session, case_id)
        return graph

    @staticmethod
    def _is_outdated(graph: EvidenceGraph) -> bool:
        try:
            return json.loads(graph.statistics or "{}").get("build_version") != EVIDENCE_GRAPH_BUILD_VERSION
        except (TypeError, ValueError, json.JSONDecodeError):
            return True

    @staticmethod
    def _serialize_relationship(relationship) -> dict[str, object]:
        return {"id": relationship.id, "source_node_id": relationship.source_node_id, "target_node_id": relationship.target_node_id, "relationship": relationship.relationship, "distance": relationship.distance, "confidence": relationship.confidence, "same_image": relationship.same_image, "metadata": json.loads(relationship.metadata_json)}

    @staticmethod
    def serialize_graph(session: Session, graph: EvidenceGraph) -> dict[str, object]:
        nodes = EvidenceGraphRepository.get_nodes(session, graph.id)
        relationships = EvidenceGraphRepository.get_relationships(session, graph.id)
        return {
            "id": graph.id,
            "case_id": graph.case_id,
            "created_at": graph.created_at,
            "updated_at": graph.updated_at,
            "nodes": [{
                "id": node.id,
                "detection_id": node.detection_id,
                "evidence_class": node.evidence_class,
                "original_detector_class": node.original_detector_class,
                "confidence": node.confidence,
                "bounding_box": json.loads(node.bounding_box) if node.bounding_box else None,
                "source_image": node.source_image,
                "source_image_id": node.source_image_id,
                "coordinates": {"x": node.coordinate_x, "y": node.coordinate_y, "z": node.coordinate_z} if node.coordinate_x is not None else None,
                "coordinate_source": node.coordinate_source,
                "coordinate_confidence": node.coordinate_confidence,
                "cluster_id": node.cluster_id,
                "metadata": json.loads(node.metadata_json),
            } for node in nodes],
            "relationships": [EvidenceGraphService._serialize_relationship(relationship) for relationship in relationships],
            "statistics": json.loads(graph.statistics),
            "timeline": json.loads(graph.timeline),
        }
