# KIT Bimanual Actions integration

Official source: https://bimanual-actions.humanoids.kit.edu/original_dataset

Terms: https://bimanual-actions.humanoids.kit.edu/terms-of-use

Images are available for scientific purposes only. Annotations and derived data are CC0. Cite Dreher, Wächter and Asfour, “Learning Object-Action Relations from Bimanual Human Demonstration Using Graph Networks”, IEEE RA-L, 2020, DOI 10.1109/LRA.2019.2949221. Source page and terms are saved alongside the original archive.

Download the 679 MiB detection dataset rather than the much larger full RGB-D video archive. Verify SHA256 a5e4f2f6918edfbbda7c30e1c719678223fc5c83c3938344cc4f15ea95cc379f before extraction.

Inspect actual names and annotation format before mapping knife to specialist class 1 and hammer to class 2. Do not assume class IDs from unrelated derived-data formats match the detection archive. Preserve raw data and record source hashes for converted examples.

Subjects and recordings must stay together. Adjacent video frames are correlated; thousands of frames do not mean thousands of different tools or rooms. Keep new held-out subjects separate from both training and model selection. Check image hashes and perceptual overlap against existing held-out data. Retain all visible target boxes, including both knife and hammer if present.

Add a reviewed subset of new training frames to existing training data while retaining handgun examples. Keep the existing validation dataset for a matched comparison and provide a separate KIT subject-held-out evaluation. Never train on frozen showcase images. Evaluate before deployment; this source alone does not establish crime-scene generalization or guarantee 90% mAP.

## Integration result — 2026-10-20

Archive checksum verified. Converted 5,413 JPEG/label pairs with no structural exclusions. The archive's actual class names place knife at ID 2 and hammer at ID 6; the website's separate derived-data mapping differs.

Capture date split: 11-16-2018 and 10-15-2018 training (2,703 images), 11-08-2018 validation (900), 11-12-2018 test (1,810). Subjects cannot be inferred reliably from the archive filenames, so this is date-isolated, **not verified subject-isolated**. Same room/tool instances may recur. Exact image hashes and dHash candidates <=4 were screened against existing clean data. This is not an exhaustive source-overlap guarantee.

Visual sample review covered 64 positive train/validation examples; test sheets were not inspected. The experiment adds 470 positive KIT frames (203 knife, 267 hammer), capped at five frames per recording and five snapshots per date. Existing sampling and evaluation paths are retained. KIT has no handgun class; existing data supplies handgun training examples.

Commands:

```text
python -m training.fetch_kit_tools
python -m training.prepare_kit_weapons
python -m training.combine_kit_training
python -m training.run_kit_experiment
```

Download/preparation scripts require new output directories and refuse to overwrite old runs. The visual review decision is recorded at `training/datasets/kit-weapons-20261020/review/decision.json`.

Training uses the completed balanced checkpoint, 960px resolution, up to 20 epochs and validation early stopping. The pipeline then evaluates baseline/candidate on the existing and KIT held-out test splits at 960px. Reports and pipeline status go to `training/experiments/weapon-kit-20261020`; epoch progress is in its `training/status.json`. No automated model promotion.
