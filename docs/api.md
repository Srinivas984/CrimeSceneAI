# API Reference

Base URL in local development: `http://localhost:8000`

All JSON responses use standard FastAPI serialization. Timestamps are ISO 8601 strings. The upload endpoint accepts `multipart/form-data`.

## Endpoint summary

| Method | Route | Purpose |
| --- | --- | --- |
| `GET` | `/` | API identity response. |
| `GET` | `/health` | Service health check. |
| `POST` | `/api/upload` | Validate, persist, and process evidence images. |
| `GET` | `/api/cases` | List case summaries. |
| `GET` | `/api/cases/{case_id}` | Fetch one case with images, detections, and reconstruction. |
| `GET` | `/api/cases/{case_id}/report` | Download a PDF report. |
| `GET` | `/assets/processed/{filename}` | Serve a public processed evidence image. |
| `GET` | `/assets/point-clouds/{case_id}/fused.ply` | Serve a public dense point cloud. |

## `GET /`

**Purpose:** identify the API service.

**Success:** `200 OK`

```json
{
  "message": "Forensic Intelligence Platform API"
}
```

```bash
curl http://localhost:8000/
```

## `GET /health`

**Purpose:** lightweight health check for local tooling and deployment probes.

**Success:** `200 OK`

```json
{
  "status": "healthy"
}
```

```bash
curl http://localhost:8000/health
```

## `POST /api/upload`

**Purpose:** upload one or more forensic evidence images. Each file is validated, saved using a generated storage name, processed by detection, and persisted with its case metadata.

**Request:** `multipart/form-data` with one or more `files` fields.

```bash
curl -X POST http://localhost:8000/api/upload \
  -F "files=@evidence-01.jpg;type=image/jpeg" \
  -F "files=@evidence-02.jpg;type=image/jpeg"
```

**Success:** `201 Created`

```json
{
  "message": "Upload completed successfully",
  "case_id": "9f82a5c5-0000-0000-0000-000000000000",
  "images_uploaded": 2,
  "detections": [
    {
      "image": "evidence-01.jpg",
      "objects": [
        {
          "class": "chair",
          "confidence": 0.91,
          "bbox": "[10.0, 20.0, 30.0, 40.0]"
        }
      ],
      "processed_image": "/assets/processed/image-id.jpg"
    }
  ],
  "reconstruction": null
}
```

**Status codes:**

| Code | Meaning |
| --- | --- |
| `201` | Evidence intake completed. |
| `422` | Invalid MIME type, extension, filename, file count, file size, or image payload. |
| `500` | Detection, persistence, or reconstruction processing failed unexpectedly. |

PNG and JPEG are accepted. A request may contain at most 20 files and each file must be at most 10 MB. A qualifying five-or-more-image upload may include a reconstruction record with status `COMPLETED` or `FAILED`.

## `GET /api/cases`

**Purpose:** list cases in descending creation order.

```bash
curl http://localhost:8000/api/cases
```

**Success:** `200 OK`

```json
[
  {
    "id": "case-id",
    "title": "Case 9f82a5c5",
    "description": "Crime Scene Upload",
    "status": "UPLOADED",
    "image_count": 2,
    "created_at": "2026-07-30T12:00:00Z",
    "updated_at": "2026-07-30T12:00:00Z"
  }
]
```

## `GET /api/cases/{case_id}`

**Purpose:** retrieve case metadata, image records, detection records, and reconstruction metadata.

```bash
curl http://localhost:8000/api/cases/case-id
```

**Success:** `200 OK`

```json
{
  "case": { "id": "case-id", "title": "Case title", "status": "COMPLETED", "image_count": 5 },
  "images": [
    { "id": "image-id", "file_name": "evidence.jpg", "file_type": "image/jpeg", "file_size": 12345 }
  ],
  "detections": [
    { "id": "detection-id", "object_name": "chair", "confidence": 0.91, "processed_image": "/assets/processed/image-id.jpg" }
  ],
  "reconstruction": {
    "status": "COMPLETED",
    "point_cloud_path": "/assets/point-clouds/case-id/fused.ply"
  }
}
```

**Status codes:**

| Code | Meaning |
| --- | --- |
| `200` | Case found. |
| `404` | No case exists for `case_id`. |

Internal filesystem paths are intentionally omitted from the serialized response.

## `GET /api/cases/{case_id}/report`

**Purpose:** generate and download the case's PDF report.

```bash
curl -OJ http://localhost:8000/api/cases/case-id/report
```

**Success:** `200 OK`

- `Content-Type: application/pdf`
- `Content-Disposition: attachment; filename="case_{case_id}_report.pdf"`

**Status codes:**

| Code | Meaning |
| --- | --- |
| `200` | PDF report generated. |
| `404` | No case exists for `case_id`. |
| `500` | Report generation failed. |

## Public asset routes

The backend serves generated assets only from these public namespaces:

| Route | Content | Status codes |
| --- | --- | --- |
| `/assets/processed/{filename}` | Annotated YOLO output image. | `200`, `404` |
| `/assets/point-clouds/{case_id}/fused.ply` | Dense fused PLY point cloud. | `200`, `404` |

Raw uploads, database files, and internal reconstruction paths are not public routes.

See [architecture documentation](architecture.md) for request processing details.

## Authentication

All case, dataset, intelligence, job, report, and asset routes require a bearer access token. Obtain tokens with `POST /api/auth/login` using `{ "username": "...", "password": "..." }`; refresh them with `POST /api/auth/refresh`, and discard them with `POST /api/auth/logout`. Roles are `ADMIN`, `INVESTIGATOR`, and `VIEWER`.

## Processing jobs

| Method | Route | Purpose |
| --- | --- | --- |
| `GET` | `/api/jobs` | Paginated processing-job registry. |
| `GET` | `/api/jobs/{job_id}` | Current status, stages, logs, and metrics. |
| `POST` | `/api/jobs/{job_id}/cancel` | Request cancellation at the next safe stage boundary. |
| `DELETE` | `/api/jobs/{job_id}` | Delete a terminal job record. |

Uploads create jobs automatically and return `job_id`; arbitrary job creation is intentionally rejected to preserve the evidence-intake chain.

## Datasets and intelligence

Authenticated Dataset routes are available under `/api/datasets` for registry, import, validation, deletion, and evidence-class lookup. Completed cases expose `/graph`, `/relationships`, `/statistics`, `/timeline`, `/investigate`, and `/reconstruction-intelligence` under `/api/cases/{case_id}`. The graph endpoint returns persisted nodes, relationships, statistics, and timeline together; consumers should use that aggregate response when all four are required.

Processed images and point clouds are available only through authenticated `/api/assets/processed/{filename}` and `/api/assets/point-clouds/{case_id}/fused.ply` routes.
