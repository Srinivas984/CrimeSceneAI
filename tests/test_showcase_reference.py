import json

from backend.api import demo_scene


def prepare(tmp_path, monkeypatch, case_id='source'):
    monkeypatch.setattr(demo_scene, 'SHOWCASE_DIRECTORY', tmp_path)
    (tmp_path / 'authored-reference.glb').write_bytes(b'reference-only')
    (tmp_path / 'case-receipt.json').write_text(json.dumps({'case_id': case_id}))
    (tmp_path / 'truth.json').write_text(json.dumps({'notice': 'Synthetic reference',
        'objects': [{'id': 'hammer', 'class': 'Hammer', 'category': 'Weapons', 'position': [0, 0, 0]}],
        'cameras': []}))


def test_reference_discloses_authorship_and_not_detector_confidence(client, tmp_path, monkeypatch):
    prepare(tmp_path, monkeypatch)
    result = client.get('/api/demo/showcase/scene')
    assert result.status_code == 200
    scene = result.json()
    assert scene['provenance'] == 'synthetic_ground_truth'
    assert scene['evidence'][0]['label'] == 'T001'
    assert scene['evidence'][0]['confidence'] is None
    assert 'not a successful photo reconstruction' in ' '.join(scene['warnings'])
    assert client.get(scene['geometry']['glb_url']).content == b'reference-only'


def test_reference_link_only_appears_on_source_case(client, create_case, tmp_path, monkeypatch):
    source, other = create_case(), create_case()
    prepare(tmp_path, monkeypatch, source.id)
    source_views = client.get(f'/api/cases/{source.id}/scene').json()['available_views']
    assert any(v['path'] == '/cases/showcase-reference/scene' for v in source_views)
    assert not client.get(f'/api/cases/{other.id}/scene').json()['available_views']


def test_reference_requires_authentication(client, tmp_path, monkeypatch):
    prepare(tmp_path, monkeypatch)
    client.headers.pop('Authorization')
    assert client.get('/api/demo/showcase/scene').status_code == 401
    assert client.get('/api/demo/showcase/reference.glb').status_code == 401
