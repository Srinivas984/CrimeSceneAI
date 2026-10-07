# Architecture

## Implemented scope

CrimeSceneAI currently accepts crime-scene photographs/images. A queued, single-node processing workflow performs forensic object detection, optional dense reconstruction, evidence intelligence, and reporting. Crime-scene video ingestion and LiDAR/scanning-based ingestion are future extensions.

The browser can export a WebM flythrough of a reconstructed scene. That is a client-generated visualization output, not crime-scene video input or ingestion.

```mermaid
flowchart LR
  Images[Crime-scene images] --> Intake[Authenticated upload intake]
  Intake --> DB[(SQLite)]
  Intake --> Queue[Persistent in-process job queue]
  Queue --> YOLO[Forensic YOLOv8 detection]
  YOLO --> COLMAP[COLMAP reconstruction]
  COLMAP --> Graph[Evidence Graph]
  Graph --> Reasoning[Deterministic grounding / optional LLM]
  Reasoning --> Reports[PDF reports]
  Graph --> Workspace[Point-cloud workspace and flythrough]
  Workspace --> WebM[Browser WebM export]
```

## High-level design

The React/Vite frontend communicates with FastAPI through authenticated JSON and multipart endpoints. FastAPI owns persistence, processing jobs, generated assets, and report generation. Evidence images and point clouds are served through authenticated asset endpoints rather than direct filesystem or public static routes.

```mermaid
flowchart TB
  Browser[Authenticated investigator browser]
  Frontend[React / Vite frontend]
  API[FastAPI application]
  DB[(SQLite)]
  Worker[Durable in-process worker]
  Assets[Protected evidence and reconstruction assets]

  Browser --> Frontend
  Frontend -->|Bearer-authenticated requests| API
  API --> DB
  API --> Worker
  Worker --> DB
  API --> Assets
  Frontend -->|Authenticated asset requests| API
```

## Backend architecture

| Layer | Responsibility |
| --- | --- |
| `backend/api/` | Authenticated FastAPI routes, request parsing, response models, and HTTP errors. |
| `backend/services/` | Upload intake, cases, datasets, evaluation, and workflow coordination. |
| `backend/jobs/` | Persistent job state, worker execution, progress, cancellation, retry, and recovery. |
| `backend/repositories/` | Database access for cases, graph data, datasets, investigations, jobs, and evaluations. |
| `backend/models/` | SQLModel persistence models and relationships. |
| `backend/detection/` | Forensic YOLO model loading and annotated-image output. |
| `backend/reconstruction/` | COLMAP orchestration and PLY publication. |
| `backend/evidence/graph/` | Persisted evidence nodes, spatial relationships, clusters, statistics, and factual timeline data. |
| `backend/ai/reasoning/` | Grounded deterministic reasoning, provider integration, prompt construction, and safety validation. |
| `backend/reports/` | PDF report rendering. |
| `backend/config/` | Environment-backed paths, CORS, upload constraints, authentication, and COLMAP configuration. |

### Detection model

The production model path is `models/evidence_yolov8.pt`. It uses the YOLOv8n architecture, initialized from COCO-pretrained YOLOv8n weights and fine-tuned on the custom Roboflow crime-scene dataset imported through the Dataset Manager. COCO is the transfer-learning initialization, not the forensic training dataset.

The original dataset export had 4,463 images. Leakage-safe cleaning produced a 3,921-image final training/evaluation dataset with 13 forensic classes. If the custom production model is unavailable, the backend falls back to generic `yolov8n.pt`, whose class ontology is COCO rather than the forensic training labels.

### Reasoning architecture

The system does not implement an LSTM event-sequence prediction model. The Evidence Graph turns persisted detections into nodes and deterministic spatial relationships. The Investigator consumes only the persisted graph nodes, relationships, statistics, and factual processing timeline.

