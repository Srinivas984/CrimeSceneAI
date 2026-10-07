import pytest
import struct

from demo.evaluate_coverage_cameras import compare, observation_support


def test_camera_accuracy_evaluates_additional_without_fitting_them():
    original = {str(i): p for i, p in enumerate([
        [0, 0, 0], [1, 0, 0], [0, 1, 0], [1, 1, 0], [0, 0, 1], [1, 0, 1]])}
    cameras = [{'name': name, 'position': p} for name, p in original.items()]
    cameras.append({'name': 'extra', 'position': [2, 0, 0]})
    result = compare(cameras, original, {'extra': [3, 0, 0], 'missing': [0, 0, 0]})
    assert result['held_out_original']['rmse_cm'] == pytest.approx(0, abs=1e-8)
    assert result['additional_views']['rmse_cm'] == pytest.approx(100)
    assert result['missing_additional'] == ['missing']


def test_insufficient_original_alignment_support_is_rejected():
    with pytest.raises(ValueError, match='six original'):
        compare([], {}, {})


def test_observation_support_counts_only_associated_points(tmp_path):
    path = tmp_path / 'images.bin'
    path.write_bytes(struct.pack('<Q', 1) + bytes(64) + b'view.png\0'
                     + struct.pack('<Q', 2) + struct.pack('<ddq', 1, 2, -1)
                     + struct.pack('<ddq', 3, 4, 12))
    assert observation_support(path) == [{'name': 'view.png', 'associated_points': 1, 'keypoints': 2}]


def test_observation_support_rejects_truncated_name(tmp_path):
    path = tmp_path / 'images.bin'
    path.write_bytes(struct.pack('<Q', 1) + bytes(64) + b'unterminated')
    with pytest.raises(ValueError, match='Truncated'):
        observation_support(path)
