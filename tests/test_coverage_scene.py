from backend.api import coverage_scene as module


def test_coverage_assets_require_auth_and_remain_read_only(client, tmp_path, monkeypatch):
    monkeypatch.setattr(module, 'SURFACE', tmp_path)
    cloud = tmp_path / 'geometric-2.ply'
    cloud.write_bytes(b'ply\n')
    assert client.get('/api/demo/coverage/cloud').content == b'ply\n'
    assert client.get('/api/demo/coverage/mesh').status_code == 404
    client.headers.pop('Authorization')
    assert client.get('/api/demo/coverage/cloud').status_code == 401
    assert client.get('/api/demo/coverage/scene').status_code == 401
    assert cloud.read_bytes() == b'ply\n'
