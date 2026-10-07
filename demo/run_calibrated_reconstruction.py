"""Isolated COLMAP experiment with independently supplied camera intrinsics.

Never use guessed calibration for a real case. No camera poses or object positions
are supplied, and no application database or existing reconstruction is modified.
"""
import argparse
import json
import math
import struct
import subprocess
from pathlib import Path

from backend.config.settings import get_colmap_executable


def commands(colmap, images, output, intrinsics):
    database, sparse, dense = output/'database.db', output/'sparse', output/'dense'
    return [
        [colmap, 'feature_extractor', '--database_path', str(database), '--image_path', str(images),
         '--ImageReader.single_camera', '1', '--ImageReader.camera_model', 'PINHOLE',
         '--ImageReader.camera_params', ','.join(map(str, intrinsics))],
        [colmap, 'exhaustive_matcher', '--database_path', str(database)],
        [colmap, 'mapper', '--database_path', str(database), '--image_path', str(images),
         '--output_path', str(sparse), '--Mapper.ba_refine_focal_length', '0',
         '--Mapper.ba_refine_extra_params', '0', '--Mapper.num_threads', '4'],
    ], dense


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--images', required=True)
    parser.add_argument('--output', required=True)
    parser.add_argument('--intrinsics', type=float, nargs=4, metavar=('FX','FY','CX','CY'), required=True)
    args = parser.parse_args()
    images, output = Path(args.images).resolve(), Path(args.output).resolve()
    if not images.is_dir() or output.exists() or images == output or images in output.parents:
        parser.error('Use an existing input image directory and a NEW separate output directory')
    if not all(math.isfinite(v) for v in args.intrinsics) or min(args.intrinsics[:2]) <= 0:
        parser.error('Intrinsics must be finite with positive focal lengths')
    colmap = get_colmap_executable()
    output.mkdir(parents=True)
    (output/'sparse').mkdir(); (output/'dense').mkdir()
    steps, dense = commands(colmap, images, output, args.intrinsics)
    manifest = {'images': str(images), 'intrinsics': args.intrinsics,
                'notice': 'Supplied calibration experiment; no truth poses or objects used.', 'commands': []}

    def run(command):
        manifest['commands'].append(command)
        (output/'experiment.json').write_text(json.dumps(manifest, indent=2), encoding='utf-8')
        with (output/(command[1]+'.log')).open('w', encoding='utf-8') as log:
            subprocess.run(command, stdout=log, stderr=subprocess.STDOUT, check=True, timeout=1800)
        print('Completed:', command[1], flush=True)

    for command in steps:
        run(command)
    models = list((output/'sparse').glob('*/images.bin'))
    if not models:
        raise RuntimeError('No recovered camera model')
    def count(path):
        with path.open('rb') as stream:
            return struct.unpack('<Q', stream.read(8))[0]
    model = max(models, key=count).parent
    for command in [
        [colmap, 'image_undistorter', '--image_path', str(images), '--input_path', str(model), '--output_path', str(dense)],
        [colmap, 'patch_match_stereo', '--workspace_path', str(dense), '--PatchMatchStereo.geom_consistency', '1', '--PatchMatchStereo.filter', '1'],
        [colmap, 'stereo_fusion', '--workspace_path', str(dense), '--input_type', 'geometric', '--StereoFusion.num_threads', '4', '--output_path', str(dense/'fused.ply')],
    ]:
        run(command)


if __name__ == '__main__':
    main()
