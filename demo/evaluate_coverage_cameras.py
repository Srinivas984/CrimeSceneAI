"""Evaluate recovered cameras; reference poses are never supplied to COLMAP."""
import argparse
import json
import struct
from pathlib import Path

import numpy as np

from backend.reconstruction.scene import read_scene_cameras
from backend.reconstruction.spatial_analysis import similarity, transform_points


def observation_support(path):
    """Count actual point associations; no truth-based acceptance decisions."""
    rows = []
    with Path(path).open('rb') as stream:
        count = struct.unpack('<Q', stream.read(8))[0]
        for _ in range(count):
            stream.read(64)  # image ID, quaternion, translation, camera ID
            name = bytearray()
            while True:
                byte = stream.read(1)
                if not byte:
                    raise ValueError('Truncated image name')
                if byte == b'\0':
                    break
                name.extend(byte)
            n = struct.unpack('<Q', stream.read(8))[0]
            points = [struct.unpack('<ddq', stream.read(24)) for _ in range(n)]
            associated = [p for p in points if p[2] >= 0]
            rows.append({'name': name.decode(), 'associated_points': len(associated),
                         'keypoints': n})
    return sorted(rows, key=lambda row: row['associated_points'])


def compare(cameras, original, additional):
    by_name = {camera['name']: camera['position'] for camera in cameras}
    original_names = sorted(set(by_name) & set(original))
    if len(original_names) < 6:
        raise ValueError('At least six original cameras required for split alignment evaluation')
    fit = original_names[::2]
    transform = similarity([by_name[n] for n in fit], [original[n] for n in fit])

    def errors(reference, names):
        if not names:
            return {'count': 0, 'rmse_cm': None, 'maximum_cm': None}
        distances = np.linalg.norm(transform_points([by_name[n] for n in names], transform)
                                   - np.array([reference[n] for n in names]), axis=1) * 100
        return {'count': len(names), 'rmse_cm': float(np.sqrt(np.mean(distances ** 2))),
                'maximum_cm': float(max(distances)),
                'median_cm': float(np.median(distances)),
                'per_image': [{'name': name, 'error_cm': float(error)}
                              for name, error in sorted(zip(names, distances), key=lambda pair: -pair[1])]}

    return {'transform': transform, 'fit_original_cameras': len(fit),
            'held_out_original': errors(original, original_names[1::2]),
            'additional_views': errors(additional, sorted(set(by_name) & set(additional))),
            'missing_additional': sorted(set(additional) - set(by_name)),
            'notice': 'Synthetic camera-centre evaluation only; known intrinsics. '
                      'Repeated yaw views share centres, so are not independent position samples. '
                      'No surface or evidence-object accuracy is established.'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--sparse', required=True)
    parser.add_argument('--truth', required=True)
    parser.add_argument('--coverage', required=True)
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    output = Path(args.output)
    if output.exists():
        raise ValueError('Use a new report path')
    truth = json.loads(Path(args.truth).read_text())
    coverage = json.loads(Path(args.coverage).read_text())
    if coverage['status'] != 'COMPLETE':
        raise ValueError('Coverage rendering is incomplete')
    original = {c['name']: c['position'] for c in truth['cameras']}
    additional = {}
    for image in coverage['images']:
        m = image['camera_to_world_blender']
        # Same Blender Z-up -> glTF Y-up convention as build_showcase_room.point.
        additional[image['file']] = [m[0][3], m[2][3], -m[1][3]]
    cameras, _ = read_scene_cameras(Path(args.sparse), [])
    report = compare(cameras, original, additional)
    report['observation_support'] = observation_support(Path(args.sparse) / 'images.bin')
    with output.open('x') as stream:
        json.dump(report, stream, indent=2)


if __name__ == '__main__':
    main()
