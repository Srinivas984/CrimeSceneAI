# Weapon detection improvement experiment — 2026-11-18

The completed full-frame/tile validation study is saved in `training/results/validation-inference-20261025/SUMMARY.md`. It covered 567 existing and 900 KIT validation images with the completed KIT checkpoint. At confidence 0.55, full-image inference produced 23 FP and 140 TP on existing validation; tiles produced 372 FP and 68 TP. On KIT, full-image inference produced 80 FP and 198 TP; tiles produced 1,325 FP and 51 TP. This tiling setup is rejected for deployment. These are fixed-threshold detection counts, not classification accuracy or mAP.

The next experiment starts from the completed KIT checkpoint and fine-tunes on the existing training list, the isolated missing-knife-label correction, and 325 whole-image scale augmentations. The augmentations contribute 108 handgun, 143 knife and 107 hammer boxes; they add no independent scenes. Each source image is reduced to fit within 224 or 320 pixels and placed on a 640px gray canvas, with all source boxes transformed together. All original images/labels are preserved. Exact source-image hashes are checked against existing and KIT validation/test images; this is not an exhaustive near-duplicate guarantee. Unit tests verify box coordinates and preservation of every source box.

Train: 8,743 entries, including existing repeat sampling. Validation selection: all 567 existing validation images plus 200 deterministic KIT validation examples. No test/showcase images are used for training or score-based selection. Gray padding is a scale augmentation; it does not simulate a physical room. Annotation completeness outside the targeted correction remains a limitation.

Training: up to 15 epochs, patience 5, 960px, batch 2, AdamW learning rate 0.00005, seed 42, mosaic 0.25 closed for final 3 epochs. Baseline validation and training use separate checkpoint instances to avoid the prior fused-model weight-transfer bug. Live batch and epoch progress goes to `training/current-training-status.json`.

The pipeline automatically evaluates the starting and selected candidate checkpoints on the full existing and KIT **validation** splits. Its gate requires no decline in mAP50 or mAP50-95 in either domain. This is a validation gate, not proof of independent generalization; no automatic production replacement takes place. KIT has no handgun support. Independent test review is required before deployment.

Outputs: `training/experiments/weapon-scale-mix-20261118/COMPARISON.md` after completion; pipeline and training status JSON files live in that directory. The experiment may fail to improve metrics; no improvement is claimed before comparison.

```text
python -m training.prepare_weapon_scale_mix
python -m training.run_scale_mix_experiment
# For an interrupted run with a saved last.pt:
python -m training.run_scale_mix_experiment --resume
```

Preparation and initial experiment launch refuse to overwrite existing outputs. A resumed run can reuse completed comparison reports. Test and model artifacts from earlier runs are retained. This work does not modify the 3D walkthrough.
