import hashlib
import json

import pytest

from demo.prepare_coverage_inputs import prepare


def fixture_inputs(tmp_path):
    original = tmp_path / 'original'
    coverage = tmp_path / 'coverage'
    (original / 'photos').mkdir(parents=True)
    coverage.mkdir()
    calibration = {'model': 'PINHOLE', 'fx': 1120, 'fy': 1120, 'cx': 720, 'cy': 540,
                   'width': 1440, 'height': 1080}
    (original / 'truth.json').write_text(json.dumps({'intrinsics': calibration,
                                                    'cameras': [{'name': 'original.png'}]}))
    (original / 'photos' / 'original.png').write_bytes(b'original-preserved')
    (coverage / 'coverage.png').write_bytes(b'coverage')
    report = {'status': 'COMPLETE', 'preview_only': False, 'expected_images': 1,
              'images': [{'file': 'coverage.png', 'intrinsics': calibration,
                          'sha256': hashlib.sha256(b'coverage').hexdigest(),
                          'camera_to_world_blender': 'must-not-export'}]}
    (coverage / 'render.json').write_text(json.dumps(report))
    return original, coverage, report


def test_inputs_preserve_sources_and_exclude_truth_poses(tmp_path):
    original, coverage, _ = fixture_inputs(tmp_path)
    result = prepare(original, coverage, tmp_path / 'out')
    assert len(result['source_sha256']) == 2
    assert 'must-not-export' not in json.dumps(result)
    assert (original / 'photos' / 'original.png').read_bytes() == b'original-preserved'
    with pytest.raises(FileExistsError):
        prepare(original, coverage, tmp_path / 'out')


@pytest.mark.parametrize('change', ['preview', 'incomplete', 'hash', 'intrinsics'])
def test_invalid_coverage_rejected_before_output(tmp_path, change):
    original, coverage, report = fixture_inputs(tmp_path)
    if change == 'preview':
        report['preview_only'] = True
    elif change == 'incomplete':
        report['expected_images'] = 2
    elif change == 'hash':
        report['images'][0]['sha256'] = 'bad'
    else:
        report['images'][0]['intrinsics']['fx'] = 500
    (coverage / 'render.json').write_text(json.dumps(report))
    with pytest.raises(ValueError):
        prepare(original, coverage, tmp_path / 'out')
    assert not (tmp_path / 'out').exists()
