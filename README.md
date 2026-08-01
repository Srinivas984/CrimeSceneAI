# Forensic Intelligence Platform

A full-stack forensic investigation workspace for ingesting scene imagery, detecting evidence, reconstructing dense point clouds, reviewing cases, and generating formal PDF reports.

> This project is intended for authorized investigative, academic, and laboratory use only.

## Contents

- [Key features](#key-features)
- [Technology stack](#technology-stack)
- [Architecture](#architecture)
- [Installation and local development](#installation-and-local-development)
- [Docker setup](#docker-setup)
- [Environment variables](#environment-variables)
- [Tests and CI](#tests-and-ci)
- [Production build](#production-build)
- [COLMAP reconstruction](#colmap-reconstruction)
- [Reports](#reports)
- [Troubleshooting](#troubleshooting)
- [Documentation](#documentation)

## Key features

- Case registry with live case, image, detection, and reconstruction records.
- Evidence image validation, secure storage names, and multi-file upload support.
- YOLO-backed object detection with persisted bounding-box evidence.
- COLMAP sparse-to-dense reconstruction pipeline and public PLY point-cloud assets.
- Three.js / React Three Fiber workspace viewer with orbit controls, grid, axes, point count, and camera reset.
- PDF forensic case reports.
- React/Vite frontend, FastAPI backend, SQLite persistence, Docker deployment files, and automated CI checks.
- JWT authentication with Admin, Investigator, and Viewer roles; evidence assets are authenticated API resources.
- Durable single-node processing jobs for non-blocking evidence intake, reconstruction progress, recovery, and cancellation.

## Technology stack

| Area | Technology |
| --- | --- |
| Frontend | React, Vite, React Router, Tailwind CSS |
| 3D viewer | Three.js, React Three Fiber, PLYLoader |
| Backend | FastAPI, SQLModel, Uvicorn |
| Database | SQLite |
| Computer vision | Ultralytics YOLO, Pillow, OpenCV |
| Reconstruction | COLMAP |
| Reports | ReportLab |
| Quality | pytest, Vitest, Testing Library, GitHub Actions |

## Architecture

The browser talks to FastAPI for all case data and generated assets. FastAPI persists metadata in SQLite, runs detection and reconstruction services, and exposes only processed images and public point clouds.

```mermaid
flowchart LR
  UI[React / Vite] --> API[FastAPI]
  API --> DB[(SQLite)]
  API --> YOLO[YOLO detection]
  API --> COLMAP[COLMAP]
  API --> PDF[ReportLab PDF]
  API --> Assets[Processed images and PLY assets]
  UI --> Assets
```

See [architecture documentation](docs/architecture.md) for component, data-flow, and database details. See [project structure](docs/project-structure.md) for the repository layout.

## Installation and local development

### Prerequisites

- Python 3.11+
- Node.js 22+
- npm
- COLMAP, only when running dense reconstruction

### Backend

```bash
python -m venv venv
venv\Scripts\activate
python -m pip install -r backend/requirements.txt -r backend/requirements-dev.txt
uvicorn backend.app:app --reload --host 127.0.0.1 --port 8000
```

On macOS/Linux, activate the virtual environment with `source venv/bin/activate`.

### Frontend

```bash
cd frontend
npm ci
npm run dev
```

The frontend defaults to `http://localhost:5173`; the API defaults to `http://localhost:8000`.

## Docker setup

1. Copy `.env.example` to `.env` and update deployment values.
2. Ensure `COLMAP_EXECUTABLE` is available inside the backend container if reconstruction is required.
3. Start the application:

```bash
docker compose up --build
```

Open the frontend at `http://localhost:8080` and the API at `http://localhost:8000`. The named `forensic_data` volume persists the SQLite database, processed images, and generated point clouds.

COLMAP is deliberately not bundled because its installation is platform-specific. Read [COLMAP reconstruction](#colmap-reconstruction) before enabling it in a container.

## Environment variables

Copy `.env.example` to `.env` for Docker deployment. Local frontend and backend examples are also available in `frontend/.env.example` and `backend/.env.example`.

| Variable | Used by | Purpose |
| --- | --- | --- |
| `VITE_API_BASE_URL` | Frontend build | Public FastAPI base URL embedded in the Vite build. |
| `CORS_ALLOWED_ORIGINS` | Backend | Comma-separated allowed browser origins. |
| `COLMAP_EXECUTABLE` | Backend | Path to a COLMAP executable reachable by the backend process. |
| `FORENSIC_DATA_DIRECTORY` | Backend/tests | Optional data directory override; tests use a temporary location automatically. |

Do not commit local `.env` files.

## Tests and CI

Run the backend suite from the repository root:

```bash
python -m pytest -q
```

Run frontend checks:

```bash
cd frontend
npm run lint
npm run test
npm run build
```

The [CI workflow](.github/workflows/ci.yml) runs these backend and frontend checks on every push and pull request. Tests use temporary data and do not modify the production SQLite database or generated assets.

## Processing jobs

`POST /api/upload` stores validated evidence and returns a case ID and processing job ID immediately. The in-process, database-backed worker runs detection, reconstruction, evidence intelligence, investigation, and report preparation with persisted stage progress. Configure `JOB_MAX_CONCURRENT_RECONSTRUCTIONS` to bound concurrent workers. Use `GET /api/jobs/{job_id}` to poll progress; the Upload page polls every two seconds.

## Production build

Build the frontend bundle locally:

```bash
cd frontend
npm run build
```

The output is written to `frontend/dist/`. For container deployment, use `docker compose up --build`; nginx serves the production build.

## COLMAP reconstruction

Uploads containing five or more distinct, overlapping images trigger the existing reconstruction workflow:

1. `feature_extractor`
2. `exhaustive_matcher`
3. `mapper`
4. `image_undistorter`
5. `patch_match_stereo`
6. `stereo_fusion`

Successful output is copied to `/assets/point-clouds/{case_id}/fused.ply` and is loaded by the workspace viewer. COLMAP must be installed and the configured executable must be callable by the backend. In Docker, this means providing a compatible binary inside the backend container and setting its in-container path.

## Reports

## Forensic YOLO model preparation

The platform first looks for a validated forensic model at `models/evidence_yolov8.pt`. If it is absent, the backend logs a warning and safely falls back to the bundled `yolov8n.pt` COCO model.

No dataset or model is included in the repository. Place a validated YOLO dataset under `training/datasets/forensic-evidence/`, then use the explicit commands in [training/README.md](training/README.md) to train, evaluate, export, and install `best.pt` as `models/evidence_yolov8.pt`. Restart FastAPI after installing the weights.

Use the **Download Report** action in a workspace, or request:

```text
GET /api/cases/{case_id}/report
```

The response is an `application/pdf` attachment containing case metadata, evidence summary, image list, reconstruction summary, and detection table. See [API documentation](docs/api.md).

## Troubleshooting

| Symptom | Check |
| --- | --- |
| Frontend cannot reach the API | Confirm `VITE_API_BASE_URL`, backend port `8000`, and `CORS_ALLOWED_ORIGINS`. |
| Upload returns `422` | Use PNG/JPEG, a safe filename, a valid image payload, fewer than 21 files, and files at or below 10 MB. |
| Reconstruction fails | Provide five or more distinct, overlapping photos and confirm `COLMAP_EXECUTABLE` is callable. |
| Workspace has no point cloud | Reconstruction must complete and produce `fused.ply`; check the case reconstruction status. |
| Docker starts but reconstruction fails | COLMAP is not part of the images; mount/provision a compatible binary and configure its container path. |

## Known limitations

- Reconstruction runs synchronously during qualifying uploads; large scenes can block the upload request.
- Dense reconstruction requires a valid multi-view photo set and a platform-compatible COLMAP installation.
- Authentication, authorization, and multi-user collaboration are not implemented.
- Automated browser tests do not execute real WebGL rendering or a real COLMAP/YOLO inference run.

## Future roadmap

- Background job processing and reconstruction progress updates.
- Authentication, role-based access control, and audit trails.
- Broader evidence formats and richer metadata.
- Mesh viewing, annotations, and report templates.
- Production database and object-storage adapters.

## Documentation

- [Architecture](docs/architecture.md)
- [API reference](docs/api.md)
- [Project structure](docs/project-structure.md)
- [Demo guide](docs/demo-guide.md)

## License

License placeholder — choose and add an open-source license appropriate for the intended distribution.

## Author

Author placeholder — add maintainer name, affiliation, and contact details.
