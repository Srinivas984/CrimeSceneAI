import hashlib
import json
import re
from collections import Counter
from pathlib import Path
from xml.etree import ElementTree

import torch
import yaml
from PIL import Image, UnidentifiedImageError

from backend.evidence.class_registry import get_evidence_classes, resolve_evidence_label

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}
ANNOTATION_EXTENSIONS = {".txt", ".json", ".xml", ".yaml", ".yml"}
SUPPORTED_FORMATS = {"YOLO", "COCO", "PASCAL_VOC", "CUSTOM_JSON"}


def normalize_dataset_format(value: str) -> str:
    normalized = value.strip().upper().replace("-", "_").replace(" ", "_")
    aliases = {"VOC": "PASCAL_VOC", "PASCAL": "PASCAL_VOC", "JSON": "CUSTOM_JSON", "CUSTOM": "CUSTOM_JSON"}
    return aliases.get(normalized, normalized)


def detect_dataset_format(root: Path) -> str:
    if any(path.name.lower() in {"data.yaml", "data.yml"} for path in root.rglob("*")):
        return "YOLO"

    json_files = list(root.rglob("*.json"))
    for path in json_files:
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        if isinstance(payload, dict) and {"images", "annotations", "categories"}.issubset(payload):
            return "COCO"

    if any(root.rglob("*.xml")):
        return "PASCAL_VOC"
    if json_files:
        return "CUSTOM_JSON"
    raise ValueError("Unable to detect a supported dataset annotation format")


def validate_dataset(root: Path, dataset_format: str) -> dict[str, object]:
    normalized_format = normalize_dataset_format(dataset_format)
    if normalized_format not in SUPPORTED_FORMATS:
        raise ValueError(f"Unsupported dataset format: {dataset_format}")

    report = {
        "format": normalized_format,
        "missing_images": [],
        "missing_labels": [],
        "duplicate_files": [],
        "unsupported_files": [],
        "incorrect_annotation_references": [],
        "broken_images": [],
        "errors": [],
        "warnings": [],
    }
    image_paths = [path for path in root.rglob("*") if path.is_file() and path.suffix.lower() in IMAGE_EXTENSIONS]
    report["duplicate_files"] = _find_duplicate_files(image_paths, root)
    report["unsupported_files"] = _find_unsupported_files(root)
    report["broken_images"] = _find_broken_images(image_paths, root)

    if normalized_format == "YOLO":
        yolo_config = _read_yolo_config(root, report)
        annotations, distribution, boxes = _validate_yolo(root, image_paths, report, yolo_config["names"])
    elif normalized_format == "COCO":
        annotations, distribution = _validate_coco(root, image_paths, report)
        boxes = []
    elif normalized_format == "PASCAL_VOC":
        annotations, distribution = _validate_pascal_voc(root, image_paths, report)
        boxes = []
    else:
        annotations, distribution = _validate_custom_json(root, image_paths, report)
        boxes = []

    if not image_paths:
        report["errors"].append("No supported image files were found")
    if report["unsupported_files"]:
        report["warnings"].append("Unsupported files were found")
    if any(report[key] for key in ("missing_images", "missing_labels", "incorrect_annotation_references", "broken_images")):
        report["errors"].append("Dataset references require attention")

    report["is_valid"] = not report["errors"]
    analytics = _build_analytics(
        image_paths,
        annotations,
        distribution,
        boxes,
        report,
        root,
        yolo_config["names"] if normalized_format == "YOLO" else None,
    )
    compatibility = _build_compatibility_report(yolo_config["names"] if normalized_format == "YOLO" else list(distribution))
    readiness = _build_training_readiness(root, yolo_config if normalized_format == "YOLO" else None, report, image_paths)
    report["analytics"] = analytics
    report["compatibility_report"] = compatibility
    report["training_readiness"] = readiness
    return {
        "total_images": len(image_paths),
        "total_annotations": annotations,
        "class_distribution": dict(sorted(distribution.items())),
        "split_distribution": _split_distribution(image_paths, root),
        "size_bytes": sum(path.stat().st_size for path in root.rglob("*") if path.is_file()),
        "validation_report": report,
        "validation_status": "VALID" if report["is_valid"] else "ISSUES_FOUND",
    }


