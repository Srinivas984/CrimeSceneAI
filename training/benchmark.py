"""Run a deterministic, inference-only baseline for a local YOLO dataset."""

import argparse
import json
import random
import time
from collections import Counter
from pathlib import Path


IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}


def main() -> None:
    parser = argparse.ArgumentParser(description="Benchmark the current fallback YOLO model without training")
    parser.add_argument("--dataset", required=True, help="Dataset root containing image files")
    parser.add_argument("--sample-size", type=int, default=20, choices=range(1, 51))
    parser.add_argument("--seed", type=int, default=20260801)
    args = parser.parse_args()

    dataset_root = Path(args.dataset).resolve()
    model_path = Path(__file__).resolve().parents[1] / "yolov8n.pt"
    images = sorted(path for path in dataset_root.rglob("*") if path.is_file() and path.suffix.lower() in IMAGE_EXTENSIONS)
    if not images:
        raise SystemExit("No supported image files were found")
    if not model_path.is_file():
        raise SystemExit(f"Fallback model is missing: {model_path}")

    sample = random.Random(args.seed).sample(images, min(args.sample_size, len(images)))
    from ultralytics import YOLO

    model = YOLO(str(model_path))
    started_at = time.perf_counter()
    confidences: list[float] = []
    class_counts: Counter[str] = Counter()
    per_image_detection_counts: list[int] = []
    for image_path in sample:
        result = model(str(image_path), verbose=False)[0]
        count = 0
        for box in result.boxes:
            confidence = float(box.conf[0])
            class_name = str(model.names[int(box.cls[0])])
            confidences.append(confidence)
            class_counts[class_name] += 1
            count += 1
        per_image_detection_counts.append(count)
    duration_seconds = time.perf_counter() - started_at

    print(json.dumps({
        "model": str(model_path.name),
        "sample_size": len(sample),
        "seed": args.seed,
        "total_detected_objects": sum(per_image_detection_counts),
        "average_confidence": round(sum(confidences) / len(confidences), 6) if confidences else 0.0,
        "inference_duration_seconds": round(duration_seconds, 4),
        "average_inference_milliseconds": round(duration_seconds * 1000 / len(sample), 2),
        "detection_frequency_per_image": round(sum(per_image_detection_counts) / len(sample), 4),
        "class_frequency": dict(sorted(class_counts.items())),
    }, indent=2))


if __name__ == "__main__":
    main()
