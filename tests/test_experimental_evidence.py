import json
from types import SimpleNamespace

from backend.reconstruction import experimental_evidence as module
from backend.evidence.graph.registration import EvidenceCoordinate


def seed(tmp_path, monkeypatch):
    photos=tmp_path/'photos';photos.mkdir()
    source=tmp_path/'original.png';source.write_bytes(b'unchanged source')
    (photos/'photo-01.png').write_bytes(source.read_bytes())
    (tmp_path/'import-receipt.json').write_text(json.dumps({'case_id':'source-case'}))
    image=SimpleNamespace(id='image-id',file_name='photo-01.png',file_path=str(source))
    detection=SimpleNamespace(id='detection-id',image_id='image-id',object_name='Knife',source_class='Knife',
        confidence=.664,bbox='[1,2,30,40]',entity_id=None)
    monkeypatch.setattr(module.CaseRepository,'get_images',lambda *args:[image])
    monkeypatch.setattr(module.CaseRepository,'get_detections',lambda *args:[detection])
    return detection


def test_photo_only_observation_preserves_provenance(tmp_path,monkeypatch):
    original=seed(tmp_path,monkeypatch)
    monkeypatch.setattr(module,'associate_detections_in_sparse_model',lambda *args:{
        'detection-id':EvidenceCoordinate(15.5,21,None,'image_plane_fallback',0,1)})
    evidence,warnings=module.experimental_observations(None,tmp_path,None)
    assert not warnings
    item=evidence[0]
    assert item['position'] is None
    assert item['registration_support']==1
    assert item['coordinate_source']=='image_plane_fallback'
    assert item['source_case_id']=='source-case'
    assert item['source_image_id']=='image-id'
    assert item['image_id']=='photo-01.png'
    assert item['confidence']==original.confidence==.664
    assert original.bbox=='[1,2,30,40]'


def test_mismatched_source_cannot_inherit_detection(tmp_path,monkeypatch):
    seed(tmp_path,monkeypatch)
    (tmp_path/'photos/photo-01.png').write_bytes(b'different image')
    evidence,warnings=module.experimental_observations(None,tmp_path,None)
    assert evidence==[]
    assert 'image identity' in warnings[0]


def test_new_frame_coordinate_does_not_modify_original_record(tmp_path,monkeypatch):
    original=seed(tmp_path,monkeypatch)
    before=vars(original).copy()
    monkeypatch.setattr(module,'associate_detections_in_sparse_model',lambda *args:{
        'detection-id':EvidenceCoordinate(1,2,3,'reconstructed_3d',.8,3)})
    item=module.experimental_observations(None,tmp_path,None)[0][0]
    assert item['position']==[1,2,3]
    assert item['coordinate_frame']=='calibrated_colmap_experiment'
    assert vars(original)==before
