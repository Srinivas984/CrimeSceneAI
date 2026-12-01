"""Fuse existing camera/depth observations into isolated comparison candidates."""
import argparse
import json
import subprocess
import time
from pathlib import Path
from backend.config.settings import get_colmap_executable
from demo.analyze_dense_reconstruction import sha256


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--workspace', required=True)
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    workspace, output = Path(args.workspace).resolve(), Path(args.output).resolve()
    if not (workspace / 'fused.ply').is_file():
        raise ValueError('Expected an existing dense reconstruction')
    output.mkdir(parents=True, exist_ok=False)
    original_hash = sha256(workspace / 'fused.ply')
    report = {'status': 'RUNNING', 'source': str(workspace),
              'source_cloud_sha256': original_hash, 'candidates': [],
              'notice': 'Depth fusion experiment. Known synthetic intrinsics; recovered camera poses. No authored geometry supplied. Evidence registration threshold unchanged.'}
    def save():
        (output / 'pipeline.json').write_text(json.dumps(report, indent=2))
    save()
    for kind, minimum in [('geometric', 2), ('photometric', 3)]:
        name = f'{kind}-{minimum}'
        command = [get_colmap_executable(), 'stereo_fusion', '--workspace_path', str(workspace),
                   '--input_type', kind, '--StereoFusion.min_num_pixels', str(minimum),
                   '--StereoFusion.num_threads', '2', '--StereoFusion.cache_size', '2',
                   '--StereoFusion.use_cache', '1', '--output_path', str(output / f'{name}.ply')]
        entry = {'name': name, 'command': command, 'status': 'RUNNING'}
        report['candidates'].append(entry)
        save()
        start = time.monotonic()
        with (output / f'{name}.log').open('w') as log:
            result = subprocess.run(command, stdout=log, stderr=subprocess.STDOUT, timeout=3600)
        entry.update(exit_code=result.returncode, elapsed_seconds=time.monotonic()-start,
                     status='COMPLETE' if result.returncode == 0 else 'FAILED')
        save()
        if result.returncode:
            raise RuntimeError(f'{name} fusion failed; inspect saved log')
    if sha256(workspace / 'fused.ply') != original_hash:
        raise ValueError('Source cloud changed')
    report['status'] = 'COMPLETE'
    save()


if __name__ == '__main__':
    main()
