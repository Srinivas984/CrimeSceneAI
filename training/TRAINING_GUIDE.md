# Forensic YOLO Training Guide

This guide is intentionally opt-in. The platform never starts model training,
downloads a model, or changes the reconstruction pipeline automatically.

## Recommended RTX 4050 Laptop configuration

For an RTX 4050 Laptop GPU with 6 GB VRAM, an Intel i7-13620H, and 16 GB RAM:

| Setting | Recommendation | Reason |
| --- | --- | --- |
| Base model | local `yolov8n.pt` | Fits comfortably in 6 GB while fine-tuning. |
| Epochs | 100 | A sensible first run; review validation metrics before extending. |
| Batch | 8 | Conservative 6 GB starting point; reduce to 6 or 4 on CUDA OOM. |
| Image size | 640 | Standard YOLOv8 resolution and a good memory/accuracy balance. |
| Optimizer | AdamW | Stable fine-tuning starting point for this forensic dataset. |
| Learning rate | 0.001 | Conservative pretrained-model fine-tuning rate. |
| Workers | 4 | Leaves CPU and RAM capacity for the operating system. |
| Cache | `disk` | Avoids putting decoded images into limited system RAM. |
| Mixed precision | enabled | Uses CUDA AMP when available to reduce VRAM use. |
| Patience | 25 | Stops a plateauing run before wasted epochs. |
| Augmentations | HSV, small rotation/translation/scale, horizontal flip, mosaic, mixup | Improves robustness without changing source annotations. |

For the imported 4,463-image dataset, expect roughly **1.5–3 hours** for 100
epochs on a healthy RTX 4050 Laptop GPU. This is a planning estimate, not a
benchmark; thermals, drivers, image decode speed, and augmentation affect it.

## Environment setup

Use the project virtual environment and the existing backend requirements:

```powershell
.\venv\Scripts\Activate.ps1
pip install -r backend\requirements.txt
```

The required local Python packages are `ultralytics`, `torch`, `torchvision`,
and `PyYAML`. Installing dependencies is a deliberate setup action; no command
in this repository downloads datasets or starts training by itself.

## Verify CUDA

```powershell
.\venv\Scripts\python.exe -c "import torch; print({'cuda_available': torch.cuda.is_available(), 'cuda_version': torch.version.cuda, 'gpu': torch.cuda.get_device_name(0) if torch.cuda.is_available() else None})"
```

`cuda_available` must be `True` to use the RTX GPU. `training/train.py` chooses
device `0` automatically when CUDA is available; otherwise it emits a warning
and safely uses CPU. Do not use CPU for a full run unless necessary—it will be
much slower.

## Start a training run

Use the Dataset Manager's stored `data.yaml`. The script accepts regular YOLO
layouts and normalizes the standard Roboflow `../train/images` notation into a
run-local YAML copy when needed; it does not modify the imported dataset.

```powershell
.\venv\Scripts\python.exe training\train.py `
  --data data\datasets\<dataset-id>\data.yaml `
  --epochs 100 --batch 8 --imgsz 640 --device auto --workers 4 `
  --cache disk --optimizer AdamW --lr0 0.001 --patience 25 `
  --output-dir training\runs\forensic-evidence
```

Review the exact resolved command without training:

```powershell
.\venv\Scripts\python.exe training\train.py --data data\datasets\<dataset-id>\data.yaml --print-config
```

## Outputs and resume

Expected run outputs:

```text
training/runs/forensic-evidence/
  resolved-data.yaml        # only when Roboflow-style paths need normalization
  weights/best.pt           # best validation checkpoint
  weights/last.pt           # most recent checkpoint
  results.csv
  results.png
  confusion_matrix.png
  PR_curve.png
```

Resume a stopped run using its latest checkpoint:

```powershell
.\venv\Scripts\python.exe training\train.py --data data\datasets\<dataset-id>\data.yaml --resume training\runs\forensic-evidence\weights\last.pt
```

## Install the trained model

After evaluating `best.pt`, manually copy it to:

```text
models/evidence_yolov8.pt
```

Restart FastAPI. `backend/detection/detector.py` automatically prefers that
local file and logs a warning before falling back to `yolov8n.pt` when it is
absent.

## Compare baseline and forensic model

The comparison evaluates both local weight files against the same split and
writes a JSON report plus Ultralytics plots:

```powershell
.\venv\Scripts\python.exe training\benchmark_compare.py `
  --data data\datasets\<dataset-id>\data.yaml --batch 8 --imgsz 640 --device auto
```

It reports mAP50, mAP50-95, precision, recall, F1, inference time, class-wise
AP, and paths to the generated confusion matrix and PR curve. It requires both
`yolov8n.pt` and `models/evidence_yolov8.pt` to already be present locally.
