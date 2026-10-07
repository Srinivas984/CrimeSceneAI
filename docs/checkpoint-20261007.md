# Approved checkpoint — 2026-10-07

This source checkpoint includes the Workspace, interactive scene controls,
Evidence Storyboard, narrative and injury analysis, protected assets, migrations,
regression tests, Blender demo scripts, and detector evaluation tools.

The Dense viewer can load the case-local `dense/fused.ply` when a published cloud
is absent. The graph response includes `detection_id` so storyboard cards retain
their 3D registration links. The complete Blender reference walkthrough is linked
from Reconstruction Intelligence for the original showcase case and its recovery
preview when their matching local receipts and reference model are present.

## Local artifacts

Case databases, evidence photographs, downloaded/trained model weights, Blender
assets, recovered meshes/clouds, and evaluation outputs remain on the development
machine and are excluded from this source commit. A fresh clone needs the model
and artifact setup described in README.md and the demo documentation to reproduce
the existing populated cases and complete rendered reference view.

Earlier Git commits contain historical case data; removing their tracking in this
checkpoint does not remove them from Git history. The GitHub repository for this
checkpoint is private. No history rewrite or local data deletion was performed.

## Verified behavior

Local browser report `demo/validation/detection-recovery-1791335096558/results.json`
checks 81 detection boxes and storyboard registration badges, 56 camera poses,
HTTP 200 for the cloud and PDF, and Dense rendering of 1,143,726 points.
`demo/validation/showcase-reference-1791335053967/results.json` checks the complete
authored reference view, walking movement, and original photo loading.

These reports and screenshots are local artifacts. Registered evidence positions
remain estimates. The photo-recovered room mesh remains incomplete; the complete
Blender reference view displays authored synthetic geometry.
