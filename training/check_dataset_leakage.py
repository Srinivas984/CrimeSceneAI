"""Read-only integrity analysis for duplicate images across YOLO dataset splits."""

import argparse
import csv
import hashlib
import json
from collections import defaultdict
from pathlib import Path

import yaml


PROJECT_ROOT = Path(__file__).resolve().parents[1]
IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".webp", ".tif", ".tiff"}
SPLITS = (("train", "train"), ("val", "validation"), ("test", "test"))


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        while chunk := source.read(1024 * 1024):
            digest.update(chunk)
    return digest.hexdigest()


def _resolve_split_path(dataset_root: Path, config_path: Path, configured_path: object) -> Path:
    if not isinstance(configured_path, str) or not configured_path.strip():
        raise ValueError("YOLO split path must be a non-empty string")
    direct_path = (config_path.parent / configured_path).resolve()
    if direct_path.is_dir():
        return direct_path
    relative_path = Path(configured_path)
    if not relative_path.is_absolute() and relative_path.parts and relative_path.parts[0] == "..":
        roboflow_path = dataset_root.joinpath(*[part for part in relative_path.parts if part not in {"..", "."}]).resolve()
        if roboflow_path.is_dir() and (roboflow_path == dataset_root or dataset_root in roboflow_path.parents):
            return roboflow_path
    return direct_path


def _read_data_yaml(data_path: Path) -> dict[str, object]:
    try:
        payload = yaml.safe_load(data_path.read_text(encoding="utf-8")) or {}
    except (OSError, yaml.YAMLError) as error:
        raise ValueError(f"Unable to parse data.yaml: {data_path}") from error
    if not isinstance(payload, dict):
        raise ValueError("data.yaml must contain a mapping")
    return payload


def _records_for_split(dataset_root: Path, split_name: str, image_directory: Path) -> list[dict[str, str]]:
    if not image_directory.is_dir():
        raise ValueError(f"{split_name} image directory does not exist: {image_directory}")
    records: list[dict[str, str]] = []
    for image_path in sorted(path for path in image_directory.rglob("*") if path.is_file() and path.suffix.lower() in IMAGE_EXTENSIONS):
        records.append({
            "hash": _sha256(image_path),
            "filename": image_path.relative_to(dataset_root).as_posix(),
            "split": split_name,
        })
    return records


def _group_by_hash(records: list[dict[str, str]]) -> dict[str, list[dict[str, str]]]:
    grouped: dict[str, list[dict[str, str]]] = defaultdict(list)
    for record in records:
        grouped[record["hash"]].append(record)
    return dict(grouped)


def _within_split_duplicates(records: list[dict[str, str]]) -> dict[str, dict[str, int]]:
    result: dict[str, dict[str, int]] = {}
    for split_name in ("train", "validation", "test"):
        grouped = _group_by_hash([record for record in records if record["split"] == split_name])
        duplicate_groups = [group for group in grouped.values() if len(group) > 1]
        result[split_name] = {
            "duplicate_hashes": len(duplicate_groups),
            "duplicate_images": sum(len(group) - 1 for group in duplicate_groups),
        }
    return result


def _cross_split_summary(grouped: dict[str, list[dict[str, str]]]) -> tuple[dict[str, dict[str, int]], list[dict[str, str]]]:
    pairs = (("train", "validation"), ("train", "test"), ("validation", "test"))
    summary = {f"{left}↔{right}": {"duplicate_hashes": 0, "image_records": 0} for left, right in pairs}
    leaked_records: list[dict[str, str]] = []
    for image_hash, records in grouped.items():
        present_splits = {record["split"] for record in records}
        is_cross_split = False
        for left, right in pairs:
            if {left, right}.issubset(present_splits):
                pair = summary[f"{left}↔{right}"]
                pair["duplicate_hashes"] += 1
                pair["image_records"] += sum(record["split"] in {left, right} for record in records)
                is_cross_split = True
        if is_cross_split:
            leaked_records.extend(records)
    return summary, sorted(leaked_records, key=lambda item: (item["hash"], item["split"], item["filename"]))


