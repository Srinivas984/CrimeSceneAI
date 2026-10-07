import json
from backend.api import demo_scene


def test_only_source_case_offers_verified_reconstruction_views(client,create_case,tmp_path,monkeypatch):
    source=create_case();other=create_case()
    monkeypatch.setattr(demo_scene,'DEMO_DIRECTORY',tmp_path)
    (tmp_path/'import-receipt.json').write_text(json.dumps({'case_id':source.id}))
    (tmp_path/'ground-truth.glb').write_bytes(b'reference')
    (tmp_path/'analysis-a').mkdir()
    (tmp_path/'analysis-a/analysis.json').write_text('{}')
    monkeypatch.setattr(demo_scene,'_analysis_sources_match',lambda *args:True)
    views=client.get(f'/api/cases/{source.id}/scene').json()['available_views']
    assert len(views)==2
    assert views[0]['path']=='/cases/synthetic-calibrated/scene'
    assert 'source design' in views[1]['description']
    assert client.get(f'/api/cases/{other.id}/scene').json()['available_views']==[]
    monkeypatch.setattr(demo_scene,'_analysis_sources_match',lambda *args:False)
    views=client.get(f'/api/cases/{source.id}/scene').json()['available_views']
    assert [view['path'] for view in views]==['/cases/synthetic-lab/scene']
