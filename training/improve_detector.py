"""Train an isolated larger candidate and write matched test evaluations.

Run: python -m training.improve_detector --output training/experiments/improvement-YYYYMMDD
Requires local .runtime/models/yolov8s.pt from the official Ultralytics release.
Production weights are never replaced by this experiment.
"""
import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
import sys

import yaml

from training.audit_labels import validate_label


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def prepare(output):
    source = Path('training/clean_dataset').resolve()
    recovery = Path('training/datasets/recovery-20260930').resolve()
    config = yaml.safe_load((source / 'data.yaml').read_text())
    reviewed = json.loads(Path('training/results/label-review-20261005/findings.json').read_text())
    excluded = {row['image'] for row in reviewed['findings'] if row['status'].startswith('VISUALLY_VERIFIED')}
    manifest = json.loads((recovery / 'manifest.json').read_text())
    held_out_hashes = set()
    for split in ('val', 'test'):
        for image in (source / config[split]).iterdir():
            if image.suffix.lower() in {'.jpg', '.jpeg', '.png', '.webp', '.bmp'}:
                held_out_hashes.add(digest(image))
    retained, support, seen = [], Counter(), set()
    for row in manifest['retained']:
        if row['split'] != 'train' or Path(row['source']).name in excluded:
            continue
        image = recovery / 'train/images' / Path(row['source']).name
        label = recovery / 'train/labels' / (image.stem + '.txt')
        sha = digest(image)
        if sha != row['sha256'] or digest(label) != row['label_sha256']:
            raise ValueError(f'Input differs from audited manifest: {image}')
        if sha in held_out_hashes:
            raise ValueError(f'Train/held-out exact-image leakage: {image}')
        if sha in seen:
            raise ValueError('Duplicate training input')
        seen.add(sha)
        for line in label.read_text().splitlines():
            if not line.strip():
                continue
            if validate_label(line, len(config['names'])):
                raise ValueError(f'Invalid annotation: {label}')
            support[config['names'][int(line.split()[0])]] += 1
        retained.append({'image': str(image), 'sha256': sha, 'label_sha256': digest(label)})
    if not retained:
        raise ValueError('No training images')
    listing = output / 'train.txt'
    listing.write_text('\n'.join(row['image'] for row in retained) + '\n', encoding='utf-8')
    config.update(path=str(source), train=str(listing.resolve()),
                  val=str((source / config['val']).resolve()), test=str((source / config['test']).resolve()))
    dataset = output / 'data.yaml'
    dataset.write_text(yaml.safe_dump(config, sort_keys=False), encoding='utf-8')
    (output / 'data-audit.json').write_text(json.dumps({
        'training_images': len(retained), 'training_instances': dict(support),
        'reviewed_exclusions': sorted(excluded), 'retained': retained,
        'validation_and_test': 'Original clean split paths, no resampling or relabelling',
        'limitations': 'Exact-hash leakage check; semantic annotation review remains partial.'
    }, indent=2), encoding='utf-8')
    return dataset, len(retained)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True)
    parser.add_argument('--epochs', type=int, default=60)
    args = parser.parse_args()
    output = Path(args.output).resolve()
    base = Path('.runtime/models/yolov8s.pt').resolve()
    production = Path('models/evidence_yolov8.pt').resolve()
    if not base.is_file():
        raise SystemExit('Download the official YOLOv8s pretrained checkpoint first')
    output.mkdir(parents=True, exist_ok=False)
    status = {'state': 'PREPARING', 'started_utc': datetime.now(timezone.utc).isoformat(),
              'production_sha256': digest(production), 'initial_weights_sha256': digest(base),
              'target': 'Improve held-out mAP50; 90% is a target, not a promised result'}
    def save():
        (output / 'status.json').write_text(json.dumps(status, indent=2), encoding='utf-8')
    save()
    try:
        dataset, count = prepare(output)
        from ultralytics import YOLO
        import torch
        if not torch.cuda.is_available():
            raise RuntimeError('CUDA unavailable; no automatic long CPU training')
        status.update(state='TRAINING', training_images=count, epochs_requested=args.epochs)
        save()
        model = YOLO(str(base))
        def progress(trainer):
            status.update(epoch_completed=trainer.epoch + 1,
                          validation_metrics={k: float(v) for k, v in trainer.metrics.items()},
                          updated_utc=datetime.now(timezone.utc).isoformat())
            save()
        model.add_callback('on_fit_epoch_end', progress)
        model.train(data=str(dataset), epochs=args.epochs, patience=15, imgsz=640,
                    batch=8, device=0, workers=0, cache=False, amp=False,
                    optimizer='AdamW', lr0=0.001, cos_lr=True, seed=42,
                    mosaic=0.5, mixup=0.0, degrees=5, scale=0.4,
                    close_mosaic=10, project=str(output), name='candidate', exist_ok=False)
        status['state'] = 'EVALUATING'
        save()
        for name, weights in [('baseline', production), ('candidate', output / 'candidate/weights/best.pt')]:
            subprocess.run([sys.executable, '-m', 'training.report_model_accuracy',
                            '--weights', str(weights), '--data', 'training/clean_dataset/data.yaml',
                            '--output', str(output / (name + '-test')), '--device', '0'], check=True)
        baseline = json.loads((output / 'baseline-test/accuracy.json').read_text())
        candidate = json.loads((output / 'candidate-test/accuracy.json').read_text())
        if digest(production) != status['production_sha256']:
            raise RuntimeError('Production checkpoint changed during experiment')
        status.update(state='COMPLETE', baseline=baseline['metrics'], candidate=candidate['metrics'],
                      mAP50_change=candidate['metrics']['mAP50']-baseline['metrics']['mAP50'],
                      production_replaced=False)
        save()
    except BaseException as error:
        status.update(state='FAILED', error=f'{type(error).__name__}: {error}')
        save()
        raise


if __name__ == '__main__':
    main()