def _find_duplicate_files(paths: list[Path], root: Path) -> list[list[str]]:
    files_by_digest: dict[str, list[str]] = {}
    for path in paths:
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        files_by_digest.setdefault(digest, []).append(_display_path(path, root))
    return [paths for paths in files_by_digest.values() if len(paths) > 1]


def _find_broken_images(paths: list[Path], root: Path) -> list[str]:
    broken_images: list[str] = []
    for path in paths:
        try:
            with Image.open(path) as image:
                image.verify()
        except (OSError, UnidentifiedImageError):
            broken_images.append(_display_path(path, root))
    return broken_images


def _find_unsupported_files(root: Path) -> list[str]:
    allowed = IMAGE_EXTENSIONS | ANNOTATION_EXTENSIONS | {".md"}
    return [_display_path(path, root) for path in root.rglob("*") if path.is_file() and path.suffix.lower() not in allowed]


def _display_path(path: Path, root: Path) -> str:
    return path.relative_to(root).as_posix()


def _label_path_for_image(root: Path, image_path: Path) -> Path:
    relative = image_path.relative_to(root)
    path_parts = list(relative.parts)
    if "images" in path_parts:
        path_parts[path_parts.index("images")] = "labels"
        return root.joinpath(*path_parts).with_suffix(".txt")
    return image_path.with_suffix(".txt")


def _validate_yolo(
    root: Path,
    image_paths: list[Path],
    report: dict[str, object],
    class_names: list[str],
) -> tuple[int, Counter[str], list[tuple[float, float]]]:
    distribution: Counter[str] = Counter()
    annotation_count = 0
    boxes: list[tuple[float, float]] = []
    image_stems = {path.stem for path in image_paths}
    label_paths = [
        path for path in root.rglob("*.txt")
        if "labels" in {part.casefold() for part in path.relative_to(root).parts}
    ]

    for image_path in image_paths:
        label_path = _label_path_for_image(root, image_path)
        if not label_path.exists():
            report["missing_labels"].append(_display_path(image_path, root))
            continue
        for line_number, line in enumerate(label_path.read_text(encoding="utf-8").splitlines(), start=1):
            values = line.split()
            if len(values) != 5 or not values[0].isdigit():
                report["incorrect_annotation_references"].append(f"{_display_path(label_path, root)}:{line_number}")
                continue
            try:
                coordinates = [float(value) for value in values[1:]]
            except ValueError:
                report["incorrect_annotation_references"].append(f"{_display_path(label_path, root)}:{line_number}")
                continue
            if any(value < 0 or value > 1 for value in coordinates):
                report["incorrect_annotation_references"].append(f"{_display_path(label_path, root)}:{line_number}")
                continue
            class_index = int(values[0])
            if class_names and class_index >= len(class_names):
                report["incorrect_annotation_references"].append(f"{_display_path(label_path, root)}:{line_number}:class")
                continue
            x_center, y_center, width, height = coordinates
            if width <= 0 or height <= 0 or x_center - width / 2 < 0 or x_center + width / 2 > 1 or y_center - height / 2 < 0 or y_center + height / 2 > 1:
                report["incorrect_annotation_references"].append(f"{_display_path(label_path, root)}:{line_number}:bbox")
                continue
            # Keep the persisted distribution backward compatible; named classes are
            # available from data.yaml in the detailed compatibility report.
            distribution[f"Class {class_index}"] += 1
            annotation_count += 1
            boxes.append((width, height))

    for label_path in label_paths:
        if label_path.stem not in image_stems:
            report["missing_images"].append(_display_path(label_path, root))
    return annotation_count, distribution, boxes


def _find_coco_payload(root: Path) -> tuple[Path | None, dict[str, object] | None]:
    for path in root.rglob("*.json"):
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        if isinstance(payload, dict) and {"images", "annotations", "categories"}.issubset(payload):
            return path, payload
    return None, None


