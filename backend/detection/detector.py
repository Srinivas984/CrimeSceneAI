import json
import logging
from pathlib import Path

from ultralytics import YOLO

from backend.config.settings import BASE_DIRECTORY, FORENSIC_DETECTION_DEDUPLICATION_IOU, PROCESSED_DIRECTORY, is_low_confidence_detection
from backend.detection.deduplication import deduplicate_same_image_detections

logger = logging.getLogger("forensic.detector")
EVIDENCE_MODEL_PATH = BASE_DIRECTORY / "models" / "evidence_yolov8.pt"
FALLBACK_MODEL_PATH = BASE_DIRECTORY / "yolov8n.pt"


def _load_model():
    if EVIDENCE_MODEL_PATH.is_file():
        logger.info("Loading forensic evidence model from %s", EVIDENCE_MODEL_PATH)
        return YOLO(str(EVIDENCE_MODEL_PATH))
    logger.warning("Forensic evidence model not found at %s; using COCO fallback %s", EVIDENCE_MODEL_PATH, FALLBACK_MODEL_PATH)
    return YOLO(str(FALLBACK_MODEL_PATH))


# Load one compatible model for the server process. A trained forensic model can
# be installed at models/evidence_yolov8.pt without changing application code.
model = _load_model()


def detect_objects(image_path: str, image_id: str):
    """
    Runs YOLO object detection on an image.
    Saves the annotated image in data/processed.
    Returns detected objects.
    """

    results = model(image_path)

    PROCESSED_DIRECTORY.mkdir(parents=True, exist_ok=True)

    annotated_filename = f"{image_id}{Path(image_path).suffix.lower()}"
    annotated_path = PROCESSED_DIRECTORY / annotated_filename

    results[0].save(filename=str(annotated_path))

    detections = []

    for box in results[0].boxes:
        cls = int(box.cls[0])
        conf = float(box.conf[0])
        coordinates = [round(float(value), 2) for value in box.xyxy[0].tolist()]

        stored_confidence = round(conf, 3)
        detections.append({
            "class": model.names[cls],
            "confidence": stored_confidence,
            "low_confidence": is_low_confidence_detection(stored_confidence),
            "bbox": json.dumps(coordinates),
        })

    detections = deduplicate_same_image_detections(detections, FORENSIC_DETECTION_DEDUPLICATION_IOU)
    return {
        "processed_image": f"/assets/processed/{annotated_filename}",
        "detections": detections
    }
