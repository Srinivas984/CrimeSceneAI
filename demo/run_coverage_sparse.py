"""Wait for a bounded render, then test registration without dense disk usage."""
import argparse
import json
import struct
import subprocess
import sys
import time
from pathlib import Path

from backend.config.settings import get_colmap_executable
from demo.prepare_coverage_inputs import prepare
from demo.run_calibrated_reconstruction import commands


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--original', required=True)
    parser.add_argument('--coverage', required=True)
    parser.add_argument('--output', required=True)
    parser.add_argument('--wait-seconds', type=int, default=2400)
    args = parser.parse_args()
    output = Path(args.output).resolve()
    if output.exists():
        raise ValueError('Preserve existing output; choose a new directory')
    deadline = time.monotonic() + args.wait_seconds
    manifest_path = Path(args.coverage) / 'render.json'
    while True:
        try:
            rendered = json.loads(manifest_path.read_text())
        except (FileNotFoundError, json.JSONDecodeError):
            rendered = {}
        if rendered.get('status') == 'COMPLETE':
            break
        if time.monotonic() >= deadline:
            raise TimeoutError('Render did not complete; no reconstruction started')
        time.sleep(15)
    inputs = prepare(args.original, args.coverage, output)
    reconstruction = output / 'reconstruction'
    (reconstruction / 'sparse').mkdir(parents=True)
    intrinsics = [inputs['intrinsics'][key] for key in ('fx', 'fy', 'cx', 'cy')]
    steps, _ = commands(get_colmap_executable(), output / 'photos', reconstruction, intrinsics)
    report = {'status': 'RUNNING', 'input_images': len(inputs['source_sha256']),
              'notice': 'Sparse-only synthetic coverage test; known intrinsics, no supplied truth poses.',
              'commands': []}
    def save():
        (output / 'registration.json').write_text(json.dumps(report, indent=2))
    try:
        for command in steps:
            report['commands'].append(command)
            save()
            with (reconstruction / (command[1] + '.log')).open('w') as log:
                subprocess.run(command, stdout=log, stderr=subprocess.STDOUT, check=True, timeout=1800)
        models = []
        for path in sorted((reconstruction / 'sparse').glob('*/images.bin')):
            with path.open('rb') as stream:
                count = struct.unpack('<Q', stream.read(8))[0]
            models.append({'model': str(path.parent), 'registered_images': count})
        report.update(status='COMPLETE' if models else 'NO_MODEL', models=models)
        save()
    except Exception as error:
        report.update(status='FAILED', error=str(error))
        save()
        raise


if __name__ == '__main__':
    main()
