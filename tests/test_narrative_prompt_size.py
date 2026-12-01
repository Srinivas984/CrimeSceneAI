import json
from backend.ai.narrative.prompt_builder import build_evidence_narrative_prompt


def test_large_graph_prompt_is_bounded_and_citations_stay_traceable():
    nodes = [{'id': str(i), 'evidence_class': ['Gun', 'Hammer', 'Knife'][i % 3],
        'confidence': .7, 'source_image': f'photo-{i}.png', 'coordinate_source': 'reconstructed_3d',
        'metadata': {}} for i in range(81)]
    relationships = [{'id': f'r{i}-{j}', 'relationship': 'CONNECTED_TO', 'source_node_id': str(i),
        'target_node_id': str(j), 'confidence': .7, 'same_image': False}
        for i in range(81) for j in range(i+1, 81)]
    graph = {'nodes': nodes, 'relationships': relationships}
    prompt = build_evidence_narrative_prompt(graph, [])
    facts = json.loads(prompt['user'])
    assert len(prompt['user']) + len(prompt['system']) < 14000
    assert {item['evidence_class'] for item in facts['evidence_observations']} == {'Gun', 'Hammer', 'Knife'}
    refs = {item['reference'] for item in facts['evidence_observations']}
    assert all(item['source_evidence'] in refs and item['target_evidence'] in refs for item in facts['relationships'])
    assert set(prompt['citation_map']) == refs | {item['reference'] for item in facts['relationships']}
    graph['nodes'][-1]['confidence'] = .8
    assert build_evidence_narrative_prompt(graph, [])['source_graph_hash'] != prompt['source_graph_hash']
