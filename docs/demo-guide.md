# Demo Guide

This guide outlines a concise five-to-ten-minute product demonstration. Add approved screenshots or recordings when preparing a portfolio, presentation, or project submission.

## Screenshot placeholders

Use the following labels as placeholders. Store approved captures in a documentation asset directory before linking them in public materials.

| Demo area | Suggested capture | What to show |
| --- | --- | --- |
| Dashboard | `dashboard-overview.png` | Live case totals, operational status, and recent activity. |
| Case management | `case-registry.png` | Search, filters, statuses, and the enterprise case table. |
| Upload page | `upload-evidence.png` | Multi-image selection, upload summary, queue, and progress. |
| YOLO detections | `detection-output.png` | Annotated output plus stored evidence objects. |
| Workspace | `workspace-case-detail.png` | Case metadata, images, detections, and reconstruction status. |
| 3D viewer | `point-cloud-viewer.png` | Dense PLY cloud, grid, axes, point count, and reset camera. |
| PDF report | `case-report.pdf` | Cover, evidence summary, image list, and detection table. |
| Docker startup | `docker-compose-startup.png` | Successful frontend/backend container startup. |

## Suggested demo flow

### 1. Introduce the platform — 30 seconds

- State the authorized forensic investigation use case.
- Open the dashboard and identify the API-backed operational view.

### 2. Review the case registry — 60 seconds

- Navigate to **Cases**.
- Demonstrate search, status filtering, and case details available through the workspace.

### 3. Upload evidence — 90 seconds

- Open **Upload Evidence**.
- Select a small valid PNG/JPEG set.
- Explain client-side selection, server-side validation, detection processing, and the upload queue.

### 4. Review detections — 60 seconds

- Open the created case in the workspace.
- Show original evidence metadata, detected object classes, confidence values, and annotated images.

### 5. Explain reconstruction — 90 seconds

- Use a completed case created from five or more distinct, overlapping photographs.
- Show the reconstruction status and the public point-cloud path.
- Demonstrate point-cloud inspection: orbit, zoom, grid, axes, point count, and reset camera.

### 6. Generate a report — 60 seconds

- Use **Download Report**.
- Open the PDF and point out case metadata, evidence summary, image list, reconstruction information, and detection table.

### 7. Explain deployment and quality — 30 seconds

- Show `docker compose up --build` setup.
- Mention backend pytest, frontend Vitest/lint/build checks, and the GitHub Actions workflow.

## Demo preparation checklist

- Use only authorized and non-sensitive image data.
- Use a valid multi-view scene dataset for reconstruction; duplicate images will not produce a COLMAP model.
- Confirm `COLMAP_EXECUTABLE` before the demonstration.
- Start the backend and frontend before recording.
- Prepare one completed case and one failed/validation example if explaining error handling.
- Redact case names, image content, and file metadata when publishing screenshots.

For setup instructions, see the [README](../README.md). For route details, see the [API reference](api.md).
