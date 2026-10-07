import os
from pathlib import Path


BASE_DIRECTORY = Path(__file__).resolve().parents[2]


def _load_environment_file() -> None:
    environment_file = BASE_DIRECTORY / ".env"
    if not environment_file.is_file():
        return

    for line in environment_file.read_text(encoding="utf-8").splitlines():
        value = line.strip()
        if not value or value.startswith("#") or "=" not in value:
            continue

        key, setting = value.split("=", 1)
        os.environ.setdefault(key.strip(), setting.strip().strip('"').strip("'"))


_load_environment_file()


DATA_DIRECTORY = Path(os.getenv("FORENSIC_DATA_DIRECTORY", BASE_DIRECTORY / "data"))
RAW_DIRECTORY = DATA_DIRECTORY / "raw"
PUBLIC_DIRECTORY = DATA_DIRECTORY / "public"
PROCESSED_DIRECTORY = PUBLIC_DIRECTORY / "processed"
POINT_CLOUD_DIRECTORY = PUBLIC_DIRECTORY / "point-clouds"
DATABASE_DIRECTORY = DATA_DIRECTORY / "database"
DATASETS_DIRECTORY = DATA_DIRECTORY / "datasets"
EVIDENCE_CLASSES_FILE = BASE_DIRECTORY / "backend" / "config" / "evidence_classes.json"

ALLOWED_IMAGE_TYPES = {"image/jpeg": ".jpg", "image/png": ".png"}
MAX_UPLOAD_FILES = 20
MAX_UPLOAD_FILE_BYTES = 10 * 1024 * 1024
MAX_DATASET_ARCHIVE_BYTES = 500 * 1024 * 1024
MAX_REQUEST_BYTES = 25 * 1024 * 1024
MAX_ZIP_ENTRIES = 10_000
MAX_ZIP_COMPRESSION_RATIO = 100
MAX_ZIP_EXTRACTED_BYTES = 500 * 1024 * 1024

JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", "")
JWT_ACCESS_TOKEN_MINUTES = int(os.getenv("JWT_ACCESS_TOKEN_MINUTES", "30"))
JWT_REFRESH_TOKEN_DAYS = int(os.getenv("JWT_REFRESH_TOKEN_DAYS", "7"))
BOOTSTRAP_ADMIN_USERNAME = os.getenv("BOOTSTRAP_ADMIN_USERNAME", "admin")
BOOTSTRAP_ADMIN_PASSWORD = os.getenv("BOOTSTRAP_ADMIN_PASSWORD", "")
JOB_MAX_CONCURRENT_RECONSTRUCTIONS = int(os.getenv("JOB_MAX_CONCURRENT_RECONSTRUCTIONS", "1"))
JOB_MAX_RETRIES = int(os.getenv("JOB_MAX_RETRIES", "2"))
FORENSIC_DETECTION_MIN_CONFIDENCE = float(os.getenv("FORENSIC_DETECTION_MIN_CONFIDENCE", "0.55"))
FORENSIC_DETECTION_DEDUPLICATION_IOU = float(os.getenv("FORENSIC_DETECTION_DEDUPLICATION_IOU", "0.70"))
# 15 cm avoids merging distinct hand-held evidence while tolerating small multi-view 3D registration variance.
ENTITY_LINK_DISTANCE_METERS = float(os.getenv("ENTITY_LINK_DISTANCE_METERS", "0.15"))
# "openai" denotes the portable OpenAI-compatible Chat Completions protocol. It may
# target OpenAI itself or a compatible endpoint such as Groq via the base URL below.
EVIDENCE_NARRATIVE_PROVIDER = os.getenv("EVIDENCE_NARRATIVE_PROVIDER", "openai").strip().lower()
EVIDENCE_NARRATIVE_OPENAI_MODEL = os.getenv("EVIDENCE_NARRATIVE_OPENAI_MODEL", os.getenv("AI_OPENAI_MODEL", "")).strip()
EVIDENCE_NARRATIVE_OPENAI_BASE_URL = os.getenv("EVIDENCE_NARRATIVE_OPENAI_BASE_URL", os.getenv("AI_OPENAI_BASE_URL", "https://api.openai.com/v1")).rstrip("/")
EVIDENCE_NARRATIVE_REASONING_EFFORT = os.getenv("EVIDENCE_NARRATIVE_REASONING_EFFORT", "low").strip().lower()

if not 0 <= FORENSIC_DETECTION_MIN_CONFIDENCE <= 1:
    raise RuntimeError("FORENSIC_DETECTION_MIN_CONFIDENCE must be between 0 and 1")

if not 0 <= FORENSIC_DETECTION_DEDUPLICATION_IOU <= 1:
    raise RuntimeError("FORENSIC_DETECTION_DEDUPLICATION_IOU must be between 0 and 1")

if ENTITY_LINK_DISTANCE_METERS <= 0:
    raise RuntimeError("ENTITY_LINK_DISTANCE_METERS must be greater than zero")

if EVIDENCE_NARRATIVE_PROVIDER not in {"openai", "disabled"}:
    raise RuntimeError("EVIDENCE_NARRATIVE_PROVIDER must be one of: openai, disabled")

if EVIDENCE_NARRATIVE_REASONING_EFFORT not in {"low", "medium", "high"}:
    raise RuntimeError("EVIDENCE_NARRATIVE_REASONING_EFFORT must be one of: low, medium, high")


def is_low_confidence_detection(confidence: float) -> bool:
    """Classify a persisted detector confidence without changing its value."""
    return float(confidence) < FORENSIC_DETECTION_MIN_CONFIDENCE


def get_colmap_executable() -> str:
    executable = os.getenv("COLMAP_EXECUTABLE")
    if not executable:
        raise RuntimeError("COLMAP_EXECUTABLE is not configured")

    return executable


def get_cors_origins() -> list[str]:
    origins = os.getenv("CORS_ALLOWED_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173")
    return [origin.strip() for origin in origins.split(",") if origin.strip()]