def _write_markdown(report: dict[str, object], output_path: Path) -> None:
    within = report["duplicates_within_split"]
    cross = report["cross_split_duplicates"]
    lines = [
        "# Dataset Split Leakage Report",
        "",
        f"- Dataset config: `{report['data_yaml']}`",
        f"- Total images: {report['total_images']}",
        f"- Unique image hashes: {report['unique_images']}",
        f"- Duplicate image records: {report['duplicate_images']}",
        f"- Cross-split leakage: **{'DETECTED' if report['cross_split_leakage_detected'] else 'NOT DETECTED'}**",
        "",
        "## Duplicates within splits",
        "",
        "| Split | Duplicate hashes | Duplicate image records |",
        "| --- | ---: | ---: |",
    ]
    for split_name in ("train", "validation", "test"):
        value = within[split_name]
        lines.append(f"| {split_name} | {value['duplicate_hashes']} | {value['duplicate_images']} |")
    lines.extend([
        "",
        "## Duplicates across splits",
        "",
        "| Split pair | Duplicate hashes | Image records involved |",
        "| --- | ---: | ---: |",
    ])
    for pair in ("train↔validation", "train↔test", "validation↔test"):
        value = cross[pair]
        lines.append(f"| {pair} | {value['duplicate_hashes']} | {value['image_records']} |")
    if report["cross_split_leakage_detected"]:
        lines.extend(["", "Detailed affected file records are in `leaked_images.csv`."])
    output_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def analyze_dataset(data_path: Path, output_directory: Path) -> dict[str, object]:
    """Hash YOLO split images and write integrity reports without modifying the dataset."""
    data_path = data_path.expanduser().resolve()
    if not data_path.is_file():
        raise ValueError(f"data.yaml does not exist: {data_path}")
    payload = _read_data_yaml(data_path)
    dataset_root = data_path.parent.resolve()
    records: list[dict[str, str]] = []
    for yaml_key, split_name in SPLITS:
        image_directory = _resolve_split_path(dataset_root, data_path, payload.get(yaml_key))
        records.extend(_records_for_split(dataset_root, split_name, image_directory))

    grouped = _group_by_hash(records)
    cross_split, leaked_records = _cross_split_summary(grouped)
    report: dict[str, object] = {
        "data_yaml": str(data_path),
        "total_images": len(records),
        "unique_images": len(grouped),
        "duplicate_images": len(records) - len(grouped),
        "duplicates_within_split": _within_split_duplicates(records),
        "cross_split_duplicates": cross_split,
        "cross_split_leakage_detected": bool(leaked_records),
        "leaked_image_record_count": len(leaked_records),
    }
    output_directory.mkdir(parents=True, exist_ok=True)
    (output_directory / "leakage_report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    _write_markdown(report, output_directory / "leakage_report.md")
    leaked_csv = output_directory / "leaked_images.csv"
    if leaked_records:
        with leaked_csv.open("w", newline="", encoding="utf-8") as output:
            writer = csv.DictWriter(output, fieldnames=("hash", "filename", "split"))
            writer.writeheader()
            writer.writerows(leaked_records)
    elif leaked_csv.exists():
        leaked_csv.unlink()
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description="Read-only SHA-256 duplicate analysis for YOLO train/validation/test splits")
    parser.add_argument("--data", required=True, help="Path to a YOLO data.yaml")
    parser.add_argument("--output-dir", default=str(PROJECT_ROOT / "training" / "results"))
    args = parser.parse_args()
    report = analyze_dataset(Path(args.data), Path(args.output_dir))
    if report["cross_split_leakage_detected"]:
        print("WARNING: Cross-split leakage detected.")
    else:
        print("PASS: No cross-split leakage detected.")


if __name__ == "__main__":
    main()
