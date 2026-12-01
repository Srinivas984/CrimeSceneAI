# Detector improvement experiment — 2026-10-08

Current production baseline: 43.59% mAP50, 30.38% mAP50–95 on 233 test images
with 616 labelled instances. See `results/report-accuracy-20261007/accuracy.json`.
90% mAP50 is a requested target, not an achieved or guaranteed result.

## Running candidate

`improve_detector.py` trains official COCO-pretrained YOLOv8s for up to 60 epochs,
with validation-based early stopping (patience 15). It uses 640-pixel inputs,
batch 8, AdamW, cosine learning-rate decay, moderate mosaic, no mixup, and a
fixed seed. Training uses CUDA; automatic CPU fallback is disabled.

The training list comes from the previously audited recovery dataset. Exact
duplicates and conflicting duplicate annotations were excluded during recovery
preparation. Two visually reviewed annotation-error images are excluded from
this candidate. Input image and label hashes are checked against the recovery
manifest. Original clean validation and test paths remain the evaluation inputs.
No generated showcase photos are added to training.

Run from the project root, using a NEW output directory each time:

```powershell
.runtime/python311/python.exe -m training.improve_detector --output training/experiments/improvement-NEW --epochs 60
```

The 2026-10-08 run writes progress to
`experiments/improvement-20261008/status.json`, checkpoints under
`candidate/weights/`, and the input audit to `data-audit.json`.
After training, it automatically evaluates production and candidate weights on
the same original test split and writes `baseline-test/accuracy.md` and
`candidate-test/accuracy.md`. It does not replace production weights.

## Interpretation and remaining data work

The test split has only 2 handgun, 10 knife and 20 hammer instances. Those
per-class estimates are too small to establish broad real-world performance.
There are no Rope test instances. Some training labels are known to be incorrect;
the existing visual review is partial. More independently labelled scenes,
background-only scenes and rare-class examples are needed for a stronger claim.
Higher capacity and additional training may improve results or may overfit;
the measured comparison determines the outcome.

The recovery demo also uses Grounding DINO. That separate model's synthetic-scene
scores must not be mixed with YOLO's dataset metrics. The remote narrative model
and geometric reconstruction pipeline require separate task-specific evaluations;
the detection training job does not train them.

Reference: https://docs.ultralytics.com/models/yolov8/
