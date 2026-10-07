# Quality recovery — 2026-09-30

Status: IN PROGRESS. Detection and reconstruction are NOT fixed yet.
Case 14c4bff4-9c29-4ca7-8dda-307b33504675 and production weights are unchanged.

## Latest data audit

### Active detector experiments — 2026-10-06

The first scale dataset preparation was interrupted before its completion
manifest; that partial directory is preserved. A fresh run is tracked in
`training/experiments/scale-recovery-20261006-v2/pipeline.json` with per-stage logs.
Preparation completed: 3,283 retained source images, two quarantined training
images, 1,379 training-only scale copies, and one visually reviewed background
crop. Validation/test images keep their original bytes and splits. The background
crop contains the carrying case previously mislabeled Handgun. It does not imply
the full source image is background. Ten training epochs and both whole-image
and tiled showcase evaluations are queued sequentially. No promotion is implied.

All 98 Hammer training annotations were inspected on seven contact sheets in
`training/results/hammer-review-20261006`. This revealed grouped-tool boxes and
representations such as a statue, alongside real hammers; full reannotation has
not been completed. Median training hammer box area is 0.210215 of the image,
versus 0.007891 for the 44 visible showcase hammer annotations (26.64x ratio).
This motivates the scale experiment but is not causal proof of model failure.

An additional frozen-model comparison uses IDEA-Research/grounding-dino-tiny,
revision `a2bb814dd30d776dcf7e30523b00659f4f141c71`, downloaded through the HF CLI.
Dependencies are isolated under `.runtime/grounding-deps`, with pinned wheel
URLs and SHA-256 checks in `.runtime/grounding-wheels/manifest.json`. Application
dependencies are unchanged. Evaluation is local and uses fixed text prompts.
Results are pending; no accuracy improvement is claimed yet.

The benchmark comparison now rejects mismatched class IDs/names (e.g. raw COCO
IDs against forensic labels), records weight hashes and split, and refuses to
overwrite previous reports. Removed the automatic deployment recommendation.
Class mapping, metric reporting and review checks: **4 passed** in 7.61 seconds.

### Visual annotation review — 2026-10-05

`training/review_training_labels.py` now generates deterministic area-stratified
training-only contact sheets and a source/label checksum manifest. It refuses
existing output folders; it never edits source images or annotations.
Artifacts: `training/results/label-review-20261005/`.

Reviewed Hammer, Knife and Handgun sheets (16 sampled annotations each) and
two full-resolution source images. Confirmed one Handgun box incorrectly covers
a carrying case and one Knife annotation covers an entire multi-knife display.
Exact filenames, affected rows, and quarantine recommendations are recorded in
`findings.json`. These passed the earlier numeric-format audit: valid normalized
coordinates are not sufficient to establish correct labels.

This is a partial review, not an error-rate estimate or proof that either label
caused a specific production false positive. Existing datasets remain unchanged;
both images need exclusion or complete reannotation before a new candidate run.
Test `test_review_only_training_and_preserves_sources` verifies train-only scope,
unchanged input hashes and output-overwrite refusal. Combined review/tile suite:
**4 passed** in 3.54 seconds. Last full suite remains **167 passed** before adding
this one new test; no new full-suite count is claimed.

### Offline tiled detector comparison — 2026-10-05

Added `training/tiled_inference.py` and the evaluation-only `--tiled` switch.
Overlapping 640-pixel crops are mapped back to original image coordinates and
same-class duplicates suppressed. No application inference or case records changed.

At confidence 0.55 and exact-class IoU 0.5 on the frozen 56-photo synthetic
showcase (179 authored visible-object labels):

| Model / inference | Correct matches | False positives | Missed labels |
|---|---:|---:|---:|
| Production, original whole-image 640 | 0 | 5 | 179 |
| Production, tiled 640 | 19 | 19 | 160 |
| Recovery candidate, tiled 640 | 10 | 12 | 169 |

Production tiled correct matches: 15 Knife, 3 Handgun, 1 Blood, **0 Hammer**.
Candidate tiled correct matches: 9 Knife, 1 Handgun, **0 Hammer / Blood**.
Neither result is suitable for promotion. Increased recall does not establish
reliable detection; the candidate is not an improvement at this operating point.
Reports: `demo/validation/tiled-640-20261005/report.json` and
`demo/validation/candidate-tiled-640-20261005/report.json`.
This is one synthetic scene, includes tiny visible fragments, and is not an
independent real-image benchmark. Authored labels are evaluation-only.

