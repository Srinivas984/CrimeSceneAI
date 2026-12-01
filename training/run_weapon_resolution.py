"""Isolated 960px fine-tuning experiment; validation-only selection, no deployment."""
import hashlib
import argparse
import json
from pathlib import Path
import time
from training.training_progress import TrainingProgress, completed_epochs, write_status, heartbeat_fields


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data', default='training/datasets/weapon-specialist-20261009/data.yaml')
    parser.add_argument('--output', default='training/experiments/weapon-resolution-20261010')
    parser.add_argument('--resume', action='store_true')
    parser.add_argument('--weights', default='training/experiments/weapon-specialist-20261009/candidate/weights/best.pt')
    parser.add_argument('--profile', choices=['standard','scale-mix'], default='standard')
    args = parser.parse_args()
    from ultralytics import YOLO
    output = Path(args.output).resolve()
    if not args.resume:
        output.mkdir(parents=True, exist_ok=False)
    source = Path(args.weights)
    production = Path('models/evidence_yolov8.pt')
    data = str(Path(args.data).resolve())
    digest = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
    original = digest(production)
    status = {'state': 'BASELINE_VALIDATION', 'production_replaced': False,
              'source_sha256': digest(source), 'production_sha256': original,
              'epochs_requested': 15 if args.profile=='scale-mix' else 20,
              'profile': args.profile, 'imgsz': 960, 'started_unix': time.time(),
              'epoch_completed': 0, 'epoch_current': None,
              'batches_completed': 0, 'batches_total': 0,
              'dataset_yaml': data,
              'notice': 'Resolution fine-tuning experiment, not a demonstrated improvement. No test or showcase images used for training/selection.'}
    checkpoint = output/'candidate/weights/last.pt'
    if args.resume:
        status = json.loads((output/'status.json').read_text())
        if status['state'] == 'COMPLETE' or not checkpoint.is_file():
            raise ValueError('Resume requires an unfinished run and last.pt')
        if status['dataset_yaml'] != data or status['production_sha256'] != original:
            raise ValueError('Dataset path or production checkpoint changed since original run')
        status.update(state='RESUMING', resumed_unix=time.time())
        status.pop('error', None)
    def save():
        status.update(heartbeat_fields(), run_directory=str(output))
        write_status(output/'status.json', status)
        write_status(Path('training/current-training-status.json'), status)
    def scores(result):
        return {k: float(v) for k, v in result.results_dict.items()}
    save()
    try:
        if not args.resume:
            model = YOLO(str(source))
            status['baseline_validation'] = scores(model.val(data=data, split='val', imgsz=960,
                batch=2, device=0, workers=0, plots=False, project=str(output), name='baseline-validation'))
        status['state'] = 'TRAINING'
        save()
        # Validation may fuse convolution/batchnorm layers in-place. Reload the
        # unfused checkpoint so training can transfer the complete state dict.
        model = YOLO(str(checkpoint if args.resume else source))
        progress = TrainingProgress(status, save, output/'candidate/results.csv')
        model.add_callback('on_train_epoch_start', progress.epoch_start)
        model.add_callback('on_train_batch_end', progress.batch_end)
        model.add_callback('on_fit_epoch_end', progress.fit_epoch_end)
        if args.resume:
            model.train(resume=True)
        else:
            scale_mix = args.profile=='scale-mix'
            model.train(data=data, epochs=status['epochs_requested'], patience=5 if scale_mix else 7, imgsz=960, batch=2, device=0,
                workers=0, cache=False, amp=False, optimizer='AdamW', lr0=.00005 if scale_mix else .0001,
                cos_lr=True, seed=42, mosaic=.25 if scale_mix else 0, close_mosaic=3 if scale_mix else 10,
                mixup=0, degrees=5, scale=.4,
                project=str(output), name='candidate', exist_ok=False)
        status['state'] = 'FINAL_VALIDATION'
        # Final validation can invoke the epoch callback again after early stopping.
        # Completed training epochs are recorded in results.csv, not that callback.
        status['epoch_completed'] = completed_epochs(output/'candidate/results.csv')
        save()
        result = YOLO(str(output/'candidate/weights/best.pt')).val(data=data, split='val',
            imgsz=960, batch=2, device=0, workers=0, plots=True,
            project=str(output), name='candidate-validation')
        status['candidate_validation'] = scores(result)
        if digest(production) != original:
            raise RuntimeError('Production checkpoint changed externally during experiment')
        status.update(state='COMPLETE', elapsed_seconds=time.time()-status['started_unix'],
                      completion_reason='EARLY_STOPPING' if status['epoch_completed'] < status['epochs_requested'] else 'EPOCH_LIMIT',
                      epoch_current=None)
        save()
    except BaseException as error:
        status.update(state='FAILED', error=f'{type(error).__name__}: {error}')
        save()
        raise


if __name__ == '__main__':
    main()
