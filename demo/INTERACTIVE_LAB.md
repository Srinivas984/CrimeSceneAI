# Interactive scene laboratory

Open `http://localhost:5173/cases/synthetic-lab/scene` after signing in. This
is explicitly an **authored synthetic ground-truth reference**, not a recovered
crime scene. Use **Open recovered case** to inspect the separate COLMAP result.
Existing cases have an **Enter scene** action in their case menu.

The improved, photograph-derived calibration experiment is at
`http://localhost:5173/cases/synthetic-calibrated/scene` (also linked from the
reference scene). It has 219,018 recovered points and uses the renderer's known
camera intrinsics, but no supplied poses or geometry. It is separate from the
unchanged original case. See `demo/DENSE_DIAGNOSTICS.md` for measured results.

## Controls

- Forensic investigation: select evidence, inspect provenance, open its original
  photo, isolate its marker, and visit registered camera positions.
- Walkthrough: double-click to capture the mouse; WASD moves, Q/E changes height,
  Shift increases speed, Escape releases the mouse. Collision only uses actual
  loaded surfaces; a point cloud is not a solid wall.
- Map: top-down projection shares evidence selection with the 3D view. For
  uncalibrated cases this is an X/Z projection, not a surveyed floor plan.
- Measure: select two points on scene geometry. Real COLMAP cases use arbitrary
  reconstruction units until a user supplies a known-length session reference.
- Playback: play/pause/restart or export a complete captioned WebM. Export starts
  playback automatically. Chrome/MediaRecorder support is required. Downloads go
  to the browser's configured download location. The inspection path is spatial,
  not a chronology of events.
- Notes and measurements are session-only; use Export session notes to retain them.

## Data and architecture

`backend/reconstruction/scene.py` reads persisted evidence, source-image links,
existing COLMAP camera poses, sparse preview and dense geometry. It does not
invent positions for image-plane observations. The authenticated scene manifest
is `/api/cases/{case_id}/scene`. Optional surface generation is an explicit CLI:

```text
python -m backend.reconstruction.scene_geometry --case CASE_ID
```

It derives a surface only from existing dense points; insufficient points may
produce no usable mesh. The frontend lazily loads the scene renderer, initially
shows sparse points, caps cloud rendering at 250,000 points, and disposes geometry
and textures on scene changes. Protected assets use the shared authenticated client.

## Reproducible synthetic input

```text
blender --background --python demo/build_synthetic_scene.py -- --output demo/generated-rich --feature-textures
```

The deterministic Blender scene generates 16 overlapping views of unchanged
objects, known coordinates, and a separate reference GLB. Set
`FORENSIC_DEMO_DIRECTORY` to that output's absolute path before starting the backend.
An explicit authenticated `POST /api/demo/import` uses the existing intake/job
pipeline and writes an idempotency receipt. Reference labels are never inserted
as YOLO detections. Generated artifacts are ignored by Git.

Normal launch uses a Python environment with backend requirements and
`python -m uvicorn backend.app:app --host 127.0.0.1 --port 8000`; run `npm run dev`
inside frontend. This workstation currently uses `.runtime/python311/python.exe`
because the original virtual environment's base interpreter is missing.

## Validation and limitations

`demo/local_browser_check.py --username EXISTING_LOCAL_USERNAME` runs actual
headless Chrome validation using a short-lived local session. Tokens are not
written to artifacts. Screenshots, decoded-video checks, and a downloaded WebM
are stored under `demo/generated/validation`.

`demo/benchmark_reconstruction.py` compares recovered camera centers with synthetic
truth using a similarity fit and held-out camera evaluation. This is not an
object-position accuracy measurement or a certification of forensic reliability.

The first synthetic reconstruction recovered 16 cameras, 576 sparse points and
1,335 dense points, insufficient for a convincing room surface. Its held-out
camera RMSE was 0.023705 m after synthetic similarity alignment. No confirmed
forensic detections survived the unchanged confidence threshold. These outcomes
are retained honestly, not replaced with authored geometry.

The textured second case is `d0d5d6b3-9cb2-4ff0-b2e5-37d4cec457b1`.
Its job completed, recovering 16/16 cameras, 2,358 sparse points and 737 dense
points. One Knife observation passed triage at 0.664 confidence; no evidence
observation had reliable registered coordinates. Camera held-out RMSE improved
to 0.005959 m, but dense coverage remained inadequate. No surface was generated
from this insufficient cloud. This is a pipeline diagnostic, not a successful
full-room reconstruction. The synthetic reference remains separately labelled.

Full regression results at this checkpoint: backend 56 passed / 33 failures (older retained
routes/behavior), frontend 45 passed / 11 failed (older retained Workspace
controls). New scene/benchmark tests: 14 backend passed; scene/recording tests:
9 frontend passed. Lint and production build pass. See `logs/scene-final-*` for
the complete test output. These failures prevent an overall production-ready claim.

Segmentation masks, independently reconstructed object meshes, trajectories,
surveyed scale/gravity, scene coverage and object-position error are unavailable
unless measured. The assistant retrieves recorded metadata; it does not infer
causality. Synthetic object shapes are schematic, not photorealistic evidence.

The user-preserved application entry point still contains legacy public asset
mounts and omits several older routers. The new scene endpoints are protected,
but this does not certify the entire application as production-secure. Existing
full-suite failures must be resolved separately without silently restoring
overwritten application versions.