Three new tests cover crop coverage, same-class suppression, and coordinate
offsets. The combined tiled/scoring focused suite passed all seven tests.
Full backend regression suite subsequently passed: **167 passed**, zero failures,
182.76 seconds. These software tests do not certify detector accuracy.
Production weights remain SHA-256
`86252d71cb9ad3605b55ec73e0fff098fe42d91888b159a60b6867441c73782c`.
Next model work requires reviewed scene-diverse labels and background negatives,
not copying authored showcase labels into the storyboard or training on this test.

`training/results/recovery-audit-20260930/labels.json` checks all 3,921 image
records: no missing labels or invalid normalized boxes; no filename source stems
shared across splits. Fresh SHA-256 audit also finds no cross-split exact copies.
Neither check rules out semantically related scenes under different names.

632 redundant image records remain within splits. Four identical-image groups
have different labels (three training groups, one validation group): one copy
has Blood annotations and another has Victim annotations. These are inconsistent
annotation sets, not proof that either object is absent. Do not blindly choose
one copy, merge annotations without review, or treat the unlabeled regions as
verified background. Quarantine these groups from a new candidate copy pending
semantic review; preserve the source dataset.

Verification: full backend suite before the latest label-audit addition: 149
passed. Focused audit/scoring/reporting/training-guard suite afterwards: 8 passed.
Masks visually checked against source views 006, 019 (occluded), and 028.

## Frozen detection evaluation

`export_showcase_evaluation.py` renders opaque Workbench silhouettes from the
saved v4 Blender scene using its original 56 cameras. They are authored labels,
not detections and not reconstructed surfaces. Source checksums are retained.
Masks include visible pixels only; partially visible objects are included, even
very small fragments. Blood is one synthetic stain group including its drops.
The masks are not photometric segmentation; transparency/displacement differences
may affect boundaries. Photo 006 mask alignment was visually checked against
the original. This is a single-scene regression benchmark, not real-world accuracy.

Labels: `validation/showcase-labels-20260930-verified/labels.json`.
The entire scene is evaluation-only and must not be included in training.

Exact-class, confidence-ordered one-to-one matching, IoU >= 0.5, confidence >= 0.55:

| Inference size | Correct matches | False positives | Missed visible groups |
|---|---:|---:|---:|
| 640 | 0 | 5 | 179 |
| 1280 | 12 | 12 | 167 |

Visible label groups: Handgun 43, Knife 48, Hammer 44, Blood 44. These are
per-image observations, NOT physical object counts. At 1280 the correct matches
are four Handgun and eight Knife observations; no Hammer or Blood passes 0.55.
Resolution alone is insufficient; do not promote this setting as a solution.

Reports: `validation/showcase-baseline-{640,1280}-20260930-verified/report.json`.
Reproduce with a NEW output directory:

```text
.runtime/python311/python.exe -m training.evaluate_showcase --labels demo/validation/showcase-labels-20260930-verified/labels.json --output NEW_DIRECTORY --imgsz 640
```

## Evaluation/reporting fixes

- Benchmark class AP now uses measured class indices and includes test-instance
  support. Absent classes are N/A, not the library's overall-mAP fallback.
  In particular, old Rope test AP is not a measured Rope result (zero examples).
  Historical reports are preserved, not retrospectively rewritten.
- New training runs refuse nonempty output directories; explicit resume remains
  available. Candidate weights must not overwrite existing runs.
- Label evaluator rejects incomplete exports and modified source images.

## Recovery run — 2026-10-04

- Finished the 20-epoch candidate run in `training/runs/recovery-960-20260930`.
  Its best checkpoint remains experimental, not deployed.
- Frozen 56-image showcase evaluation at 960 px, confidence 0.55, IoU 0.5:
  **1 TP, 1 FP, 178 FN**. No hammer or stain observations matched.
  Report: `demo/validation/candidate-final-20261004/report.json`.
  This single synthetic scene is not an independent real-world benchmark.
  More epochs on this dataset did not establish adequate demo performance.
- OpenMVS imported all 56 calibrated views into the isolated
  `demo/texture-recovery-20261004/scene.mvs`. These use the known synthetic
  camera intrinsics; they are not estimated camera calibration.
- First photo-texturing attempt exited with code 1 after view selection,
  without a completed output or explicit logged cause. A reduced-memory
  attempt disables seam leveling; neither attempt is published to the case.
  Texture projection cannot recover absent surfaces or correct bad geometry.
- Frontend regression suite: **67 passed, 12 test files**, 2026-10-04.
- Backend full regression suite: **152 passed**, 186.79 seconds, 2026-10-04.
- Matched-resolution production comparison at 960 px and confidence 0.55:
  **3 TP, 8 FP, 176 FN**, versus candidate **1 TP, 1 FP, 178 FN**.
  Report: `demo/validation/production-960-20261004/report.json`.
  Lower false positives alone do not justify promotion with this poor recall.
