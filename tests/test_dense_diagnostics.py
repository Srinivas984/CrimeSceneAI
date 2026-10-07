import numpy as np
import pytest

from demo.analyze_dense_reconstruction import analyze, depth_statistics


def test_depth_statistics_excludes_invalid_values(tmp_path):
    path = tmp_path / 'map.bin'
    path.write_bytes(b'3&2&1&' + np.array([1, 2, 0, -1, np.nan, np.inf], dtype='<f4').tobytes())
    result = depth_statistics(path)
    assert result['pixels'] == 6
    assert result['valid_depth_pixels'] == 2
    assert result['valid_fraction'] == pytest.approx(1 / 3)


@pytest.mark.parametrize('payload', [b'', b'bad', b'3&2&1&', b'0&2&1&', b'3&2&3&'])
def test_malformed_depth_is_rejected(tmp_path, payload):
    path = tmp_path / 'map.bin'
    path.write_bytes(payload)
    with pytest.raises(ValueError):
        depth_statistics(path)


def test_missing_artifacts_are_not_invented(tmp_path):
    result = analyze(tmp_path)
    assert result['clouds'] == []
    assert result['depth_maps'] == []
