"""Read-only COLMAP dense-stage diagnostics; reports are separate from case artifacts."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

from backend.reconstruction.intelligence import _read_ply_vertex_count


def depth_statistics(path):
    """Read COLMAP's width&height&channels& little-endian float32 array."""
    with Path(path).open('rb') as stream:
        header = bytearray()
        while header.count(b'&') < 3:
            byte = stream.read(1)
            if not byte or len(header) >= 128:
                raise ValueError('Invalid COLMAP depth header')
            header.extend(byte)
        width, height, channels = map(int, header[:-1].split(b'&'))
        if min(width, height) <= 0 or channels != 1:
            raise ValueError('Expected a single-channel positive-size depth map')
        count = width * height
        remaining = Path(path).stat().st_size - stream.tell()
        if remaining != count * 4:
            raise ValueError('Truncated or inconsistent COLMAP depth array')
        values = np.fromfile(stream, dtype='<f4', count=count)
    valid = np.isfinite(values) & (values > 0)
    return {'pixels': count, 'valid_depth_pixels': int(valid.sum()),
            'valid_fraction': float(valid.mean()), 'width': width, 'height': height}


def sha256(path):
    digest = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(block)
    return digest.hexdigest()


def analyze(workspace, experimental_cloud=None):
    workspace = Path(workspace).resolve()
    maps = []
    totals = {}
    for path in sorted((workspace / 'stereo' / 'depth_maps').glob('*.bin')):
        kind = path.name.rsplit('.', 2)[-2]
        stats = depth_statistics(path)
        maps.append({'file': path.name, 'kind': kind, **stats})
        total = totals.setdefault(kind, {'pixels': 0, 'valid_depth_pixels': 0})
        for key in total:
            total[key] += stats[key]
    for total in totals.values():
        total['valid_fraction'] = total['valid_depth_pixels'] / max(total['pixels'], 1)
    clouds = []
    for label, path in [('case_artifact', workspace / 'fused.ply'),
                        ('experimental_not_promoted', experimental_cloud)]:
        if path and Path(path).is_file():
            path = Path(path).resolve()
            clouds.append({'role': label, 'path': str(path), 'points': _read_ply_vertex_count(path),
                           'bytes': path.stat().st_size, 'sha256': sha256(path)})
    return {'workspace': str(workspace), 'depth_maps': maps, 'totals': totals, 'clouds': clouds,
            'limitations': ['Depth pixels are not independent reconstructed objects or scene coverage.',
                           'More fused points do not establish better accuracy.',
                           'Experimental clouds are not installed into case assets.',
                           'Sparse camera accuracy does not establish dense surface accuracy.']}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--workspace', required=True)
    parser.add_argument('--experimental-cloud')
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    output = Path(args.output).resolve()
    workspace = Path(args.workspace).resolve()
    if output == workspace or workspace in output.parents:
        parser.error('Report output must be outside the read-only COLMAP workspace')
    report = analyze(workspace, args.experimental_cloud)
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open('x', encoding='utf-8') as stream:
        json.dump(report, stream, indent=2)
    print(json.dumps({'totals': report['totals'], 'clouds': report['clouds']}, indent=2))