def _validate_coco(root: Path, image_paths: list[Path], report: dict[str, object]) -> tuple[int, Counter[str]]:
    payload_path, payload = _find_coco_payload(root)
    if payload_path is None or payload is None:
        report["errors"].append("COCO annotations JSON was not found")
        return 0, Counter()

    available_images = {str(path.relative_to(root)).replace("\\", "/") for path in image_paths}
    image_records = {item.get("id"): item for item in payload["images"] if isinstance(item, dict) and item.get("id") is not None}
    categories = {item.get("id"): str(item.get("name", f"Class {item.get('id')}")) for item in payload["categories"] if isinstance(item, dict)}
    distribution: Counter[str] = Counter()

    for image in image_records.values():
        file_name = str(image.get("file_name", ""))
        if not file_name or not any(candidate == file_name or candidate.endswith(f"/{file_name}") for candidate in available_images):
            report["missing_images"].append(file_name or f"image:{image.get('id')}")

    annotation_count = 0
    for annotation in payload["annotations"]:
        if not isinstance(annotation, dict) or annotation.get("image_id") not in image_records:
            report["incorrect_annotation_references"].append(f"annotation:{annotation.get('id', 'unknown') if isinstance(annotation, dict) else 'unknown'}")
            continue
        category_id = annotation.get("category_id")
        if category_id not in categories:
            report["incorrect_annotation_references"].append(f"annotation:{annotation.get('id', 'unknown')}:category")
            continue
        distribution[categories[category_id]] += 1
        annotation_count += 1
    return annotation_count, distribution


def _validate_pascal_voc(root: Path, image_paths: list[Path], report: dict[str, object]) -> tuple[int, Counter[str]]:
    available_by_name = {path.name for path in image_paths}
    distribution: Counter[str] = Counter()
    annotation_count = 0
    xml_paths = list(root.rglob("*.xml"))

    for xml_path in xml_paths:
        try:
            annotation = ElementTree.parse(xml_path).getroot()
        except ElementTree.ParseError:
            report["incorrect_annotation_references"].append(_display_path(xml_path, root))
            continue
        filename = annotation.findtext("filename")
        if not filename or filename not in available_by_name:
            report["missing_images"].append(filename or _display_path(xml_path, root))
        objects = annotation.findall("object")
        if not objects:
            report["missing_labels"].append(_display_path(xml_path, root))
        for object_element in objects:
            name = object_element.findtext("name")
            if not name:
                report["incorrect_annotation_references"].append(_display_path(xml_path, root))
                continue
            distribution[name] += 1
            annotation_count += 1
    for image_path in image_paths:
        if not any(xml_path.stem == image_path.stem for xml_path in xml_paths):
            report["missing_labels"].append(_display_path(image_path, root))
    return annotation_count, distribution


