# Detection recovery preview — 2026-10-06

Open the separately preserved preview case:

- [Storyboard](http://127.0.0.1:5173/cases/c2014e28-36cb-4ed6-ad17-c0c9f3c5c14f/storyboard)
- [Reconstructed scene](http://127.0.0.1:5173/cases/c2014e28-36cb-4ed6-ad17-c0c9f3c5c14f/scene)

The original Crime scene 1 case and production YOLO weights were not replaced.
This preview contains model predictions on the 56 synthetic Blender photographs,
not projected Blender object labels. GroundingDINO separate-prompt predictions
were retained where a joint-prompt prediction agreed on class and box overlap.
This same-model agreement is not independent confirmation. The filter was
developed on this scene and is not an independent generalization benchmark.

At the unchanged 0.55 score threshold, the local label comparison reports 32
handgun, 32 knife and 17 hammer true-positive observations, with no weapon false
positives at IoU 0.5. These 81 observations are not 81 distinct physical objects.
Scores are uncalibrated. Missed weapon labels remain (11 handgun, 16 knife,
27 hammer). Stain detection remains unreliable and was not imported as evidence.
The normal upload detector has not been switched to this experimental model.

## Storyboard registration fix

The graph response omitted `detection_id`, although the frontend joins cards to
graph nodes using that field. Consequently the storyboard reported unregistered
evidence despite persisted reconstructed coordinates. Graph serialization now
includes this existing database field; no migration or registration-threshold
change was needed. Regression: `test_graph_serialization_preserves_detection_join_key`.

Browser verification: `validation/detection-recovery-1791304431335/results.json`.
All 81 boxes and registration badges were checked; 56 cameras were returned,
the PDF endpoint returned HTTP 200, and no browser page errors were recorded.
Visual proof: `validation/detection-recovery-1791304431335/hammer.png`.

## Limitations and provenance

The preview copies the existing photo-recovered geometry without improving it.
Walls and other surfaces remain incomplete. Registered evidence positions are
ESTIMATED, not measured ground truth. The two-observation registration minimum
is unchanged. Metric scale is unknown. Authored Blender reference geometry is
a separate view, not a reconstruction result or detector output.

Import receipt and pre-import database backup: `detection-recovery-20261006/`.
Prediction report: `../training/experiments/grounding-agreement-20261006/report.json`.
The scale-recovery YOLO experiment also completed, but its remaining false
positives and misses were not acceptable for replacing production weights.
