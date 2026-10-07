"""Create a split-safe YOLO dataset copy without modifying the source dataset."""

import argparse
import json
import shutil
from collections import defaultdict
from pathlib import Path

import yaml

from check_dataset_leakage import IMAGE_EXTENSIONS, SPLITS, _resolve_split_path, _sha256


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SPLIT_OUTPUT_NAMES = {"train": "train", "validation": "valid", "test": "test"}


def _read_leakage_report(report_path: Path) -> dict[str, object]:
    try:
        payload = json.loads(report_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise ValueError(f"Unable to read leakage report: {report_path}") from error
    if not isinstance(payload, dict) or not isinstance(payload.get("data_yaml"), str):
        raise ValueError("Leakage report must contain a source data_yaml path")
    return payload


def _read_data_yaml(data_path: Path) -> dict[str, object]:
    try:
        payload = yaml.safe_load(data_path.read_text(encoding="utf-8")) or {}
    except (OSError, yaml.YAMLError) as error:
        raise ValueError(f"Unable to parse source data.yaml: {data_path}") from error
    if not isinstance(payload, dict):
        raise ValueError("Source data.yaml must contain a mapping")
    return payload


def _label_path(image_directory: Path, image_path: Path) -> Path:
    return image_directory.parent / "labels" / image_path.relative_to(image_directory).with_suffix(".txt")


def _source_records(data_path: Path, payload: dict[str, object]) -> list[dict[str, object]]:
    dataset_root = data_path.parent.resolve()
    records: list[dict[str, object]] = []
    missing_labels: list[Path] = []
    for yaml_key, split_name in SPLITS:
        image_directory = _resolve_split_path(dataset_root, data_path, payload.get(yaml_key))
        if not image_directory.is_dir():
            raise ValueError(f"{split_name} image directory does not exist: {image_directory}")
        for image_path in sorted(path for path in image_directory.rglob("*") if path.is_file() and path.suffix.lower() in IMAGE_EXTENSIONS):
            label_path = _label_path(image_directory, image_path)
            if not label_path.is_file():
                missing_labels.append(label_path)
                continue
            records.append({
                "hash": _sha256(image_path),
                "split": split_name,
                "image_path": image_path,
                "label_path": label_path,
                "relative_image": image_path.relative_to(image_directory),
            })
    if missing_labels:
        examples = ", ".join(str(path) for path in missing_labels[:3])
        raise ValueError(f"Cannot preserve YOLO labels; {len(missing_labels)} label files are missing. Examples: {examples}")
    return records


def _select_records(records: list[dict[str, object]]) -> tuple[list[dict[str, object]], list[dict[str, object]]]:
    """Keep a canonical hash in the first split in train, validation, test order."""
    assigned_split: dict[str, str] = {}
    selected: list[dict[str, object]] = []
    removed: list[dict[str, object]] = []
    for record in records:
        image_hash = str(record["hash"])
        split_name = str(record["split"])
        original_split = assigned_split.get(image_hash)
        if original_split is None:
            assigned_split[image_hash] = split_name
            selected.append(record)
        elif original_split == split_name:
            # Within-split duplicates are retained; this utility removes leakage,
            # not legitimate source files within the same split.
            selected.append(record)
        else:
            removed.append(record)
    return selected, removed


def _write_data_yaml(source_payload: dict[str, object], destination: Path) -> None:
    payload = dict(source_payload)
    payload.pop("path", None)
    payload.update({"train": "train/images", "val": "valid/images", "test": "test/images"})
    (destination / "data.yaml").write_text(yaml.safe_dump(payload, sort_keys=False), encoding="utf-8")


def _write_report(report: dict[str, object], report_path: Path) -> None:
    split_sizes = report["final_split_sizes"]
    lines = [
        "# Dataset Deduplication Report",
        "",
        f"- Source dataset images: {report['original_image_count']}",
        f"- Clean dataset images: {report['final_image_count']}",
        f"- Images removed for cross-split leakage: {report['images_removed']}",
        f"- Cross-split duplicate hashes remaining: {report['cross_split_duplicates_remaining']}",
        "",
        "## Final split sizes",
        "",
        "| Split | Images |",
        "| --- | ---: |",
        f"| train | {split_sizes['train']} |",
        f"| valid | {split_sizes['valid']} |",
        f"| test | {split_sizes['test']} |",
        "",
        "Canonical copies were retained using split priority: train, then validation, then test. Source images and labels were not modified.",
    ]
    report_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def create_clean_dataset(report_path: Path, destination: Path, results_directory: Path) -> dict[str, object]:
    """Copy a leakage-safe dataset to destination and write a deduplication report."""
    report_path = report_path.expanduser().resolve()
    destination = destination.expanduser().resolve()
    results_directory = results_directory.expanduser().resolve()
    if destination.exists():
        raise ValueError(f"Clean dataset destination already exists: {destination}")

    leakage_report = _read_leakage_report(report_path)
    data_path = Path(str(leakage_report["data_yaml"])).resolve()
    source_payload = _read_data_yaml(data_path)
    records = _source_records(data_path, source_payload)
    selected, removed = _select_records(records)

    destination.mkdir(parents=True)
    for split_name in SPLIT_OUTPUT_NAMES.values():
        (destination / split_name / "images").mkdir(parents=True, exist_ok=True)
        (destination / split_name / "labels").mkdir(parents=True, exist_ok=True)
    split_sizes: dict[str, int] = defaultdict(int)
    for record in selected:
        split_name = str(record["split"])
        destination_split = SPLIT_OUTPUT_NAMES[split_name]
        relative_image = Path(record["relative_image"])
        image_destination = destination / destination_split / "images" / relative_image
        label_destination = destination / destination_split / "labels" / relative_image.with_suffix(".txt")
        image_destination.parent.mkdir(parents=True, exist_ok=True)
        label_destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(record["image_path"], image_destination)
        shutil.copy2(record["label_path"], label_destination)
        split_sizes[destination_split] += 1

    _write_data_yaml(source_payload, destination)
    result = {
        "source_data_yaml": str(data_path),
        "clean_data_yaml": str(destination / "data.yaml"),
        "original_image_count": len(records),
        "final_image_count": len(selected),
        "images_removed": len(removed),
        "final_split_sizes": {name: split_sizes[name] for name in ("train", "valid", "test")},
        "cross_split_duplicates_remaining": 0,
    }
    results_directory.mkdir(parents=True, exist_ok=True)
    _write_report(result, results_directory / "deduplication_report.md")
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description="Create a clean YOLO dataset copy with no cross-split duplicate hashes")
    parser.add_argument("--report", default=str(PROJECT_ROOT / "training" / "results" / "leakage_report.json"))
    parser.add_argument("--output-dir", default=str(PROJECT_ROOT / "training" / "clean_dataset"))
    parser.add_argument("--results-dir", default=str(PROJECT_ROOT / "training" / "results"))
    args = parser.parse_args()
    result = create_clean_dataset(Path(args.report), Path(args.output_dir), Path(args.results_dir))
    print(f"Created clean dataset with {result['final_image_count']} images; removed {result['images_removed']} cross-split duplicates.")


if __name__ == "__main__":
    main()
