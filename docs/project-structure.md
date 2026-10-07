# Project Structure

```text
CrimeSceneAI/
├── backend/
│   ├── ai/
│   │   └── reasoning/                # Grounded deterministic and optional-provider Investigator
│   ├── analysis/                     # Reconstruction/evidence analysis helpers
│   ├── api/
│   │   ├── auth.py                   # Login, registration, refresh, and protected-route support
│   │   ├── assets.py                 # Authenticated raw, processed, and point-cloud asset delivery
│   │   ├── datasets.py               # Dataset Manager API
│   │   ├── intelligence.py           # Evidence Graph and flythrough API
│   │   ├── investigator.py           # Grounded Investigator API
│   │   ├── jobs.py                   # Persistent processing-job API
│   │   ├── reconstruction_intelligence.py
│   │   ├── analytics.py
│   │   ├── cases.py
│   │   └── upload.py
│   ├── config/                       # Runtime settings and evidence-class configuration
│   ├── database/                     # SQLModel engine and session helpers
│   ├── detection/                    # YOLO model loading and detection integration
│   ├── evidence/
│   │   └── graph/                    # Evidence nodes, relationships, statistics, timeline, flythrough
│   ├── jobs/                         # Queue, worker, retry, cancellation, and status tracking
│   ├── ml/                           # ML-related integration helpers
│   ├── models/                       # Case, Image, Detection, Reconstruction, Dataset, Graph, Job, User models
│   ├── reconstruction/               # COLMAP orchestration and reconstruction intelligence
│   ├── repositories/                 # Database query layer
│   ├── reports/                      # ReportLab PDF generation
│   ├── scene/                        # Scene-related helpers
│   ├── services/                     # Upload, case, dataset, validation, auth, and evaluation workflows
│   └── app.py                        # FastAPI application, routers, and job recovery lifecycle
├── frontend/
│   ├── src/
│   │   ├── app/                      # Router and route wrappers
│   │   ├── assets/                   # Bundled frontend assets
│   │   ├── components/               # Shared UI primitives and layout pieces
│   │   ├── constants/                # Routes, navigation, and statuses
│   │   ├── features/
│   │   │   ├── datasets/             # Dataset Manager UI
│   │   │   ├── intelligence/         # Evidence Graph UI
│   │   │   ├── investigator/         # Grounded Investigator UI
│   │   │   ├── reconstruction/       # Reconstruction intelligence UI
│   │   │   └── workspace/            # PLY viewer, flythrough, and browser WebM export
│   │   ├── layouts/                  # Landing and dashboard layouts
│   │   ├── pages/                    # Route-level page components
│   │   ├── services/api/             # Axios client and authenticated API modules
│   │   ├── styles/                   # Color, type, spacing design tokens
│   │   └── test/                     # Vitest and Testing Library coverage
│   ├── Dockerfile                    # Multi-stage Vite/nginx image
│   └── nginx.conf                    # SPA nginx configuration
├── alembic/                          # Versioned SQLite schema migrations
├── docs/                             # Repository documentation
├── models/
│   └── evidence_yolov8.pt            # Local production forensic detector path (generated/provisioned)
├── tests/                            # pytest API and service coverage
├── training/                         # Local dataset analysis, training, evaluation, export, and benchmark tools
├── data/                             # Runtime-generated local data; not source assets
│   ├── database/                     # SQLite database
│   ├── raw/                          # Non-public uploaded images and COLMAP workspaces
│   ├── public/                       # Generated processed images and point clouds
│   └── datasets/                     # Dataset Manager imports
├── .github/workflows/ci.yml          # GitHub Actions checks
├── .env.example                      # Deployment environment template
├── docker-compose.yml                # Frontend and backend orchestration
└── README.md                         # Project entry point
```

## Backend

`backend/` follows route → service → repository flow for most application workflows. The API layer owns authentication, validation, response handling, and protected asset delivery. Services coordinate storage and processing; repositories isolate database access; models define SQLModel tables and migrations preserve schema evolution.

The Evidence Graph is implemented in `backend/evidence/graph/`. It persists evidence nodes, spatial relationships, clusters, statistics, and factual processing timeline data. `backend/ai/reasoning/` consumes those structures for deterministic evidence-grounded reasoning and optional configured providers. It does not contain an LSTM or an event-sequence prediction model.

`backend/jobs/` provides the durable in-process queue used by upload intake. It tracks YOLO detection, COLMAP reconstruction, Evidence Graph construction, AI investigation, and report-preparation stages for a single-node deployment.

Key implemented module paths include:

- `backend/ai/reasoning/`
- `backend/evidence/graph/`
- `backend/models/dataset.py`
- `backend/api/datasets.py`
- `backend/api/intelligence.py`
- `backend/api/investigator.py`
- `backend/api/reconstruction_intelligence.py`

## Frontend

`frontend/src/` is organized by UI responsibility. Shared design-system elements remain under `components/`; domain-specific UI stays under `features/`; pages compose those modules and call isolated API services instead of Axios directly.

The workspace feature loads protected PLY assets, displays Evidence Graph and Investigator information, and provides an evidence-grounded flythrough. Its WebM export captures the browser's WebGL canvas only; it is not a crime-scene video ingestion feature.

Key feature paths include:

- `frontend/src/features/intelligence/`
- `frontend/src/features/investigator/`
- `frontend/src/features/reconstruction/`
- `frontend/src/features/workspace/`

## Training and model assets

`training/` contains local-only training and evaluation tools. The production detector path is `models/evidence_yolov8.pt`: a YOLOv8n model initialized with COCO-pretrained weights and fine-tuned on the custom Roboflow crime-scene dataset. COCO is not the forensic training dataset.

The original export had 4,463 images; the leakage-safe cleaned dataset used for final training/evaluation has 3,921 images and 13 forensic classes. Generated datasets, runs, checkpoints, and large model artifacts are ignored by Git.

## Assets and generated files

- `data/raw/` stores uploaded source images and COLMAP working files; it is private.
- `data/public/processed/` stores annotated detector output.
- `data/public/point-clouds/` stores generated `fused.ply` files.
- Browser clients access these files only through authenticated `/api/assets/` endpoints; `data/public/` is backend storage, not a browser static mount.
- `frontend/dist/` is generated by Vite and should not be edited manually.
- Browser-created WebM flythroughs are downloaded to the user's configured download location and are not stored by the backend.

## Tests and deployment

`tests/` uses a temporary data directory and substitutes costly detector calls, so backend tests do not modify local runtime data. `frontend/src/test/` contains Vitest and Testing Library coverage.

Docker files build the FastAPI and Vite/nginx services. `docker-compose.yml` persists backend data in the `forensic_data` volume. `.env.example` files document configuration, and `.github/workflows/ci.yml` runs backend tests plus frontend lint, tests, and production build checks.

Related documents: [architecture](architecture.md), [API reference](api.md), and [demo guide](demo-guide.md).
