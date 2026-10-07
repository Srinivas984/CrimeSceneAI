from backend.reconstruction.scene_structure import add_scene_structure


def test_scene_hierarchy_preserves_inputs_and_does_not_invent_surfaces():
    observation={'id':'d1','label':'E-001','class':'Knife','status':'UNKNOWN','position':None,'coordinate_source':'image_plane_fallback'}
    source={'evidence':[observation],'cameras':[],'geometry':{'point_cloud_url':'/api/cloud'},'relationships':[{'type':'LEFT_OF'}]}
    result=add_scene_structure(source)
    assert 'scene_graph' not in source
    assert result['evidence']==source['evidence'] and result['relationships']==source['relationships']
    graph=result['scene_graph']
    assert all(edge['type']=='CONTAINS_RECORDS' for edge in graph['edges'])
    assert all(gap['status']=='UNKNOWN' and gap['confidence']==0 for gap in graph['gaps'])
    assert not any(node['kind'] in ('wall','room','door','window','floor') for node in graph['nodes'])
    assert next(node for node in graph['nodes'] if node['id']=='observation:d1')['confidence']==0
    assert all(0<=node['confidence']<=1 for node in graph['nodes'])
    assert add_scene_structure(source)==result
