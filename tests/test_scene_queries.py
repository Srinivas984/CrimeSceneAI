import pytest
from backend.reconstruction.scene import answer_scene_question


def fixture_scene():
    base={'coordinate_source':'reconstructed_3d','coordinate_confidence':.8,'class':'Knife','category':'Weapons','confidence':.9,'low_confidence':False}
    return {'metric_scale':1,'up_axis':'Y','cameras':[],'evidence':[
        dict(base,id='a',label='E-001',position=[0,0,0]),
        dict(base,id='b',label='E-002',position=[0,3,4]),
        dict(base,id='c',label='E-003',position=[0,0,1]) ]}


def test_calibrated_distance_and_height_return_citations_and_bounded_support():
    scene=fixture_scene()
    result=answer_scene_question(scene,'distance E-001 E-002')
    assert result['distance_metres']==5 and result['evidence_ids']==['a','b']
    assert result['status']=='ESTIMATED' and result['confidence']==.8
    assert answer_scene_question(scene,'height E-001 E-002')['distance_metres']==3
    scene['up_axis']=None
    assert answer_scene_question(scene,'height E-001 E-002')['status']=='UNKNOWN'


@pytest.mark.parametrize('scale',[None,0,-1,float('nan')])
def test_metric_query_refuses_uncalibrated_scale(scale):
    scene=fixture_scene();scene['metric_scale']=scale
    assert answer_scene_question(scene,'distance E-001 E-002')['status']=='UNKNOWN'


def test_radius_uses_observations_not_invented_victim_or_object_identity():
    scene=fixture_scene()
    result=answer_scene_question(scene,'within 2 m of E-001')
    assert result['evidence_ids']==['a','c']
    assert result['measurements'][0]['distance_metres']==1
    assert answer_scene_question(scene,'within 2 m of victim')['status']=='UNKNOWN'
    assert answer_scene_question(scene,'distance between knives')['status']=='UNKNOWN'
    scene['evidence'][1]['coordinate_source']='image_plane_fallback'
    assert answer_scene_question(scene,'distance E-001 E-002')['status']=='UNKNOWN'


def test_metric_intent_does_not_bypass_causal_refusal():
    answer=answer_scene_question(fixture_scene(),'who killed someone within 2 m of E-001?')
    assert 'does not establish causation' in answer['answer']
    assert answer['evidence_ids']==[]
