"""Create a derived sparse model excluding weak cameras; preserve input model."""
import argparse
import hashlib
import json
import subprocess
from pathlib import Path

from backend.config.settings import get_colmap_executable
from demo.evaluate_coverage_cameras import observation_support

# Experimental camera-quality screen, not the evidence registration threshold.
# Thirty point associations reject extremely weak pose support; not calibrated.
MIN_CAMERA_ASSOCIATIONS = 30


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--sparse', required=True)
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    sparse, output = Path(args.sparse).resolve(), Path(args.output).resolve()
    source_hashes = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sparse.glob('*.bin')}
    rows = observation_support(sparse / 'images.bin')
    excluded = [r for r in rows if r['associated_points'] < MIN_CAMERA_ASSOCIATIONS]
    output.mkdir(parents=True, exist_ok=False)
    model = output / 'sparse'
    model.mkdir()
    names = output / 'excluded.txt'
    names.write_text(''.join(r['name'] + '\n' for r in excluded))
    command = [get_colmap_executable(), 'image_deleter', '--input_path', str(sparse),
               '--output_path', str(model), '--image_names_path', str(names)]
    report = {'status': 'RUNNING', 'minimum_associations': MIN_CAMERA_ASSOCIATIONS,
              'excluded': excluded, 'source_sha256': source_hashes, 'command': command,
              'notice': 'Experimental pose-support filter, not truth-error filtering. '
                        'No original files or application records modified. '
                        'The two-observation evidence registration threshold is unchanged.'}
    try:
        with (output / 'filter.log').open('w') as log:
            subprocess.run(command, check=True, stdout=log, stderr=subprocess.STDOUT)
        if any(hashlib.sha256((sparse / name).read_bytes()).hexdigest() != digest
               for name, digest in source_hashes.items()):
            raise ValueError('Source sparse model changed')
        report['status'] = 'COMPLETE'
    except Exception as error:
        report.update(status='FAILED', error=str(error))
        raise
    finally:
        (output / 'filter.json').write_text(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
