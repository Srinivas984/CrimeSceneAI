from fastapi import HTTPException
import pytest
from backend.api import assets


def test_dense_cloud_uses_preserved_case_copy(tmp_path, monkeypatch):
    monkeypatch.setattr(assets, 'POINT_CLOUD_DIRECTORY', tmp_path / 'public')
    monkeypatch.setattr(assets, 'RAW_DIRECTORY', tmp_path / 'raw')
    cloud = tmp_path / 'raw/case/dense/fused.ply'
    cloud.parent.mkdir(parents=True)
    cloud.write_bytes(b'ply\n')
    assert assets.point_cloud('case', None).path == cloud.resolve()
    with pytest.raises(HTTPException):
        assets.point_cloud('missing', None)


def test_published_cloud_still_has_priority(tmp_path, monkeypatch):
    monkeypatch.setattr(assets, 'POINT_CLOUD_DIRECTORY', tmp_path)
    cloud = tmp_path / 'case/fused.ply'
    cloud.parent.mkdir()
    cloud.write_bytes(b'ply\n')
    assert assets.point_cloud('case', None).path == cloud.resolve()