def _validate_custom_json(root: Path, image_paths: list[Path], report: dict[str, object]) -> tuple[int, Counter[str]]:
    json_paths = list(root.rglob("*.json"))
    if not json_paths:
        report["errors"].append("Custom JSON annotations were not found")
        return 0, Counter()
    try:
        payload = json.loads(json_paths[0].read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        report["errors"].append("Custom JSON annotations could not be parsed")
        return 0, Counter()

    entries = payload.get("images", []) if isinstance(payload, dict) else []
    if not isinstance(entries, list):
        report["errors"].append("Custom JSON must contain an images array")
        return 0, Counter()
    available_by_name = {path.name for path in image_paths}
    distribution: Counter[str] = Counter()
    annotation_count = 0
    for entry in entries:
        if not isinstance(entry, dict):
            report["incorrect_annotation_references"].append("invalid-image-entry")
            continue
        filename = str(entry.get("file_name", entry.get("path", "")))
        if filename not in available_by_name:
            report["missing_images"].append(filename or "unnamed-image")
        annotations = entry.get("annotations", [])
        if not isinstance(annotations, list):
            report["incorrect_annotation_references"].append(filename or "unnamed-image")
            continue
        if not annotations:
            report["missing_labels"].append(filename or "unnamed-image")
        for annotation in annotations:
            if not isinstance(annotation, dict) or not annotation.get("class"):
                report["incorrect_annotation_references"].append(filename or "unnamed-image")
                continue
            distribution[str(annotation["class"])] += 1
            annotation_count += 1
    return annotation_count, distribution


def _split_distribution(image_paths: list[Path], root: Path) -> dict[str, int]:
    split_counter: Counter[str] = Counter()
    for path in image_paths:
        parts = {part.casefold() for part in path.relative_to(root).parts}
        if "train" in parts:
            split_counter["train"] += 1
        elif "val" in parts or "valid" in parts or "validation" in parts:
            split_counter["validation"] += 1
        elif "test" in parts:
            split_counter["test"] += 1
        else:
            split_counter["unassigned"] += 1
    return dict(split_counter)


def _read_yolo_config(root: Path, report: dict[str, object]) -> dict[str, object]:
    config_path = next((path for path in root.rglob("*") if path.is_file() and path.name.lower() in {"data.yaml", "data.yml"}), None)
    if config_path is None:
        report["errors"].append("YOLO data.yaml was not found")
        return {"path": None, "names": [], "declared_count": None, "split_paths": {}}
    try:
        payload = yaml.safe_load(config_path.read_text(encoding="utf-8")) or {}
    except (OSError, yaml.YAMLError):
        report["errors"].append("YOLO data.yaml could not be parsed")
        return {"path": config_path, "names": [], "declared_count": None, "split_paths": {}}
    if not isinstance(payload, dict):
        report["errors"].append("YOLO data.yaml must contain a mapping")
        return {"path": config_path, "names": [], "declared_count": None, "split_paths": {}}

    raw_names = payload.get("names", [])
    if isinstance(raw_names, dict):
        names = [str(raw_names[index]) for index in sorted(raw_names, key=lambda value: int(value))]
    elif isinstance(raw_names, list):
        names = [str(name) for name in raw_names]
    else:
        names = []
    declared_count = payload.get("nc")
    if not names:
        report["errors"].append("YOLO data.yaml does not define class names")
    if declared_count is not None and (not isinstance(declared_count, int) or declared_count != len(names)):
        report["errors"].append("YOLO class count does not match the names list")
    split_paths = {
        split: str(payload[split])
        for split in ("train", "val", "test")
        if payload.get(split) is not None
    }
    return {"path": config_path, "names": names, "declared_count": declared_count, "split_paths": split_paths}


def _build_analytics(
    image_paths: list[Path],
    annotation_count: int,
    distribution: Counter[str],
    boxes: list[tuple[float, float]],
    report: dict[str, object],
    root: Path,
    class_names: list[str] | None,
) -> dict[str, object]:
    areas = [width * height for width, height in boxes]
    bbox_statistics = {
        "count": len(boxes),
        "normalized_width": _numeric_summary([width for width, _ in boxes]),
        "normalized_height": _numeric_summary([height for _, height in boxes]),
        "normalized_area": _numeric_summary(areas),
    }
    class_counts = dict(sorted(distribution.items()))
    named_class_counts = {
        class_names[int(name.removeprefix("Class "))] if class_names and name.startswith("Class ") and name.removeprefix("Class ").isdigit() and int(name.removeprefix("Class ")) < len(class_names) else name: count
        for name, count in class_counts.items()
    }
    return {
        "total_images": len(image_paths),
        "total_annotations": annotation_count,
        "splits": _split_distribution(image_paths, root),
        "class_counts": class_counts,
        "class_distribution": {
            name: round(count / annotation_count, 6) if annotation_count else 0.0
            for name, count in class_counts.items()
        },
        "detected_classes": class_names or sorted(class_counts),
        "named_class_counts": named_class_counts,
        "named_class_distribution": {
            name: round(count / annotation_count, 6) if annotation_count else 0.0
            for name, count in named_class_counts.items()
        },
        "bounding_box_statistics": bbox_statistics,
        "average_objects_per_image": round(annotation_count / len(image_paths), 4) if image_paths else 0.0,
        "missing_labels": len(report["missing_labels"]),
        "missing_images": len(report["missing_images"]),
        "duplicate_images": sum(max(0, len(group) - 1) for group in report["duplicate_files"]),
        "broken_images": len(report["broken_images"]),
    }


def _numeric_summary(values: list[float]) -> dict[str, float | int]:
    if not values:
        return {"min": 0.0, "max": 0.0, "average": 0.0}
    return {"min": round(min(values), 6), "max": round(max(values), 6), "average": round(sum(values) / len(values), 6)}


def _build_compatibility_report(dataset_classes: list[str]) -> dict[str, object]:
    matched: list[dict[str, str]] = []
    unknown: list[str] = []
    matched_evidence_classes: set[str] = set()
    for dataset_class in dataset_classes:
        match = resolve_evidence_label(dataset_class)
        if match is None or match["evidence_class"] == "Unknown":
            unknown.append(dataset_class)
            continue
        matched.append({"dataset_class": dataset_class, **match})
        matched_evidence_classes.add(match["evidence_class"])
    configured = {str(item["name"]) for item in get_evidence_classes()} - {"Unknown"}
    return {
        "matched": matched,
        "alias_used": [item for item in matched if item["match"] == "alias"],
        "unknown": unknown,
        "missing": sorted(configured - matched_evidence_classes),
        "recommended_alias_additions": [
            {"dataset_class": label, "recommended_target": "Unknown", "action": "Review before adding an alias"}
            for label in unknown
        ],
    }


def _build_training_readiness(
    root: Path,
    yolo_config: dict[str, object] | None,
    report: dict[str, object],
    image_paths: list[Path],
) -> dict[str, object]:
    if yolo_config is None:
        return {"ready": False, "reason": "Dataset format is not YOLO", "training_plan": {}}
    config_path = yolo_config["path"]
    resolved_splits = {
        split: _resolve_yolo_split_path(root, config_path, path) if config_path else None
        for split, path in yolo_config["split_paths"].items()
    }
    split_paths = {
        split: {"configured": str(path), "exists": bool(path and path.is_dir())}
        for split, path in resolved_splits.items()
    }
    cuda_available = torch.cuda.is_available()
    gpu_name = torch.cuda.get_device_name(0) if cuda_available else None
    image_count = len(image_paths)
    batch_size = 16 if cuda_available else 4
    image_size = 640
    epochs = 100 if image_count >= 1_000 else 150
    steps = max(1, (image_count + batch_size - 1) // batch_size) * epochs
    estimated_seconds = steps / (8 if cuda_available else 1.2)
    estimated_vram_gb = round(1.0 + batch_size * 0.16, 1)
    yaml_ready = bool(config_path and yolo_config["names"] and all(item["exists"] for item in split_paths.values()))
    integrity_ready = not any(report[key] for key in ("missing_images", "incorrect_annotation_references", "broken_images"))
    return {
        "ready": yaml_ready and integrity_ready,
        "data_yaml": {"path": _display_path(config_path, root) if config_path else None, "valid": yaml_ready},
        "class_count": {"declared": yolo_config["declared_count"], "detected": len(yolo_config["names"]), "valid": yolo_config["declared_count"] in (None, len(yolo_config["names"]))},
        "image_paths": split_paths,
        "annotation_integrity": {"valid": integrity_ready, "invalid_references": len(report["incorrect_annotation_references"])},
        "yolo_compatible": yaml_ready and integrity_ready,
        "hardware": {"cuda_available": cuda_available, "cuda_version": torch.version.cuda if cuda_available else None, "gpu": gpu_name},
        "estimates": {
            "training_time_seconds": round(estimated_seconds),
            "training_time_basis": "Approximation from images, planned epochs, batch size, and a conservative throughput baseline.",
            "disk_usage_bytes": int(sum(path.stat().st_size for path in root.rglob("*") if path.is_file()) * 2.5),
            "vram_gb": estimated_vram_gb,
        },
        "training_plan": {
            "epochs": epochs,
            "batch_size": batch_size,
            "learning_rate": 0.01,
            "image_size": image_size,
            "optimizer": "auto",
            "augmentations": ["mosaic", "hsv", "horizontal_flip", "scale"],
            "early_stopping_patience": 30,
            "expected_output_location": "training/runs/<dataset-name>/weights/best.pt",
        },
    }


def _resolve_yolo_split_path(root: Path, config_path: Path, configured_path: str) -> Path:
    direct_path = (config_path.parent / configured_path).resolve()
    if direct_path.is_dir():
        return direct_path
    relative = Path(configured_path)
    # Roboflow exports commonly use ../train/images while placing data.yaml
    # beside train/, valid/, and test/. Keep resolution inside the dataset root.
    if not relative.is_absolute() and relative.parts and relative.parts[0] == "..":
        candidate = root.joinpath(*[part for part in relative.parts if part not in {"..", "."}]).resolve()
        if candidate.is_dir() and (candidate == root or root in candidate.parents):
            return candidate
    return direct_path
