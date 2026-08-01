# Architecture

## High-level design

The Forensic Intelligence Platform is a single-page React application backed by a FastAPI service. The backend owns persistence, evidence processing, generated assets, and report generation. The browser accesses generated files through the backend's public asset routes rather than direct filesystem paths.

```mermaid
flowchart TB
  Browser[Investigator browser]
  Frontend[React / Vite frontend]
  API[FastAPI application]
  DB[(SQLite)]
  Detector[YOLO detector]
  Reconstruction[COLMAP reconstruction]
  Reports[ReportLab]
  PublicAssets[Processed images and point clouds]

  Browser --> Frontend
  Frontend -->|JSON and multipart requests| API
  API --> DB
  API --> Detector
  API --> Reconstruction
  API --> Reports
  API --> PublicAssets
  Frontend -->|public asset URLs| PublicAssets
```

## Backend architecture

| Layer | Responsibility |
| --- | --- |
| `backend/api/` | FastAPI routes, request parsing, response models, HTTP errors. |
| `backend/services/` | Case serialization and evidence upload orchestration. |
| `backend/repositories/` | Database access for cases, images, detections, and reconstruction records. |
| `backend/models/` | SQLModel persistence models and relationships. |
| `backend/detection/` | YOLO invocation and processed-image output. |
| `backend/reconstruction/` | COLMAP command pipeline and PLY publication. |
| `backend/reports/` | PDF report rendering. |
| `backend/config/` | Environment-backed paths, CORS, upload constraints, and COLMAP configuration. |

FastAPI mounts only `/assets/processed` and `/assets/point-clouds`. Raw uploads and the SQLite database remain outside public static routes.

## Frontend architecture

The frontend uses route-level pages, layouts, reusable shared components, and feature-specific modules.

```mermaid
flowchart LR
  Routes[Router] --> Layouts[Landing and dashboard layouts]
  Layouts --> Pages[Pages]
  Pages --> Features[Feature components]
  Pages --> Services[API services]
  Services --> API[FastAPI]
  Features --> Viewer[React Three Fiber viewer]
```

- `components/common/` contains reusable presentation primitives.
- `features/` groups domain UI for dashboard, cases, upload, and workspace.
- `services/api/` isolates Axios calls from UI components.
- `features/workspace/PointCloudViewer.jsx` loads public PLY assets using Three.js and React Three Fiber.

## Database schema overview

```mermaid
erDiagram
  CASES ||--o{ IMAGES : contains
  CASES ||--o{ DETECTIONS : records
  CASES ||--o| RECONSTRUCTIONS : has
  IMAGES ||--o{ DETECTIONS : produces

  CASES {
    string id PK
    string title
    string status
    int image_count
    datetime created_at
    datetime updated_at
  }
  IMAGES {
    string id PK
    string case_id FK
    string file_name
    string file_path
    string file_type
    int file_size
  }
  DETECTIONS {
    string id PK
    string case_id FK
    string image_id FK
    string object_name
    float confidence
    string bbox
  }
  RECONSTRUCTIONS {
    string id PK
    string case_id FK
    string status
    string sparse_path
    string dense_path
    string point_cloud_path
  }
```

`file_path`, sparse paths, and dense paths are internal values. API serialization exposes only approved public processed-image and point-cloud URLs.

## Upload pipeline

```mermaid
sequenceDiagram
  participant UI as Upload page
  participant API as POST /api/upload
  participant Service as Upload service
  participant DB as SQLite
  participant YOLO as YOLO

  UI->>API: multipart files[]
  API->>Service: validated uploads
  Service->>Service: MIME, extension, size, Pillow checks
  Service->>DB: create case and image records
  Service->>YOLO: detect each image
  YOLO-->>Service: objects and processed image path
  Service->>DB: persist detection records
  Service-->>API: upload result
  API-->>UI: case and detection response
```

The service generates a secure storage filename and preserves the original filename only as metadata.

## YOLO detection flow

1. The upload service writes a validated source image to the case's raw directory.
2. `detect_objects` invokes the loaded Ultralytics YOLO model.
3. The annotated image is written to the public processed-assets directory.
4. Each bounding box is persisted as a `Detection` record.
5. The API returns class, confidence, bounding box, and public processed-image URL.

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
  PLY --> Public[Public point-cloud copy]
  Public --> Viewer[Workspace PLY viewer]
```

For uploads with at least five images, the backend calls COLMAP through `COLMAP_EXECUTABLE`. On success, it persists the completed reconstruction and exposes `/assets/point-clouds/{case_id}/fused.ply`.

## PDF generation flow

```mermaid
flowchart LR
  Request[GET case report] --> CaseService[Case service]
  CaseService --> Detail[Case detail model]
  Detail --> ReportLab[ReportLab document]
  ReportLab --> PDF[PDF attachment response]
```

The report contains the case summary, evidence summary, image list, reconstruction summary, and detection table.

## Three.js visualization flow

1. Workspace loads a selected case through `GET /api/cases/{case_id}`.
2. The backend response provides `reconstruction.point_cloud_path` only when it is a valid public asset URL.
3. `PointCloudViewer` converts the path to an API asset URL and loads it with `PLYLoader`.
4. The viewer centers the geometry and renders points with grid and axes helpers.
5. Orbit controls, reset camera, point count, suspense loading, and retryable error handling support inspection.

See [API reference](api.md) and [project structure](project-structure.md) for related details.
