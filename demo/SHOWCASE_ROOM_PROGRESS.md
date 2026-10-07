# New 360-degree synthetic room — 2026-09-27

This is an authored synthetic recreation, NOT a recovered real crime scene or a
faithful recovery of the hidden parts of the approved AI concept image.

Current source: `showcase-room-20260927-v4/source-scene.blend`.
Earlier v1–v3 previews are preserved, not promoted. V3 exposed two handgun variants
inside one downloaded asset; v4 retains only variant A and omits detached accessories.

The camera plan contains 32 surrounding room views plus 24 nearer evidence views.
Render resolution: 1440×1080, 48 Cycles samples, NVIDIA OptiX. The scene has one
handgun prop, one knife, one hammer, simulated blood stain and no body. Labels in
`truth.json` are authoring metadata, not detector predictions.

CC0 textured props/furniture are from Poly Haven. Exact source URLs and checksums
are in `showcase-assets/*/provenance.json` and `showcase-assets/sources.json`.
Procedural wall/fabric details do not all export to glTF; the rendered photographs
and the interactive authored reference need separate visual checks.

Pipeline command:

```
.runtime/python311/python.exe -m demo.run_showcase_pipeline --root demo/showcase-room-20260927-v4
```

The pipeline renders missing views, verifies the complete image set, hashes every
input, then runs COLMAP in a NEW `reconstruction/` folder. It supplies known
synthetic intrinsics (1120,1120,720,540), never truth camera poses or object geometry.
`pipeline.json`, `render.log`, and `colmap.log` record live progress and failures.
Completion of rendering is not completion of reconstruction. Dense recovery,
coverage, detector accuracy, registration and browser walkthrough remain to verify.

No new database case has been created, no existing case artifacts overwritten,
and the production YOLO checkpoint remains unchanged. Do not call this demo-ready
or photorealistic until the output has been inspected and approved.

Regression checks this session: 143 backend tests passed; 66 frontend tests passed;
frontend lint and build passed. The experimental view's default low-confidence
filter has targeted coverage; audit observations are retained rather than deleted.
