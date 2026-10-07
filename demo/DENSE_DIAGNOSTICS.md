# Dense reconstruction investigation

Case: `d0d5d6b3-9cb2-4ff0-b2e5-37d4cec457b1` (synthetic photographs).
All experiments live under ignored `demo/generated-rich/diagnostics/`. They are
not installed into case assets or evidence coordinates. The original 737-point
cloud has SHA-256 `db17b1d930e4e735cfd66ac5913de3bd3f3c9658116f0f35f1a227aadc41a165`.

## Observed bottleneck

All 16 cameras registered, but only 284,204 of 10,961,509 depth-map pixels
(2.59%) remained positive and finite in geometric maps. Photometric maps contain
many preliminary estimates; their nonzero count is not a quality or coverage score.

Geometric fusion defaults require five supporting pixels and a maximum normal
disagreement of 10 degrees. Isolated experiments retained all other options:

| Fusion setting | Points | Median nearest-surface distance | Within 5 cm |
| --- | ---: | ---: | ---: |
| Original: minimum 5, normal 10° | 737 | 1.22 cm | 88.20% |
| Minimum 3, normal 10° | 2,828 | 1.43 cm | 86.14% |
| Minimum 3, normal 30° | 9,663 | 1.67 cm | 85.59% |

The extra points cost accuracy and do not demonstrate a complete room. Neither
experiment is promoted. Increasing the vertex count alone is not a fix.

Distances use camera-derived similarity alignment and Blender's evaluated
authored surfaces. They are **one-way nearest-surface distances**, not coverage,
object identity or forensic accuracy. A wrong point near any surface can score
well. This fixture is being used for parameter development, not independent testing.

## Reproduce the measurements

```text
python demo/analyze_dense_reconstruction.py --workspace data/raw/CASE_ID/dense --output NEW_REPORT.json
python demo/benchmark_reconstruction.py --case CASE_ID --truth demo/generated-rich/truth.json --output CAMERA_REPORT.json
blender --background demo/generated-rich/source-scene.blend --python demo/compare_dense_surfaces.py -- --alignment CAMERA_REPORT.json --cloud CLOUD.ply --output NEW_SURFACE_REPORT.json
```

## Calibration experiment

The renderer used a fixed 24 mm lens, 36 mm sensor width and 960×720 images:
`fx=fy=640, cx=480, cy=360`. Default reconstruction estimated 16 independent
radial cameras. An isolated experiment uses that independently known calibration
while still estimating poses and scene points from images:

```text
python demo/run_calibrated_reconstruction.py --images demo/generated-rich/photos --output NEW_EXPERIMENT_DIRECTORY --intrinsics 640 640 480 360
```

Never use those values for a real camera without its own calibration. The script
refuses an existing output directory and does not write to the application DB.
Camera comparisons split by filename so COLMAP's changing image IDs cannot change
which views are held out. Poses and object positions are never supplied to COLMAP.

### Calibrated result

The fixed-intrinsics experiment recovered all 16 cameras and **219,018 dense
points**, using the original strict fusion defaults (minimum five supporting pixels,
10° normal disagreement). Geometric depth retention increased to 74.61%.
Median nearest authored-surface distance was 0.00484 m; 98.98% of points were
within 0.05 m. These remain synthetic, one-way development measurements, not an
independent forensic certification or a completeness score.

The browser exposes this **separate, read-only experiment** at
`http://localhost:5173/cases/synthetic-calibrated/scene`. It defaults to the
recovered point cloud. The optional Poisson surface has only 5,377 vertices and
omits substantial geometry, so it is not the default. Both selections stay below
the viewport, and geometry selection is disabled during video recording.

The original case's database, detections and PLY are unchanged. The experimental
frame currently has no registered evidence observations. No original evidence
coordinates are copied into a different frame. The scene exposes original photos,
recovered cameras, navigation, measurements and a spatial camera-tour video.

Authentication is required for the experimental manifest, point cloud, mesh and
queries. The scene manifest does not read ground-truth coordinates or the reference
GLB. It does not inherit the synthetic ground truth's metric scale.

### Experimental evidence linkage

The experimental view now reads the imported case's confirmed observations only
when the original source bytes match the experiment's photograph by SHA-256.
Original detection IDs, classes, confidences, bounding boxes and source case/image
IDs remain traceable. Registration uses the existing geometric algorithm against
the selected experimental sparse model; it does not copy source-case coordinates.
No detection, graph or database record is updated.

The current result is one Knife observation (0.664 confidence) in `photo-16.png`.
Its box contains one reconstructed feature; the unchanged minimum is two. The
observation is available for photo review, but has a null 3D position, zero
coordinate confidence and explicit image-plane-fallback status. No marker is
invented and the source model/threshold is unchanged.

The evidence-enabled Chrome check confirmed selectable photo-only evidence,
visible fallback provenance and disabled 3D focus. All 16 camera waypoints still
exported successfully; the latest playable WebM is 45,506,014 bytes, under
`diagnostics/calibrated/browser-evidence/`. No authored reference GLB was requested.
After this integration: 9 targeted backend tests passed; full backend 71 passed /
33 known failures; frontend 48 passed / 11 known failures. Lint and build passed.

### Browser and regression verification

Actual headless Chrome loaded all 219,018 points, displayed the linked original
960×720 image, accepted WASD movement, and exported the complete 16-camera tour.
The captured canvas contained captions. The downloaded
`crime-scene-synthetic-calibrated-flythrough.webm` was 35,905,146 bytes and decoded
at 1044×648. The UI returned to non-recording state and no reference GLB was requested.
Artifacts are under `diagnostics/calibrated/browser-cloud/`.

Final regression run: backend 68 passed / 33 failed; frontend 48 passed / 11 failed.
The known failures remain in the user-preserved older application routes and
Workspace behavior. Targeted diagnostic/calibrated backend tests: 14 passed.
Lint and production build passed. No overall production-readiness claim is made.

## References

COLMAP's [dense reconstruction FAQ](https://colmap.github.io/faq.html) documents
the fusion completeness/noise tradeoff. Command options were also checked against
the installed COLMAP 4.1.1 executable's help output.
