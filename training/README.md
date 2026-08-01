# Forensic YOLO Training Preparation

This directory contains training commands only. It does not download a dataset or start training automatically.

For laptop-specific configuration, CUDA checks, resuming runs, outputs, and
benchmark comparison, read [TRAINING_GUIDE.md](TRAINING_GUIDE.md).

## Dataset placement

Place an exported YOLO dataset outside version control, for example:

```text
training/datasets/forensic-evidence/
  data.yaml
  images/train/
  images/val/
  labels/train/
  labels/val/
```

`training/datasets/` is local training input and must not be committed.

## Train

After validating your `data.yaml`, run:

```bash
python training/train.py --data training/datasets/forensic-evidence/data.yaml
```

The command writes Ultralytics outputs to `training/runs/`.

## Evaluate and export

```bash
python training/evaluate.py --weights training/runs/forensic-evidence/weights/best.pt --data training/datasets/forensic-evidence/data.yaml
python training/export.py --weights training/runs/forensic-evidence/weights/best.pt
```

## Baseline benchmark

Before training, run an inference-only baseline against 1–50 local images. It
uses the existing `yolov8n.pt` fallback model and does not write weights or
modify the dataset:

```bash
python training/benchmark.py --dataset training/datasets/forensic-evidence --sample-size 20
```

## Compare a trained model

After manually installing a trained `models/evidence_yolov8.pt`, compare it to
the local `yolov8n.pt` fallback on the same validation split:

```bash
python training/benchmark_compare.py --data data/datasets/<dataset-id>/data.yaml
```

The comparison writes local metrics and Ultralytics plots under
`training/benchmarks/`; neither a dataset nor weights are downloaded.

## Install into the platform

Copy the validated `best.pt` to:

```text
models/evidence_yolov8.pt
```

Restart the FastAPI server. The detector prefers this forensic model and otherwise logs a warning before falling back to `yolov8n.pt`.
