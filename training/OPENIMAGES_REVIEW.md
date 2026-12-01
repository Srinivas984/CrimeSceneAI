# Public weapon data review — 2026-10-08

Acquisition: `python -m training.fetch_openimages_weapons --output training/datasets/openimages-weapons-20261008`

The downloader preserves official splits, source image URLs, original selected
box annotations and image hashes. It creates YOLO labels and contact sheets.
It excludes images with target group/depiction/inside flags and reports exact
duplicates. It does not start training or replace production weights.

## Initial visual review

Reviewed contact sheets: `review-validation-Handgun.jpg`,
`review-validation-Knife.jpg`, `review-validation-Hammer.jpg`.

- Handgun sheet includes obvious long guns, for example image IDs
  `45708b9bca9d7b8b` and `0c4b629e801e8181`. The source class must not be assumed
  to mean a correctly labelled handgun in every image. Inspect originals before
  correction; retain original annotations and correction provenance separately.
- Knife sample includes ordinary cutlery as well as blades. Object class alone
  does not establish use as a weapon. Some small/occluded instances need review.
- Only one validation hammer image appears in the selected subset. This is not
  adequate support for a reliable hammer validation score.

The contact-sheet review is a small sample, not a complete label audit.
No model performance improvement has been established by downloading these data.

## Required before training

Follow-up novelty audit found 1131 of 1551 image IDs already represented in the
existing clean dataset. Conservative exclusions leave only 108 train images
(125 Knife boxes), with no additional train Handgun or Hammer boxes. Sample
side-by-side comparison confirms resized copies crossing the proposed public
train/existing held-out boundary. Do not merge the raw public train directory.
Reports and retained/excluded manifests are in
`results/openimages-review-20261008/novelty/`.

DaSCI raw detection acquisition is now handled by `fetch_dasci_detection.py`.
It pins the upstream tree and verifies Git blob hashes. Download completion is
not approval for training: annotation, sequence and overlap review still follow.

1. Finish downloads and record failures and support counts.
2. Inspect target labels in training and independently review evaluation labels.
3. Check duplicate and near-duplicate overlap with the existing data, preserving
   original splits and recording exclusions without modifying originals.
4. Account for unverified classes: missing Open Images boxes do not necessarily
   establish object absence. Do not automatically create negative labels.
5. Retain image-level attribution metadata, and add more hammer examples.
6. Train only a separately named candidate, then compare on a frozen benchmark.

Sources: https://storage.googleapis.com/openimages/web/download_v7.html
and https://github.com/ari-dasci/OD-WeaponDetection .
