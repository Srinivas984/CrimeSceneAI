# Demo Guide

This guide outlines a concise five-to-ten-minute product demonstration. Use only authorized, non-sensitive image evidence and add approved screenshots or recordings before publishing portfolio material.

## Current scope

The current implementation accepts crime-scene photographs/images. Crime-scene video ingestion and LiDAR/scanning-based ingestion are planned future extensions. The WebM flythrough feature exports a visualization of an already reconstructed scene; it does not ingest or analyse source video.

## Screenshot placeholders

| Demo area | Suggested capture | What to show |
| --- | --- | --- |
| Dashboard | `dashboard-overview.png` | Live case totals, job status, and system health. |
| Dataset Manager | `dataset-manager.png` | Dataset validation, class distribution, and evidence classes. |
| Upload page | `upload-evidence.png` | Image selection, upload summary, and queued processing state. |
| YOLO detections | `detection-output.png` | Annotated output and stored forensic evidence objects. |
| Evidence Graph | `evidence-graph.png` | Evidence nodes, spatial relationships, and statistics. |
| AI Investigator | `investigator-panel.png` | Grounded observations, cited evidence, and limitations. |
| 3D viewer | `point-cloud-viewer.png` | Dense PLY cloud, grid, axes, point count, and reset camera. |
| Flythrough export | `flythrough-export.png` | Grounded caption, progress, recording state, and WebM export. |
| PDF report | `case-report.pdf` | Case metadata, evidence, reconstruction, and grounded investigation content. |

## Suggested demo flow

### 1. Upload crime-scene images — 60 seconds

- State that the implemented input is crime-scene photographs/images.
- Open **Upload Evidence** and select a small, valid set of distinct overlapping images.
- Explain client-side selection and server-side MIME, extension, size, and Pillow validation.

### 2. Show background processing — 45 seconds

- Show that upload intake returns a case and persistent job rather than waiting for all work to finish.
- Review job progress and its persisted stages.
- Explain that the single-node worker processes YOLO detection, reconstruction, Evidence Graph, Investigator, and report preparation stages.

### 3. Review forensic YOLO detection — 45 seconds

- Open the completed case in the workspace.
- Show detected evidence classes, confidence values, source images, and annotated outputs.
- Explain that the production model is a custom forensic YOLOv8n model initialized from COCO-pretrained weights and fine-tuned on the custom crime-scene dataset. COCO is not the forensic training dataset.

### 4. Explain COLMAP reconstruction — 60 seconds

- Show the completed reconstruction status and registered images.
- Explain the classical computer-vision stages: feature extraction, matching, mapping, undistortion, stereo, and fusion.
- Use a completed case built from five or more distinct overlapping photographs.

### 5. Inspect the Evidence Graph — 45 seconds

- Open the **Intelligence** tab.
- Show persisted evidence nodes, deterministic spatial relationships, clusters, statistics, and factual processing timeline.
- Clarify that these relationships and timeline entries do not prove real-world event chronology or causality.

### 6. Demonstrate the AI Investigator — 45 seconds

- Open the **AI Investigator** tab and generate a briefing.
- Show supporting evidence IDs, relationship IDs, confidence, alternative interpretations, and evidence gaps.
- Explain that the default fallback is deterministic and evidence-grounded; optional OpenAI, Ollama, or compatible local providers use the same structured input and grounding validation.

### 7. Inspect the point cloud — 45 seconds

- Return to the workspace viewer.
- Demonstrate orbit, zoom, pan, grid, axes, point count, and **Reset camera**.
- Point out that the PLY is loaded through an authenticated backend asset endpoint.

### 8. Run the evidence-grounded flythrough — 30 seconds

- Wait for the flythrough route to load, then select **Play flythrough**.
- Show waypoint progress, evidence class, and grounded caption.
- Clarify that the deterministic route is spatially ordered from persisted Evidence Graph data, not an asserted real-world event sequence.

### 9. Export the WebM flythrough — 30 seconds

- Select **Export as Video**. It restarts the flythrough and captures only the browser's WebGL canvas.
- The recorded canvas includes the point cloud, current evidence class, grounded caption, and waypoint progress; it does not capture unrelated browser UI.
- The browser downloads `crime-scene-<case-id>-flythrough.webm` to its configured download location. This is a client-generated artifact, not a server-side video or MP4 pipeline.
- MediaRecorder and WebM codec support vary by browser. Convert a downloaded WebM locally if needed:

  ```bash
  ffmpeg -i crime-scene-<case-id>-flythrough.webm -c:v libx264 -pix_fmt yuv420p crime-scene-<case-id>-flythrough.mp4
  ```

### 10. Generate a report — 30 seconds

- Use **Download Report** and review case metadata, evidence, reconstruction information, and available grounded investigation content.

## Demo preparation checklist

- Use only authorized and non-sensitive image data.
- Use a valid multi-view scene dataset for reconstruction; duplicate images will not produce a COLMAP model.
- Confirm `COLMAP_EXECUTABLE` before the demonstration.
- Start the backend and frontend before the demo.
- Use a browser with WebGL canvas capture and MediaRecorder if demonstrating WebM export.
- Redact case names, image content, file metadata, and downloaded video artifacts when publishing screenshots.

For setup instructions, see the [README](../README.md). For route details, see the [API reference](api.md).
