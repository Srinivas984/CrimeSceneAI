"""Run the isolated scale-recovery candidate and both frozen showcase evaluations."""
import argparse
import hashlib
import json
import subprocess
import sys
import time
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--name', required=True)
    parser.add_argument('--epochs', type=int, default=10)
    args = parser.parse_args()
    if not args.name.replace('-', '').replace('_', '').isalnum():
        raise ValueError('Name must contain letters, numbers, hyphens or underscores')
    root = Path(__file__).resolve().parents[1]
    output = root/'training/experiments'/args.name
    output.mkdir(parents=True, exist_ok=False)
    dataset = root/'training/datasets'/args.name
    run = root/'training/runs'/args.name
    production = root/'models/evidence_yolov8.pt'
    original_hash = hashlib.sha256(production.read_bytes()).hexdigest()
    labels = root/'demo/validation/showcase-labels-20260930-verified/labels.json'
    report = {'status': 'RUNNING', 'production_sha256': original_hash,
              'notice': 'Offline candidate; no deployment or case writes.', 'stages': []}
    def save():
        (output/'pipeline.json').write_text(json.dumps(report, indent=2))
    commands = [
        ('prepare', ['training.prepare_scale_recovery', '--output', str(dataset)]),
        ('train', ['training.train', '--data', str(dataset/'data.yaml'), '--base-model', str(production),
                   '--epochs', str(args.epochs), '--batch', '8', '--imgsz', '640', '--workers', '0',
                   '--cache', 'false', '--optimizer', 'AdamW', '--lr0', '0.0003', '--no-amp',
                   '--output-dir', str(run)]),
        ('showcase-whole', ['training.evaluate_showcase', '--labels', str(labels),
                            '--weights', str(run/'weights/best.pt'), '--output', str(output/'showcase-whole')]),
        ('showcase-tiled', ['training.evaluate_showcase', '--labels', str(labels), '--tiled',
                            '--weights', str(run/'weights/best.pt'), '--output', str(output/'showcase-tiled')]),
    ]
    save()
    try:
        for name, arguments in commands:
            command = [sys.executable, '-u', '-m', *arguments]
            stage = {'name': name, 'command': command, 'status': 'RUNNING', 'started_at': time.time()}
            report['stages'].append(stage)
            save()
            print(f'Starting {name}; log: {output / (name + ".log")}', flush=True)
            with (output/(name+'.log')).open('w', encoding='utf-8') as log:
                result = subprocess.run(command, cwd=root, stdout=log, stderr=subprocess.STDOUT, timeout=14400)
            stage.update(exit_code=result.returncode, elapsed_seconds=time.time()-stage['started_at'],
                         status='COMPLETE' if result.returncode == 0 else 'FAILED')
            save()
            if result.returncode:
                raise RuntimeError(f'{name} failed; see its log')
            print(f'Completed {name}', flush=True)
        report['status'] = 'COMPLETE'
    except Exception as exc:
        report.update(status='FAILED', error=str(exc))
        raise
    finally:
        report['production_unchanged'] = hashlib.sha256(production.read_bytes()).hexdigest() == original_hash
        save()


if __name__ == '__main__':
    main()
