# Forensic YOLO Training Guide

This guide is intentionally opt-in. The platform never starts model training,
downloads a model, or changes the reconstruction pipeline automatically.

## Recommended RTX 4050 Laptop configuration

For an RTX 4050 Laptop GPU with 6 GB VRAM, an Intel i7-13620H, and 16 GB RAM:

| Setting | Recommendation | Reason |
| --- | --- | --- |
| Base model | local COCO-pretrained `yolov8n.pt` | Transfer-learning initialization that fits comfortably in 6 GB while fine-tuning. |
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

The original custom Roboflow crime-scene export contains 4,463 images. The
leakage-safe cleaned dataset used for final training/evaluation contains 3,921
images and 13 forensic classes. For 100 epochs on a healthy RTX 4050 Laptop
GPU, expect roughly **1.5–3 hours** as a planning estimate; thermals, drivers,
image decode speed, and augmentation affect it. COCO-pretrained weights are
used only as initialization, not as the forensic training dataset.

## Environment setup

### October 2026 recovery audit

The earlier term "leakage-safe" refers only to the implemented exact-hash and
filename-family checks; it does **not** establish scene-independent evaluation
or correct semantic labels. The audit found 632 within-split duplicate records,
four conflicting-annotation image groups, and no explicitly labeled background
images. Hammer and blood have substantially less support than knife/handgun.
See `training/results/recovery-audit-20260930/labels.json`.

The conservative candidate copy at `training/datasets/recovery-20260930`
retains 3,285 images without changing source labels or originals. A completed
20-epoch recovery run did not meet deployment quality: its best checkpoint
matched only 1 of 179 synthetic showcase observations at confidence 0.55 and
IoU 0.5 (plus 1 false positive). Do not deploy it or treat more epochs as a
substitute for better training data.

Before another recovery training run, curate independent scene/source groups,
review all target-class labels, and include verified background negatives.
Do not label an image as background merely because YOLO detected nothing.
Keep the showcase room, its additional coverage views, and near-duplicate
renders out of training. Record dataset licenses and source identities before
adding external images. Improvements must be measured on frozen, reviewed
evaluation data rather than inferred from training loss.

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

For the leakage-safe clean dataset generated in this repository, use:

```powershell
.\venv\Scripts\python.exe training\train.py --clean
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

Use two checkpoints with the same class IDs and names as the dataset. The
comparison now rejects a generic COCO checkpoint against forensic labels because
matching numeric IDs would score unrelated classes as if they were equivalent.
Use a new output directory for each run; existing reports are preserved.

For a compatible candidate:

```powershell
.runtime/python311/python.exe -m training.benchmark_compare --data training/datasets/recovery-20260930/data.yaml --baseline models/evidence_yolov8.pt --forensic training/runs/CANDIDATE/weights/best.pt --output-dir training/results/NEW_COMPARISON --split test --workers 0
```

The comparison evaluates both local weight files against the same split and
writes a JSON report plus Ultralytics plots:

```powershell
.\venv\Scripts\python.exe -m training.benchmark_compare `
  --data data\datasets\<dataset-id>\data.yaml --baseline models/evidence_yolov8.pt `
  --forensic training/runs/CANDIDATE/weights/best.pt --output-dir training/results/NEW_COMPARISON `
  --batch 8 --imgsz 640 --device auto
```

It reports mAP50, mAP50-95, precision, recall, F1, inference time, class-wise
AP, and paths to the generated confusion matrix and PR curve. It requires both
both compatible checkpoints to already be present locally. Model hashes are
recorded with the results. Aggregate improvement alone is not a deployment gate.