```mermaid
flowchart LR
  Detections[Persisted detections] --> Graph[Evidence Graph]
  Graph --> Rules[Deterministic evidence-grounded rules]
  Graph --> Provider[Optional OpenAI / Ollama / local compatible provider]
  Rules --> Validation[Grounding and safety validation]
  Provider --> Validation
  Validation --> Briefing[Investigator briefing]
```

The deterministic rules fallback is available without an external provider. Optional providers are configured as OpenAI, Ollama, or a local compatible endpoint. All valid Investigator statements cite structured evidence and relationship IDs. The factual timeline describes processing events only; it does not establish real-world event chronology, causality, identity, guilt, or legal conclusions.

### Computer-vision distinction

- **Deep learning:** forensic YOLOv8n detection and the optional LLM provider.
- **Classical computer vision:** COLMAP feature extraction, matching, mapping, undistortion, stereo, and fusion.
- **Graph-based deterministic reasoning:** Evidence Graph construction, spatial statistics, relationships, and deterministic Investigator fallback.

## Upload and processing pipeline

```mermaid
sequenceDiagram
  participant UI as Upload page
  participant API as POST /api/upload
  participant DB as SQLite
  participant Queue as Job manager
  participant Worker as Worker
  participant YOLO as YOLOv8
  participant COLMAP as COLMAP

  UI->>API: authenticated multipart image files
  API->>API: validate MIME, extension, size, and Pillow payload
  API->>DB: persist case, images, and job stages
  API->>Queue: enqueue job
  API-->>UI: 201 case ID and job ID
  Queue->>Worker: run persisted job
  Worker->>YOLO: detect evidence and persist detections
  Worker->>COLMAP: reconstruct when image requirements are met
  Worker->>DB: persist reconstruction, graph, investigation, and progress
```

The worker stages are YOLO detection, reconstruction, Evidence Graph, AI investigation, and report preparation. Jobs persist status and stage progress so a single-node deployment can recover or report failure without holding the upload request open.

## COLMAP reconstruction flow

```mermaid
flowchart TD
  Images[Distinct overlapping images] --> Feature[feature_extractor]
  Feature --> Match[exhaustive_matcher]
  Match --> Mapper[mapper]
  Mapper --> Sparse[sparse/0 model]
  Sparse --> Undistort[image_undistorter]
  Undistort --> Stereo[patch_match_stereo]
  Stereo --> Fusion[stereo_fusion]
  Fusion --> PLY[dense/fused.ply]
  PLY --> Assets[Authenticated point-cloud asset]
  Assets --> Viewer[Workspace PLY viewer]
```

For qualifying image sets, the backend calls COLMAP through `COLMAP_EXECUTABLE`. On success it persists reconstruction paths and serves `fused.ply` through the authenticated asset API.

## Evidence intelligence and visualization

1. The workspace loads a completed case and its reconstruction metadata.
2. The Evidence Graph exposes nodes, relationships, statistics, clusters, and factual timeline data.
3. `PointCloudViewer` loads the authenticated PLY asset with `PLYLoader`, centers geometry, and renders points with grid, axes, orbit controls, reset camera, loading, and error states.
4. The flythrough endpoint produces a deterministic spatial waypoint order from persisted graph data. It is explicitly not real-world event chronology.
5. The browser can capture the WebGL canvas—including the grounded in-canvas caption layer—as a WebM download when MediaRecorder support is available.

## Protected asset access

Raw evidence, processed images, and point clouds remain on backend storage. The authenticated asset routes under `/api/assets/` validate the requested location before serving files. Direct filesystem paths and the SQLite database are not browser-accessible.

## PDF generation flow

```mermaid
flowchart LR
  Request[Authenticated report request] --> CaseService[Case service]
  CaseService --> Detail[Case detail and investigation]
  Detail --> ReportLab[ReportLab document]
  ReportLab --> PDF[PDF attachment response]
```

The report includes the case summary, evidence, image list, reconstruction summary, and available grounded Investigator content. See [API reference](api.md) and [project structure](project-structure.md) for related details.
