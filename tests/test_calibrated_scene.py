def test_calibrated_scene_requires_authentication(client):
    client.headers.pop('Authorization')
    for path in ('/api/demo/calibrated/scene', '/api/demo/calibrated/point-cloud', '/api/demo/calibrated/mesh', '/api/demo/calibrated/surface-scene', '/api/demo/calibrated/surface-preview'):
        assert client.get(path).status_code == 401


def test_surface_preview_rejects_stale_source(client, monkeypatch, tmp_path):
    import hashlib
    import json
    from backend.api import demo_scene
    monkeypatch.setattr(demo_scene, 'DEMO_DIRECTORY', tmp_path)
    directory = tmp_path/'diagnostics/surface-20260926'
    directory.mkdir(parents=True)
    sources = {}
    for relative in ('diagnostics/calibrated/dense/fused.ply', 'diagnostics/surface-20260926/room-display.ply'):
        file = tmp_path/relative
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_bytes(b'fixture')
        sources[relative] = hashlib.sha256(b'fixture').hexdigest()
    (directory/'provenance.json').write_text(json.dumps({'sources':sources}))
    assert client.get('/api/demo/calibrated/surface-preview').status_code == 200
    (tmp_path/'diagnostics/calibrated/dense/fused.ply').write_bytes(b'changed')
    assert client.get('/api/demo/calibrated/surface-preview').status_code == 404


def test_derived_alignment_requires_matching_artifact_hashes(tmp_path):
    import hashlib
    from backend.api.demo_scene import _analysis_sources_match
    source = tmp_path/'cloud.ply'
    source.write_bytes(b'original fixture')
    report = {'sources':{'cloud.ply':hashlib.sha256(source.read_bytes()).hexdigest()}}
    assert _analysis_sources_match(report, tmp_path)
    source.write_bytes(b'changed fixture')
    assert not _analysis_sources_match(report, tmp_path)
    assert not _analysis_sources_match({'sources':{}}, tmp_path)
    assert not _analysis_sources_match({'sources':{'../outside':'invalid'}}, tmp_path)


def test_missing_calibrated_artifact_is_unavailable(client, monkeypatch, tmp_path):
    from backend.api import demo_scene
    monkeypatch.setattr(demo_scene, 'DEMO_DIRECTORY', tmp_path)
    assert client.get('/api/demo/calibrated/scene').status_code == 404


def test_calibrated_manifest_does_not_use_authored_coordinates(client, monkeypatch, tmp_path):
    from backend.api import demo_scene
    monkeypatch.setattr(demo_scene, 'DEMO_DIRECTORY', tmp_path)
    # Deliberately unusable ground truth: this endpoint must not read it.
    (tmp_path/'truth.json').write_text('not JSON')
    dense=tmp_path/'diagnostics/calibrated/dense'
    dense.mkdir(parents=True)
    (dense/'fused.ply').write_bytes(b'fixture')
    model=tmp_path/'diagnostics/calibrated/sparse/0'
    model.mkdir(parents=True)
    (model/'images.bin').write_bytes(b'fixture')
    monkeypatch.setattr(demo_scene, '_read_ply_vertex_count', lambda path: 123)
    monkeypatch.setattr(demo_scene, 'read_scene_cameras', lambda *args: ([{
        'id':'1','name':'photo-01.png','position':[1,2,3],'forward':[0,0,1],'up':[0,-1,0]}], []))
    response=client.get('/api/demo/calibrated/scene')
    assert response.status_code == 200
    result=response.json()
    assert result['experimental'] is True
    assert result['provenance'] == 'photographic_reconstruction'
    assert result['metric_scale'] is None
    assert result['evidence'] == []
    assert result['cameras'][0]['position'] == [1,2,3]
    assert result['quality']['dense_points'] == 123
    assert result['geometry']['point_cloud_url'] == '/api/demo/calibrated/point-cloud'
    assert 'glb_url' not in result['geometry']
