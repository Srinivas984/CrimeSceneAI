import math
from types import SimpleNamespace

import pytest

from backend.reconstruction.scene import camera_pose, rotation_matrix, answer_scene_question


def test_camera_registration_world_to_camera_inverse():
    pose = camera_pose([1,0,0,0],[1,2,3])
    assert pose["position"] == [-1,-2,-3]
    assert pose["forward"] == [0,0,1]
    assert pose["up"] == [0,-1,0]
    q = [math.sqrt(.5),0,math.sqrt(.5),0]
    r = rotation_matrix(q)
    pose = camera_pose(q,[2,1,3])
    for i in range(3):
        assert sum(r[i][j]*pose["position"][j] for j in range(3))+[2,1,3][i] == pytest.approx(0)


def test_invalid_camera_pose_rejected():
    with pytest.raises(ValueError):
        camera_pose([0,0,0,0],[0,0,0])


def test_scene_api_authentication_and_missing_case(client):
    assert client.get('/api/cases/missing/scene').status_code == 404
    client.headers.pop('Authorization')
    assert client.get('/api/cases/missing/scene').status_code == 401
    assert client.get('/api/cases/missing/scene/mesh').status_code == 401
    assert client.get('/api/demo/scene').status_code == 401


@pytest.mark.parametrize('image_count',[0,1,2,5])
def test_incomplete_scene_never_invents_geometry(client,create_case,image_count):
    case = create_case(image_count=image_count)
    response = client.get(f'/api/cases/{case.id}/scene')
    assert response.status_code == 200
    data = response.json()
    assert data['geometry']['mesh_url'] is None
    assert data['metric_scale'] is None
    assert data['quality']['scene_coverage'] is None
    assert data['quality']['positional_error'] is None
    assert data['evidence'] == []
    assert data['trajectories'] == []


def test_scene_preserves_source_and_uses_only_registered_positions(client,create_case):
    from sqlmodel import Session
    from backend.database.engine import engine
    from backend.models.image import Image
    from backend.models.detection import Detection
    from backend.models.evidence_graph import EvidenceGraph, EvidenceGraphNode
    case = create_case(status='COMPLETED')
    with Session(engine) as session:
        image=Image(case_id=case.id,file_name='view.png',file_path='view.png',file_type='image/png',file_size=10)
        session.add(image);session.flush()
        graph=EvidenceGraph(case_id=case.id);session.add(graph);session.flush()
        for i,source in enumerate(['reconstructed_3d','image_plane_fallback']):
            d=Detection(case_id=case.id,image_id=image.id,object_name='Hammer',source_class='Hammer',confidence=.85,bbox='[2,3,8,9]')
            session.add(d);session.flush()
            session.add(EvidenceGraphNode(graph_id=graph.id,detection_id=d.id,evidence_class='Hammer',original_detector_class='Hammer',confidence=.85,coordinate_source=source,coordinate_x=1,coordinate_y=2,coordinate_z=3,coordinate_confidence=.75))
        session.commit()
    first=client.get(f'/api/cases/{case.id}/scene').json()
    second=client.get(f'/api/cases/{case.id}/scene').json()
    assert first==second
    assert len(first['evidence'])==2
    assert sum(e['position'] is not None for e in first['evidence'])==1
    assert all(e['bbox']==[2,3,8,9] and e['entity_id'] is None for e in first['evidence'])
    assert first['images'][0]['url'].startswith('/api/assets/')


def test_assistant_refuses_unmeasured_metric_and_causal_claims():
    scene={'evidence':[],'cameras':[]}
    assert 'require' in answer_scene_question(scene,'distance in metres')['answer']
    assert 'does not establish' in answer_scene_question(scene,'who killed the person')['answer']


def test_reference_assistant_does_not_invent_model_confidence():
    scene={'cameras':[], 'evidence':[{'id':'truth-1','label':'T001','class':'Knife',
        'category':'Weapons','confidence':None,'position':[1,2,3]}]}
    answer=answer_scene_question(scene,'What weapons are recorded?')
    assert 'not a prediction' in answer['answer']
    assert answer['evidence_ids']==['truth-1']


def test_surface_requires_sufficient_points(tmp_path,monkeypatch):
    from backend.reconstruction import scene_geometry
    monkeypatch.setattr(scene_geometry,'RAW_DIRECTORY',tmp_path)
    with pytest.raises(ValueError,match='1000'):
        scene_geometry.build_surface('case')
    with pytest.raises(ValueError,match='Invalid'):
        scene_geometry.build_surface('../../outside')


def test_empty_evidence_skips_reasoning_without_bypassing_safety(create_case,monkeypatch):
    from sqlmodel import Session,select
    from backend.database.engine import engine
    from backend.jobs.service import create_job
    from backend.jobs.worker import run_optional_investigation,InvestigationService
    from backend.models.job import JobStage
    case=create_case()
    monkeypatch.setattr(InvestigationService,'investigate',lambda *args:pytest.fail('Must not fabricate a briefing for an empty graph'))
    with Session(engine) as session:
        job=create_job(session,case.id)
        run_optional_investigation(session,job,case.id)
        stage=session.exec(select(JobStage).where(JobStage.job_id==job.id,JobStage.name=='AI_INVESTIGATION')).first()
        assert stage.status=='SKIPPED'
        assert 'no confirmed' in stage.error
        assert stage.completed_at is not None
