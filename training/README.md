# Forensic YOLO Training Preparation

This directory contains training commands only. It does not download a dataset or start training automatically.

## Implemented forensic model context

The production detector is `models/evidence_yolov8.pt`: a YOLOv8n model initialized from COCO-pretrained YOLOv8n weights and fine-tuned on the custom Roboflow crime-scene dataset imported through the Dataset Manager. COCO is the transfer-learning initialization, not the forensic training dataset.

The original dataset export contains 4,463 images. The leakage-safe cleaned dataset used for final training/evaluation contains 3,921 images and 13 forensic classes. Use `training/clean_dataset/data.yaml` or the `--clean` training option for that cleaned dataset.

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

To train against the generated leakage-safe dataset without supplying a data path:

```bash
python training/train.py --clean
```

The command writes Ultralytics outputs to `training/runs/`.

## Evaluate and export

```bash
python training/evaluate.py --weights training/runs/forensic-evidence/weights/best.pt --data training/datasets/forensic-evidence/data.yaml
python training/export.py --weights training/runs/forensic-evidence/weights/best.pt
```

## Baseline benchmark

Before training, run an inference-only baseline against 1–50 local images. It
uses the generic COCO-pretrained `yolov8n.pt` fallback model and does not write
weights or modify the dataset:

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

Restart the FastAPI server. The detector prefers this forensic model and otherwise logs a warning before falling back to generic `yolov8n.pt` with its COCO class ontology.
