"""Atomic training status with batch heartbeat and CSV-backed epoch counts."""
import csv
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import time


def completed_epochs(path):
    if not Path(path).exists():
        return 0
    with Path(path).open(newline='') as handle:
        rows = csv.DictReader(handle)
        epochs = [int(float(row['epoch'])) for row in rows if row.get('epoch')]
    return max(epochs, default=0)


def write_status(path, status):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(path.name + f'.{os.getpid()}.tmp')
    temp.write_text(json.dumps(status, indent=2), encoding='utf-8')
    os.replace(temp, path)


class TrainingProgress:
    def __init__(self, status, save, results_csv, interval=10):
        self.status, self.save, self.results_csv = status, save, Path(results_csv)
        self.interval = interval
        self.last_save = 0.0

    def epoch_start(self, trainer):
        self.status.update(state='TRAINING', epoch_current=trainer.epoch+1,
                           epoch_completed=completed_epochs(self.results_csv),
                           batches_completed=0, batches_total=len(trainer.train_loader),
                           epoch_percent=0.0)
        self.save()
        self.last_save = time.monotonic()

    def batch_end(self, trainer):
        self.status['batches_completed'] += 1
        total = self.status['batches_total']
        self.status['epoch_percent'] = round(100*self.status['batches_completed']/total, 2) if total else 0
        if time.monotonic()-self.last_save >= self.interval:
            self.save()
            self.last_save = time.monotonic()

    def fit_epoch_end(self, trainer):
        # This event also fires during final validation; trainer.epoch may have
        # advanced even though no additional training epoch actually completed.
        self.status.update(epoch_completed=completed_epochs(self.results_csv),
                           validation_metrics={k:float(v) for k,v in trainer.metrics.items()})
        self.save()


def heartbeat_fields():
    return {'process_id':os.getpid(), 'updated_at_utc':datetime.now(timezone.utc).isoformat()}
