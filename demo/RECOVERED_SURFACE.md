# Coloured recovered surface preview

Open `/cases/synthetic-surface/scene` while signed in. The source case's
interactive scene also links to it. Select Walkthrough, double-click the canvas
for mouse look, use WASD, Shift to move faster, Escape to release the pointer.
Free camera permits Q/E elevation and unlocked orbit/zoom.

This separate ESTIMATED surface comes from the existing calibrated 219,018-point
COLMAP cloud, not the authored Blender room. Poisson meshing (depth 10, trim 5)
produced 1,002,688 faces. Blender decimation retained 150,000 faces / 75,245
vertices and vertex colours for browser display. No original artifacts were
overwritten. Known synthetic intrinsics were used in the source experiment.

It shows a recognisable room but cannot establish complete recovery: Poisson
interpolates gaps; surfaces and object details remain incomplete. Its confidence
is uncalibrated. Existing coverage numbers measure the source points, not this
mesh. The authored room remains a separately labelled reference.

Inputs, output hashes and parameters are recorded in
`generated-rich/diagnostics/surface-20260926/provenance.json` and
`room-display.json`. Serving fails closed if the cloud or display mesh changes.
Reproduce meshing into a NEW directory, then run Blender in background with
`demo/simplify_recovered_surface.py -- --input NEW/room.ply --output NEW/room-display.ply`.

Browser validation: `validation/spatial-1790403147837/` includes screenshots and
results: mesh loaded, first/third/free movement, pointer lock, source photographs,
map and scene query passed without browser errors. Detections were not changed:
the model still misses the schematic handgun and hammer. No labels were fabricated.