- Reduced-memory texture projection succeeded (exit 0): 75,331 vertices,
  150,000 faces, two 2048-pixel texture atlases, peak working set 261 MB.
  Artifact: `demo/texture-recovery-20261004/textured-low-memory.glb` plus
  its external PNG textures. The experimental Blender inspection script
  `demo/inspect_textured_mesh.py` packs these into a self-contained GLB.
  This is not yet a validated or published reconstruction improvement.
- Blender inspection completed in `demo/texture-recovery-20261004/inspection-v3`.
  Visual review of `overview-0.png` confirms missing walls and ragged geometry;
  texture mapping alone does not meet the complete walkable-room objective.
  Orange areas are OpenMVS's untextured-face color, not evidence or room content.

## Remaining work, in order

### Separate complete reference walkthrough

- Follow-up verification corrected an incomplete frontend run: 38 tests passed,
  but two workers failed to start. That run is NOT recorded as a passing suite.
  A single-worker rerun passed 68 tests after adding explicit route-separation
  coverage. Production build passed; frontend and backend returned HTTP 200.
  An additional reference-panel regression test checks authored-coordinate
  disclosure and disabled detection actions. No model quality or reconstruction
  completeness improvements are implied by these application tests.
  Final full frontend rerun including both new tests: **69 passed**, 12 files,
  zero errors (24.45 seconds).

- Follow-up browser verification: `demo/validation/showcase-reference-1791218107852/results.json`
  passes source-case link, disclosure, movement, camera photo loading, return
  link and disabled detection actions for reference objects without observations.
  Zero page errors. An earlier connection-refused attempt is preserved; servers
  were restarted before this successful run. Instructions are in
  `demo/CRIME_SCENE_1_DEMO.md`.

- Added `/cases/showcase-reference/scene` using the existing complete authored
  Blender GLB, with protected `/api/demo/showcase/*` endpoints. Linked only from
  the matching `crime scene 1` case receipt. Existing recovered geometry and
  measured metrics are not replaced. T-markers are authored objects, not YOLO.
- Reference panel explicitly distinguishes authored coordinates from measured
  reconstruction confidence. Classification confidence stays null.
- Chrome integration check loaded geometry, selected a reference object,
  verified WASD movement and the return link, with zero page errors.
  Initial proof: `demo/validation/showcase-reference-1791198232456/results.json`.
- Full backend suite: **164 passed**. Frontend suite: **67 passed** before
  the final reference-panel wording adjustment; rerun also **67 passed**.
  Updated Chrome proof: `demo/validation/showcase-reference-1791198327302/results.json`,
  with zero page errors and verified movement after the wording change.
  Production build passed. This verifies a synthetic reference demonstration,
  not a completed photographic reconstruction or corrected detection model.

### Dense result — 2026-10-05

- Dense pipeline completed: 120 geometric depth maps and **1,472,328 fused
  points**, versus 1,143,726 previously. New cloud SHA-256:
  `8093054bb45e675e0b63e73d1583db5314d73a0cf93861ce8b346b60922271f2`.
- Same authored-reference sampling protocol (50,000 area-weighted samples,
  including hidden/unobserved surfaces), each cloud aligned from its own cameras:

  | Metric | Original | Added coverage |
  |---|---:|---:|
  | Precision at 5 cm | 99.8840% | 99.8502% |
  | Completeness at 5 cm | 15.204% | 22.316% |
  | Completeness at 10 cm | 17.932% | 29.324% |
  | Point-to-surface 95th percentile | 0.485 cm | 0.741 cm |

  Reports: `demo/coverage-dense-20261005/original-surface-quality.json` and
  `surface-quality.json`. This is a development fixture, not independent
  real-photo validation. More coverage slightly worsened point residuals.
  The result is still substantially incomplete; no complete-room claim.
- Experimental Poisson surface: 2,040,698 faces, derived display mesh 299,999
  faces. Interpolation is ESTIMATED, not proof that a wall was observed.
  Photo texture projection is being evaluated separately. No case artifacts
  or detector weights have been replaced.
- `depth-report.json` uses the diagnostic tool's generic `case_artifact` role
  for its workspace cloud; here that workspace is experimental, not published.
- Texturing and aligned Blender inspection completed. Self-contained experimental
  GLB: `demo/coverage-dense-20261005/inspection/textured-packed.glb` (63,755,472 bytes).
  Inspected `overview-0.png` and `overview-2.png`: recognizable floor/furniture,
  but large wall/ceiling gaps and orange untextured faces remain. NOT promoted.
  Further texture polishing cannot establish the missing geometry. A complete
  authored reference walkthrough must be labeled synthetic/reference, or any
  inferred room completion must be separately labeled and kept out of measured
  reconstruction results. A new photo capture with textured surfaces/parallax
  is the alternative for recovering rather than authoring those areas.

