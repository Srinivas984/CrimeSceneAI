# crime scene 1 — demonstration handoff

Case: `14c4bff4-9c29-4ca7-8dda-307b33504675`.
Open: `http://127.0.0.1:5173/cases/14c4bff4-9c29-4ca7-8dda-307b33504675/scene`.

## Complete reference walkthrough — 2026-10-05

Open `http://127.0.0.1:5173/cases/showcase-reference/scene`, or select
**Complete Blender reference walkthrough — synthetic** from the case scene.
This uses the complete authored Blender room, NOT photo-recovered geometry.
T001–T004 identify the authored handgun, knife, hammer and synthetic stain;
they are not model detections. The original recovered case remains separate.

Select Walkthrough, double-click inside the scene for mouse look, and use
WASD (Shift for faster movement, Escape to release the mouse). Free camera
also supports Q/E elevation. With the mouse released, scroll to zoom and drag
to orbit. Camera/photo buttons open rendered source views. Objects without
detection-linked photos cannot open a fabricated detection view.

Use **Open recovered case** to return to the actual reconstruction. Its
missing surfaces and detector failures remain disclosed; do not present the
complete reference room as proof of successful photogrammetry or YOLO accuracy.
Latest backend suite: 164 passed. Browser checks verified geometry loading,
authorship disclosure, reference selection and movement with no page errors.

## Earlier recovered-case verification

- 56 synthetic Blender photographs; 56 recovered cameras, 19,233 sparse points.
- COLMAP dense fusion: 1,143,726 points. Estimated surface: 75,331 vertices /
  150,000 faces. Authored GLB was NOT substituted for recovered geometry.
- Real headless Chrome: surface rendering, WASD movement, mouse pointer lock,
  wheel zoom, source-photo comparison, video export and return from recording.
- Latest WebM: 959,631 bytes, browser-decoded 615×648 video.
- PDF endpoint: HTTP 200, 8,471 bytes. Content/layout not independently reviewed.
- Case/graph/relationships/flythrough APIs: HTTP 200. Unauthenticated cloud: 401.
- Proof and files: `validation/completed-case-1790555968450/`.

## Demo steps

1. Sign in and open the scene URL above.
2. Select Walkthrough; double-click the canvas for mouse look. Use WASD, Shift
   for faster movement, Escape to release the mouse. Free camera adds Q/E.
3. With the pointer released, drag to orbit or scroll to zoom.
4. Use the registered viewpoint list to compare original source images.
5. Select Playback / video then Export as Video. The downloaded WebM is the
   browser artifact, not a server-generated MP4.
6. Use Workspace & reports for the case data and report.

Camera markers now start hidden to prevent 56 labels obscuring the room; the
Cameras layer toggle restores them. Evidence layers can also be toggled.

## Required disclosure / remaining limitations

This is a synthetic photogrammetry demonstration with known renderer intrinsics.
It is NOT a real crime scene. Reconstruction has incomplete walls and distorted
surfaces. Poisson interpolation does not prove recovery of unobserved areas.
COLMAP coordinates remain uncalibrated in the case viewer; no centimetre accuracy
or complete collision enclosure is claimed.

YOLO produced 23 observations: 5 above threshold (3 Gun, 2 Knife), plus 18
low-confidence observations retained for audit. These are NOT five physical
objects and are not independently verified identifications. Hammer predictions
were below threshold. Some displayed locations may represent background features
or false detections. All five accepted observations have geometric associations,
not proof of correct object localization. Production weights were not changed.

Rule-based investigation was generated. The initial optional LLM narrative was
BLOCKED with `unlinked_observation_count_claim=knife`. After adding per-record
observation phrasing in prompt v6, one explicit live regeneration completed and
passed the unchanged validator (finish_reason=stop, reasoning_tokens=31,
completion_tokens=312). The validated narrative is cached for this case. This
does not independently verify the provider's interpretation or object identities.
The local backend was restarted with v6; startup succeeded on port 8000. Logs:
`logs/narrative-v6-backend.stderr.log` and `.stdout.log`. Backend regression
suite after this prompt change: 143 passed. Do not present the demo as fully
validated.

Original experiment retained; reconstructed case artifacts were derived in a new
case directory. Pre-import SQLite backup:
`.demo-checkpoints/crime-scene-1-20260927-223521/forensic.db`.
Do NOT restore the entire database over later case changes without reviewing them.
