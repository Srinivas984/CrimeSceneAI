# CrimeSceneAI - Forensic Intelligence Platform

A full-stack forensic investigation workspace for ingesting crime-scene photographs, detecting evidence, reconstructing dense point clouds, reviewing cases, and generating formal PDF reports.

The current implementation accepts image evidence only. Crime-scene video ingestion and LiDAR/scanning-based ingestion are planned future extensions. The workspace can export a reconstructed-scene flythrough as WebM; that browser-side output is not video ingestion.

> This project is intended for authorized investigative, academic, and laboratory use only.

## Contents

- [Key features](#key-features)
- [Technology stack](#technology-stack)
- [Architecture](#architecture)
- [Project structure](#project-structure)
- [Using the application](#using-the-application)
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
- Custom forensic YOLOv8n object detection with persisted bounding-box evidence and a safe COCO-initialized fallback.
- COLMAP sparse-to-dense reconstruction pipeline and authenticated PLY point-cloud assets.
- Evidence Graph spatial analysis, deterministic evidence-grounded reasoning, and optional OpenAI, Ollama, or compatible local LLM providers.
- Three.js / React Three Fiber workspace viewer with orbit controls, grid, axes, point count, camera reset, and an evidence-grounded flythrough with browser WebM export.
- PDF forensic case reports.
- Dataset Manager support for YOLO, COCO, Pascal VOC, and custom JSON dataset archives.
- React/Vite frontend, FastAPI backend, SQLite persistence, Docker deployment files, and automated CI checks.
- JWT authentication with Admin, Investigator, and Viewer roles; evidence assets are authenticated API resources.
- Durable single-node processing jobs for non-blocking evidence intake, reconstruction progress, recovery, and cancellation.
- Interactive scene exploration, spatial queries, and an evidence storyboard.
- Cross-view evidence entity linking with coordinate provenance and confidence review.
- Optional cited evidence narratives with language support, injury geometry observations, and evaluation analytics.

## Technology stack

| Area | Technology |
| --- | --- |
| Frontend | React, Vite, React Router, Tailwind CSS |
| 3D viewer | Three.js, React Three Fiber, PLYLoader |
| Backend | FastAPI, SQLModel, Uvicorn |
| Database | SQLite |
| Deep learning | Custom forensic YOLOv8n; optional OpenAI, Ollama, or compatible local LLM provider |
| Classical computer vision | COLMAP |
| Evidence reasoning | Persisted Evidence Graph and deterministic grounding rules |
| Reports | ReportLab |
| Quality | pytest, Vitest, Testing Library, GitHub Actions |

## Architecture

The browser talks to FastAPI for all case data and generated assets. FastAPI persists metadata in SQLite, runs detection and reconstruction services, and serves processed images and point clouds through authenticated asset endpoints.

```mermaid
flowchart LR
  UI[React / Vite] --> API[FastAPI]
  API --> DB[(SQLite)]
  API --> YOLO[Forensic YOLOv8 detection]
  API --> COLMAP[COLMAP classical reconstruction]
  API --> Graph[Evidence Graph and grounded reasoning]
  API --> PDF[ReportLab PDF]
  API --> Assets[Authenticated processed images and PLY assets]
```

See [architecture documentation](docs/architecture.md) for component, data-flow, and database details. See [project structure](docs/project-structure.md) for the repository layout.

## Installation and local development

### Prerequisites

- Python 3.11+
- Node.js 22+
- npm
- COLMAP, only when running dense reconstruction

### Backend

Run backend commands from the repository root. First copy `.env.example` to `.env` if you do not already have a configuration, then edit these settings:

```dotenv
JWT_SECRET_KEY=replace-with-a-long-random-secret
BOOTSTRAP_ADMIN_USERNAME=admin
BOOTSTRAP_ADMIN_PASSWORD=replace-with-your-own-password
CORS_ALLOWED_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
AI_PROVIDER=rules
EVIDENCE_NARRATIVE_PROVIDER=disabled
```

The backend automatically loads the root `.env`; existing process environment variables take precedence. `backend/.env.example` is a reference and is not loaded automatically. Ensure `models/evidence_yolov8.pt` or the generic fallback `yolov8n.pt` is available before starting the server.

```bash
python -m venv venv
.\venv\Scripts\Activate.ps1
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

Copy `frontend/.env.example` to `frontend/.env` if needed and confirm `VITE_API_BASE_URL=http://localhost:8000`. Interactive API documentation is at `http://localhost:8000/docs`, with the OpenAPI schema at `/openapi.json`. Check `/health` for storage and COLMAP readiness.

## Project structure

```text
CrimeSceneAI/
  backend/          API routes, services, database models, processing jobs
    ai/             Grounded investigator and narrative services
    detection/      YOLO inference and detection deduplication
    evidence/       Evidence graph, registration, entity linking
    reconstruction/ COLMAP pipeline, geometry, spatial queries
    reports/        PDF generation
  frontend/         React application and Three.js viewers
  tests/            Backend and processing regression tests
  training/         Training, evaluation, label audits, dataset cleanup
  demo/             Capture guides, reference scenes, validation tools
  docs/             Architecture, API, project, and demo documentation
  alembic/          Database migration definitions
  models/           Local forensic weights, when installed
  data/             Database, uploads, datasets, generated assets
```

Weights, photographs, datasets, and generated scene artifacts may need to be supplied locally; a source checkout does not guarantee these assets are present.

## Using the application

1. Sign in with your configured bootstrap administrator credentials, or register an Investigator or Viewer account. Public registration cannot create administrators.
2. Open **Upload** and select JPEG or PNG photographs: 1-20 images per upload, up to 10 MiB per image.
3. Follow the processing job, then open the case workspace to review images, detections, confidence flags, evidence relationships, and reconstruction status.
4. Explore the point cloud, interactive scene, and spatial queries when artifacts are available. Review coordinate provenance before interpreting placements as measured positions.
5. Review the Investigator briefing, storyboard, and optional narrative. Download the PDF report or export a browser flythrough where supported.

For reconstruction, provide at least five distinct, overlapping photographs of one static scene. A practical capture set is 8-12 sharp photographs with consistent lighting and physical camera movement. See [demo/README.md](demo/README.md) for the capture plan.

The Dataset Manager imports and validates archives. Training is a separate command-line workflow; importing a dataset does not automatically train or replace the detector.

## Docker setup

1. Copy `.env.example` to `.env` and update deployment values.
2. Ensure `COLMAP_EXECUTABLE` is available inside the backend container if reconstruction is required.
3. Start the application:

```bash
docker compose up --build
```

Open the frontend at `http://localhost:8080` and the API at `http://localhost:8000`. The named `forensic_data` volume persists the SQLite database, processed images, and generated point clouds.

COLMAP is deliberately not bundled because its installation is platform-specific. Read [COLMAP reconstruction](#colmap-reconstruction) before enabling it in a container.

The current Compose file forwards only `COLMAP_EXECUTABLE` and `CORS_ALLOWED_ORIGINS` to the backend. Add `env_file: .env` to the backend service or explicit environment mappings for JWT, bootstrap credentials, and AI settings before using authenticated container workflows. Compose variable substitution alone does not forward every setting into containers.

The backend image includes the generic `yolov8n.pt` fallback, but does not copy `models/`, `demo/`, or the root `.env`. Mount or copy required custom weights and demo assets explicitly. The Linux container requires a Linux-compatible COLMAP installation.

## Environment variables

Copy `.env.example` to `.env` for Docker deployment. Local frontend and backend examples are also available in `frontend/.env.example` and `backend/.env.example`.

| Variable | Used by | Purpose |
| --- | --- | --- |
| `VITE_API_BASE_URL` | Frontend build | Public FastAPI base URL embedded in the Vite build. |
| `CORS_ALLOWED_ORIGINS` | Backend | Comma-separated allowed browser origins. |
| `COLMAP_EXECUTABLE` | Backend | Path to a COLMAP executable reachable by the backend process. |
| `FORENSIC_DATA_DIRECTORY` | Backend/tests | Optional data directory override; tests use a temporary location automatically. |
| `JWT_SECRET_KEY` | Backend | Required authentication signing secret. |
| `BOOTSTRAP_ADMIN_USERNAME`, `BOOTSTRAP_ADMIN_PASSWORD` | Backend | Initial administrator credentials; changes do not reset an existing account. |
| `JWT_ACCESS_TOKEN_MINUTES`, `JWT_REFRESH_TOKEN_DAYS` | Backend | Token lifetimes; defaults 30 minutes and 7 days. |
| `JOB_MAX_CONCURRENT_RECONSTRUCTIONS`, `JOB_MAX_RETRIES` | Backend | Concurrency and retry limits; defaults 1 and 2. |
| `FORENSIC_DETECTION_MIN_CONFIDENCE` | Backend | Low-confidence review threshold; default `0.55`. |
| `FORENSIC_DETECTION_DEDUPLICATION_IOU` | Backend | Same-image deduplication threshold; default `0.70`. |
| `ENTITY_LINK_DISTANCE_METERS` | Backend | Spatial linking distance; default `0.15`. |
| `AI_PROVIDER` | Investigator | `rules`, `openai`, `ollama`, or `local`. |
| `OPENAI_API_KEY`, `AI_OPENAI_MODEL`, `AI_OPENAI_BASE_URL` | AI services | Optional compatible endpoint credentials and model configuration. |
| `AI_OLLAMA_BASE_URL`, `AI_OLLAMA_MODEL` | Investigator | Optional Ollama endpoint and model. |
| `AI_LOCAL_BASE_URL`, `AI_LOCAL_MODEL`, `AI_LOCAL_API_KEY` | Investigator | Optional local compatible provider settings. |
| `EVIDENCE_NARRATIVE_PROVIDER` | Narrative | `openai` or `disabled`. |
| `EVIDENCE_NARRATIVE_OPENAI_MODEL`, `EVIDENCE_NARRATIVE_OPENAI_BASE_URL` | Narrative | Separate narrative model and endpoint. |
| `EVIDENCE_NARRATIVE_REASONING_EFFORT` | Narrative | `low`, `medium`, or `high`; default `low`. |

Do not commit local `.env` files.

Investigator and narrative settings are separate: `AI_PROVIDER=rules` does not disable the narrative provider. Use `EVIDENCE_NARRATIVE_PROVIDER=disabled` for local operation without narrative model calls.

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

## Forensic YOLO model preparation

The production detector path is `models/evidence_yolov8.pt`. It uses the YOLOv8n architecture, initialized from COCO-pretrained YOLOv8n weights and fine-tuned on the custom Roboflow crime-scene dataset imported through the Dataset Manager. COCO is the transfer-learning initialization, not the forensic training dataset.

The original training export contained 4,463 images. Leakage analysis produced a 3,921-image cleaned dataset for final training and evaluation. That training dataset has 13 forensic classes. The broader configurable evidence-class registry can map additional aliases at runtime.

If `models/evidence_yolov8.pt` is absent, the backend logs a warning and safely falls back to `yolov8n.pt` using its generic COCO class ontology.

Use the explicit commands in [training/README.md](training/README.md) to train, evaluate, export, and install `best.pt` as `models/evidence_yolov8.pt`. Restart FastAPI after installing the weights.

## Reasoning and investigation scope

The Investigator is not an LSTM or a real-world event-sequence prediction model. It works from persisted Evidence Graph nodes, relationships, statistics, and factual processing timeline data. The default deterministic rules fallback produces cited, evidence-grounded observations and limitations. When configured, the same structured input can be sent to an OpenAI, Ollama, or compatible local provider; grounding and safety validation remain enforced.

The factual processing timeline records system events such as upload, detection, reconstruction, and graph completion. It does not establish the chronology, causality, identity, guilt, or legal significance of real-world events.

## Reports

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
| Login returns `503` | Set `JWT_SECRET_KEY` in the backend environment and restart the API. |
| Bootstrap login fails | Confirm credentials; environment changes do not reset an existing user's password. |
| Detector shows generic object classes | Install validated forensic weights and restart the API. |
| Narrative generation fails | Check its separate endpoint, model, and key, or disable the provider. |
| Demo assets return `404` | Generate or supply the matching artifacts using the relevant demo guide. |

## Known limitations

- The single-node background worker has bounded concurrency; large reconstruction jobs can remain queued or run for a long time.
- Dense reconstruction requires a valid multi-view photo set and a platform-compatible COLMAP installation.
- The Evidence Graph currently derives spatial relationships from persisted detections and image geometry; it does not establish real-world chronology or causality.
- Image ingestion is implemented. Crime-scene video ingestion and LiDAR/scanning ingestion are future work; WebM flythrough export is an output feature only.
- Automated browser tests do not execute real WebGL rendering or a real COLMAP/YOLO inference run.

## Future roadmap

- Crime-scene video and LiDAR/scanning evidence ingestion.
- Multi-node processing and production object-storage adapters.
- Richer evidence metadata and reviewer workflows.
- Broader mesh reconstruction, annotations, and customizable report templates.
- Production database and object-storage adapters.

## Documentation

- [Architecture](docs/architecture.md)
- [API reference](docs/api.md)
- [Project structure](docs/project-structure.md)
- [Demo guide](docs/demo-guide.md)

## License

The repository currently has an empty LICENSE file. No open-source license terms have been declared; add the intended license before distribution.

## Author

Maintainer name, affiliation, and contact details have not yet been specified.
