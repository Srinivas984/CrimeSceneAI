# Training progress

Open `training/current-training-status.json` for the latest run. Each new run of `training.run_weapon_resolution` updates this stable path and its own status file atomically.

- `epoch_completed`: finished epochs from results.csv, initially zero.
- `epoch_current`: epoch being trained; null after completion.
- `batches_completed`, `batches_total`, `epoch_percent`: within-epoch progress, saved about every 10 seconds while training batches run.
- `updated_at_utc`, `process_id`: heartbeat and process identity for live runs. A stale heartbeat alone does not prove interruption; check process activity too.
- `completion_reason`: EARLY_STOPPING or EPOCH_LIMIT. Early stopping is a completed experiment, not a paused run.
- `production_replaced: false`: this experiment did not deploy its weights.

The original `weapon-kit-20261020/training/status.json` remains an accurate historical record of the interrupted attempt: zero completed epochs. It links to the replacement run. The replacement `weapon-kit-20261020-restart1` completed 12 epochs and all scheduled evaluations. No training process needs resuming for that completed experiment.

The checkpoint runner's `--resume` is for unfinished runs that have `last.pt`; completed runs are rejected deliberately. Continuing beyond a completed early stop would be a new experiment and is not guaranteed to improve detection.
