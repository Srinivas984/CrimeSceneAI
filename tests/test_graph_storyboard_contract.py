"""The storyboard joins persisted detections to graph nodes by detection_id."""
from types import SimpleNamespace
from unittest.mock import patch

from backend.evidence.graph.service import EvidenceGraphService


def test_graph_serialization_preserves_detection_join_key():
    graph = SimpleNamespace(id='graph', case_id='case', created_at=None,
                            updated_at=None, statistics='{}', timeline='[]')
    node = SimpleNamespace(id='node', detection_id='detection', evidence_class='Hammer',
        original_detector_class='Hammer', confidence=.8, bounding_box='[1,2,3,4]',
        source_image='photo.png', source_image_id='image', coordinate_x=1,
        coordinate_y=2, coordinate_z=3, coordinate_source='reconstructed_3d',
        coordinate_confidence=.7, cluster_id=None, metadata_json='{}')
    with patch('backend.evidence.graph.service.EvidenceGraphRepository.get_nodes', return_value=[node]), \
         patch('backend.evidence.graph.service.EvidenceGraphRepository.get_relationships', return_value=[]):
        result = EvidenceGraphService.serialize_graph(None, graph)
    assert result['nodes'][0]['detection_id'] == 'detection'
    assert result['nodes'][0]['coordinate_source'] == 'reconstructed_3d'
