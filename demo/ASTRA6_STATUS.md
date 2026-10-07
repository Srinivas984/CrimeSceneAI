# ASTRA 6 — evidence-backed checkpoint

Updated 2026-09-25. This is a progress audit, **not** a completed-brief claim.
Original case artifacts, model weights and the two-feature registration minimum
were not replaced by this checkpoint. Separate sparse-only input stress tests
ran on derived copies; no production reconstruction or video export ran.

## A — measured results

Reproduction: `python -m demo.prepare_spatial_analysis --root demo/generated-rich --output NEW_OUTPUT_DIRECTORY`.
The command refuses to overwrite its output directory. Existing results:
`demo/generated-rich/analysis-a/analysis.json` and `report.md`.

- All 5 detection observations have ESTIMATED positions; 0 CONFIRMED.
- Four are low-confidence observations, not four confirmed objects.
- Accepted Knife observation: 66.4% detection confidence, ray/cloud estimate,
  43.6% geometry-support score, 7.644 cm class-matched ground-truth error.
- Its 4.896 cm heuristic uncertainty radius is **not a calibrated confidence
  interval** (the measured error exceeds that radius).
- Four other observation errors: 264.716, 215.535, 338.746, 294.014 cm.
  Their background associations/possible false detections must not be hidden.
- Zero cross-photo groups satisfy the conservative linking policy. Original
  observation/entity records are unchanged.
- Held-out camera-centre RMSE: 0.235904 cm. This does not imply comparable object
  accuracy. Known synthetic intrinsics were supplied to the earlier experiment.
- At 5 cm: point precision 98.9786%, full authored-surface completeness 23.874%.
  Completeness includes unseen/occluded surfaces. Exact metrics and source cloud
  SHA-256: `demo/generated-rich/analysis-a/surface-metrics.json`.

## B — browser evidence and limitations

`demo/validate_spatial_browser.mjs` uses real headless Chrome/WebGL. Successful
run: `demo/validation/spatial-1790310555395/results.json` with screenshots
`evidence-and-source.png` and `map.png`.

Verified: 219,018 rendered points, five observations, calibration disclosure,
selected evidence metadata and source-photo box, third-person pivot movement,
first-person pointer lock/WASD, free-camera elevation, registered-camera source
photo selection, and switching to the linked map. No browser errors were recorded.

Initial failures were retained. One backend selected the older demo directory;
`demo/start_calibrated_backend.ps1` explicitly selects `generated-rich` without
generating artifacts. Ordinary clicks also needlessly raycast the entire cloud;
cloud hit-testing is now enabled only during measurement selection.

Surface collision passed the isolated browser probe at
`demo/validation/collision-1790307283202/results.json`: 0.469 m movement toward a
real recovered triangle, then zero further movement while W remained held.
Hiding the environment did not disable collision. The camera was explicitly an
artificial test viewpoint; this is not proof of complete collision geometry.
Collision uses recovered mesh surfaces only; missing walls
remain missing. No floor-following physics or inferred investigator body exists.
Third-person is an orbiting inspection pivot, not an animated human avatar.

## C — regression coverage

Latest completed full suites: **139 backend passed, 65 frontend passed**.
The backend total includes scene hierarchy, metric queries and photographic
perturbation-copy tests. Browser hierarchy/metric-query checks also pass.
Lint and production build pass. Browser checks passed with no recorded errors.
No tests were deleted. Four Workspace interactions now await the actual tab
button instead of the earlier case-list response; all assertions are retained.

`tests/test_spatial_input_matrix.py` covers 1/2/5-view correspondence fixtures,
support loss, the unchanged minimum, deterministic registration and separate
same-class objects. `demo/INPUT_STRESS_RESULTS.md` now records actual sparse
COLMAP runs for 1/2/5 photos, darkened and masked images, and wider viewpoints.
These synthetic perturbations are not a real low-light/physical-occlusion study.
`tests/test_spatial_analysis.py`, `tests/test_calibrated_scene.py`, and
`frontend/src/test/scene-spatial-controls.test.jsx` cover transforms, ray estimates,
uncertainty/link eligibility, stale-artifact rejection, measurement and UI controls.

