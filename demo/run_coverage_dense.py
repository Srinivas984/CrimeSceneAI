"""Isolated dense reconstruction; no promotion to application case artifacts."""
import argparse
import json
import shutil
import subprocess
from pathlib import Path

from backend.config.settings import get_colmap_executable


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--images', required=True)
    parser.add_argument('--sparse', required=True)
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    images, sparse, output = map(lambda p: Path(p).resolve(), (args.images, args.sparse, args.output))
    if not images.is_dir() or not (sparse / 'images.bin').is_file():
        raise ValueError('Missing source images or sparse model')
    output.mkdir(parents=True, exist_ok=False)
    workspace = output / 'dense'
    colmap = get_colmap_executable()
    commands = [
        [colmap, 'image_undistorter', '--image_path', str(images), '--input_path', str(sparse), '--output_path', str(workspace)],
        [colmap, 'patch_match_stereo', '--workspace_path', str(workspace),
         '--PatchMatchStereo.geom_consistency', '1', '--PatchMatchStereo.filter', '1',
         '--PatchMatchStereo.cache_size', '4', '--PatchMatchStereo.num_threads', '2'],
        [colmap, 'stereo_fusion', '--workspace_path', str(workspace), '--input_type', 'geometric',
         '--StereoFusion.num_threads', '2', '--output_path', str(workspace / 'fused.ply')],
    ]
    report = {'status': 'RUNNING', 'commands': [],
              'notice': 'Experimental recovered geometry from synthetic photographs with known intrinsics. '
                        'No authored mesh or poses supplied; no application case changes.'}
    def save():
        (output / 'pipeline.json').write_text(json.dumps(report, indent=2))
    try:
        for command in commands:
            if shutil.disk_usage(output).free < 15 * 1024 ** 3:
                raise RuntimeError('Less than 15 GiB free; refusing next dense stage')
            report.update(stage=command[1])
            report['commands'].append(command)
            save()
            with (output / (command[1] + '.log')).open('w') as log:
                subprocess.run(command, check=True, stdout=log, stderr=subprocess.STDOUT, timeout=14400)
        report['status'] = 'COMPLETE'
        save()
    except Exception as error:
        report.update(status='FAILED', error=str(error))
        save()
        raise


if __name__ == '__main__':
    main()
