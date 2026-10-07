import numpy as np
import pytest
import json
from demo.benchmark_reconstruction import fit_similarity


def test_alignment_recovers_known_similarity_without_changing_source():
    source=np.array([[0,0,0],[1,0,0],[0,1,0],[1,1,1]],dtype=float)
    original=source.copy()
    rotation=np.array([[0,-1,0],[1,0,0],[0,0,1]])
    target=2*(source@rotation.T)+[3,4,5]
    scale,r,t=fit_similarity(source,target)
    assert scale==pytest.approx(2)
    assert np.allclose(scale*(source@r.T)+t,target)
    assert np.array_equal(source,original)


def test_alignment_rejects_single_two_and_collinear_views():
    for points in ([[0,0,0]],[[0,0,0],[1,0,0]],[[0,0,0],[1,0,0],[2,0,0]]):
        with pytest.raises(ValueError):fit_similarity(points,points)


def test_camera_split_is_stable_when_colmap_ids_change(tmp_path, monkeypatch):
    from demo import benchmark_reconstruction as module
    positions = [[0,0,0],[1,0,0],[0,1,0],[1,1,1],[2,1,0],[1,2,1]]
    cameras = [{'name': f'photo-{i:02}.png', 'position': point} for i,point in enumerate(positions)]
    truth = tmp_path/'truth.json'
    truth.write_text(json.dumps({'cameras': cameras}), encoding='utf-8')
    monkeypatch.setattr(module, 'read_scene_cameras', lambda *args: (cameras, []))
    first = module.benchmark(None, truth, tmp_path)
    monkeypatch.setattr(module, 'read_scene_cameras', lambda *args: (list(reversed(cameras)), []))
    second = module.benchmark(None, truth, tmp_path)
    assert first['camera_alignment'] == second['camera_alignment']