## All 23 brief items

DONE means evidence exists for the stated scope; PARTIAL explicitly leaves work.

| # | Status | Proof / remaining limitation |
|---|---|---|
| 1 Similarity alignment | DONE | `spatial_analysis.py`, held-out camera metric above; synthetic calibrated fixture only |
| 2 Every detection positioned | PARTIAL | All five experimental observations placed; four large errors; not automatically applied to all production cases |
| 3 Cross-photo dedup | PARTIAL | Conservative pure proposals + tests; zero valid groups here; no identity confirmation or DB merge |
| 4 Object accuracy table | DONE | `analysis-a/report.md`; unique-class diagnostic match, not independently verified identity |
| 5 Two-way surface metrics | DONE | `surface-metrics.json`; precision and completeness separately measured |
| 6 Walkable controls | PARTIAL | All three modes and recovered-surface collision passed Chrome; no floor-following physics, holes remain traversable |
| 7 Selectable evidence + panel | PARTIAL | Browser screenshot and metadata; positions/support exposed; no separate object segmentation |
| 8 Investigation buttons | PARTIAL | Original photo, isolate marker, measure, annotation, detection; session-only notes |
| 9 Measurements | PARTIAL | Two-point and aligned-height calculations; manual endpoints, unknown calibrated uncertainty, no automatic wall segmentation |
| 10 Layers | PARTIAL | Toggles + available-category counts; trajectory explicitly unavailable; no fabricated layers |
| 11 Camera/photo comparison | DONE | Registered camera click opened `photo-01.png`; side-by-side source view verified in Chrome |
| 12 Uncertainty mode | PARTIAL | Three support bands + selected heuristic radius; no calibrated statistical uncertainty model |
| 13 Regression recovery | DONE | 139 backend / 65 frontend passed, lint/build passed; tests retained |
| 14 Required matrix | PARTIAL | Geometry matrix plus actual sparse photographic perturbation runs; no real low-light noise or physical occluder validation |
| 15 Hierarchical scene graph | PARTIAL | `scene_structure.py` + `SceneHierarchy.jsx`: record hierarchy and explicit unknown surface gaps; physical room/wall segmentation and on/beside/around remain unavailable |
| 16 Top-down map | PARTIAL | Chrome map mode passed; X/Z projection, not surveyed floor plan |
| 17 Dataset-only assistant | PARTIAL | `scene_queries.py`: calibrated distance/height/radius, citation links and safety refusal; Chrome metric query passed; arbitrary language and aggregate 3D highlighting remain limited |
| 18 Five viewing modes | DONE | `SceneExplorer.jsx` has all five modes; video not reverified in this checkpoint |
| 19 Complete quality dashboard | PARTIAL | Source/count/error/precision/completeness shown; processing time and complete uncertainty metrics missing |
| 20 Case/progress screen | PARTIAL | Existing Cases + `ScenePage.jsx` job progress; full staged loading UX not verified |
| 21 Demo completeness | PARTIAL | `generated-rich/truth.json`: Handgun, Knife, Hammer, Phone, Bullet casing, Clothing, Broken Glass, Synthetic stain, Training mannequin; 16 photos. Schematic stain/mannequin are substitutes, not real blood/victim or detected proof |
| 22 Performance | PARTIAL | 250k cap, frustum culling, lazy renderer, sparse preview, disposal, measurement-only dense raycasts; adaptive LOD/streaming missing |
| 23 Intrinsics disclosure | PARTIAL | Dashboard + docs explicitly disclose known synthetic intrinsics; controlled estimated-intrinsics comparison still missing |

Pending priority: remaining surface hierarchy,
dashboard and performance work. Real photographic validation remains limited.
No unsupported event chronology or
physical-object count should be inferred from these observation counts.
