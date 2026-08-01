from sqlalchemy import delete
from sqlmodel import Session, select

from backend.models.evidence_graph import EvidenceGraph, EvidenceGraphNode, EvidenceGraphRelationship


class EvidenceGraphRepository:
    @staticmethod
    def get_graph(session: Session, case_id: str) -> EvidenceGraph | None:
        return session.exec(select(EvidenceGraph).where(EvidenceGraph.case_id == case_id).order_by(EvidenceGraph.created_at.desc())).first()

    @staticmethod
    def get_nodes(session: Session, graph_id: str) -> list[EvidenceGraphNode]:
        return list(session.exec(select(EvidenceGraphNode).where(EvidenceGraphNode.graph_id == graph_id).order_by(EvidenceGraphNode.id)).all())

    @staticmethod
    def get_relationships(session: Session, graph_id: str) -> list[EvidenceGraphRelationship]:
        return list(session.exec(select(EvidenceGraphRelationship).where(EvidenceGraphRelationship.graph_id == graph_id).order_by(EvidenceGraphRelationship.relationship, EvidenceGraphRelationship.id)).all())

    @staticmethod
    def clear_graph(session: Session, graph: EvidenceGraph | None) -> None:
        if graph is None:
            return
        session.execute(delete(EvidenceGraphRelationship).where(EvidenceGraphRelationship.graph_id == graph.id))
        session.execute(delete(EvidenceGraphNode).where(EvidenceGraphNode.graph_id == graph.id))
        session.execute(delete(EvidenceGraph).where(EvidenceGraph.id == graph.id))
        session.flush()