### Coverage registration results — 2026-10-05

- All 96 additional Cycles photographs completed. Combined 152-image inputs
  passed hash/calibration checks in `demo/coverage-reconstruction-20261005`.
  The earlier waiting process left no result; its exit cause is unavailable.
- Sparse reconstruction registered 121 images: all 56 originals + 65 new views.
  The mapper logged linear-solver warnings; registration count alone is not
  treated as success. Detailed evaluation is in `camera-support.json`.
- New-view camera-centre RMSE was 42.52 cm, dominated by `coverage-034.png`
  (342.55 cm error, only 13 associated 3D points, visually almost blank doorway).
- A derived copy in `demo/coverage-filtered-20261005` excludes cameras with
  fewer than 30 point associations. This experimental heuristic excluded only
  that view; it is not calibrated, and it does not change the two-observation
  evidence threshold. The source sparse binaries were checksum-verified unchanged.
- Remaining 64 added views: RMSE **1.6122 cm**, median **0.1925 cm**, maximum
  **7.6734 cm**. Held-out original cameras: RMSE **0.0433 cm**. The new-view
  errors were inspected during development, so this is not a blind benchmark.
- Dense reconstruction is running separately in `demo/coverage-dense-20261005`
  with 120 cameras, full image resolution, geometric consistency enabled,
  4 GiB PatchMatch cache and two CPU threads. No case publication or surface
  completeness claim has been made.
- Full backend suite before the support-parser additions: **159 passed**,
  194.44 seconds. The later coverage/support targeted suite contains nine tests.
- Subsequent monitoring: all 120 photometric maps completed; geometric
  consistency pass started. Approximately 40 GiB free at this checkpoint.
  Fusion and surface evaluation remain pending. The surface evaluator now
  accepts the coverage run's explicit held-out camera alignment report.
- Latest complete backend suite including support parsing: **161 passed**,
  142.83 seconds. No tests deleted or weakened.

### Active coverage experiment — 2026-10-04

- All 96 Workbench camera previews completed in
  `demo/room-coverage-20260930/preview-all-20261004`; these are NOT reconstruction inputs.
- Full-resolution Cycles/OptiX renders are in progress in
  `demo/room-coverage-20260930/photos-20261004`. An inspected window-facing view
  shows the intended room context, but blank walls remain a feature-matching risk.
- `render_room_coverage.py` now records hashes, camera matrices and known
  intrinsics and supports explicit resume with matching settings. It refuses
  changed or untracked existing images rather than overwriting them.
- `prepare_coverage_inputs.py` validates completion, calibration and hashes,
  copies into a new directory, and excludes authored camera poses from inputs.
  Five new tests in `tests/test_coverage_inputs.py` passed.
- `run_coverage_sparse.py` waits at most 40 minutes for rendering, then attempts
  sparse registration of the original 56 plus 96 additional views. Outputs go
  to `demo/coverage-reconstruction-20261004`, not the application case. Dense
  reconstruction is intentionally not queued until registration is reviewed.
  No improvement is claimed before this run finishes and its output is checked.
- Full backend suite after input preparation changes: **157 passed**, 361.85 s.
  Production frontend build also passed. Subsequently added camera-evaluation
  tests passed separately: **2 passed** in `test_coverage_camera_accuracy.py`.
- `evaluate_coverage_cameras.py` fits alignment only on alternating original
  camera centres, reports held-out original and additional-view errors, and lists
  missing views. Reference poses are evaluation-only, not COLMAP inputs. Repeated
  yaw views share centres and are explicitly not independent position samples.

1. Review more masks, including occluded/background-only views; independently
   check labels before treating final scores as authoritative.
2. Curate training/validation scenes with varied weapon/hammer appearances,
   object scales, lighting and explicit background negatives. Split by original
   scene/source before augmentation, not randomly by rendered image. Keep this
   showcase scene excluded. Add an independent real-image test set.
3. Train into new candidate directories; compare per-class precision, recall,
   background false positives, and latency on frozen sets. Never replace labels
   with predictions or demonstrate memorized training images as a held-out test.
4. Reconstruction: create an isolated capture with wall-facing coverage, height
   variation and close-ups. Retain original artifacts; recover and texture the
   mesh from photos, compare completeness and surface error, inspect the browser.
   Authored Blender geometry remains reference-only, never a replacement claimed
   as successful reconstruction.
5. Verify all original app features, regression suites, and visual quality before
   promoting candidate weights or a reconstructed case. Passing app unit tests
   alone does not establish detection or reconstruction quality.
