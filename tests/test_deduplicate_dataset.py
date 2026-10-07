import importlib.util
import json
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
TRAINING_DIRECTORY = PROJECT_ROOT / "training"


def _load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


import sys
sys.path.insert(0, str(TRAINING_DIRECTORY))
deduplicate = _load_module("deduplicate_dataset", TRAINING_DIRECTORY / "deduplicate_dataset.py")
leakage = _load_module("check_dataset_leakage", TRAINING_DIRECTORY / "check_dataset_leakage.py")


def test_creates_cross_split_safe_copy_and_preserves_labels(tmp_path):
    for split in ("train", "valid", "test"):
        (tmp_path / split / "images").mkdir(parents=True)
        (tmp_path / split / "labels").mkdir(parents=True)
    (tmp_path / "train" / "images" / "shared.jpg").write_bytes(b"shared")
    (tmp_path / "train" / "labels" / "shared.txt").write_text("0 0.5 0.5 0.2 0.2\n", encoding="utf-8")
    (tmp_path / "valid" / "images" / "shared-copy.jpg").write_bytes(b"shared")
    (tmp_path / "valid" / "labels" / "shared-copy.txt").write_text("0 0.5 0.5 0.2 0.2\n", encoding="utf-8")
    (tmp_path / "test" / "images" / "test.jpg").write_bytes(b"test")
    (tmp_path / "test" / "labels" / "test.txt").write_text("0 0.5 0.5 0.2 0.2\n", encoding="utf-8")
    data_path = tmp_path / "data.yaml"
    data_path.write_text("train: train/images\nval: valid/images\ntest: test/images\nnames: ['Knife']\n", encoding="utf-8")
    report_path = tmp_path / "leakage_report.json"
    report_path.write_text(json.dumps({"data_yaml": str(data_path)}), encoding="utf-8")
    clean_directory = tmp_path / "clean"
    results_directory = tmp_path / "results"

    result = deduplicate.create_clean_dataset(report_path, clean_directory, results_directory)

    assert result["original_image_count"] == 3
    assert result["final_image_count"] == 2
    assert result["images_removed"] == 1
    assert (clean_directory / "train" / "labels" / "shared.txt").is_file()
    clean_report = leakage.analyze_dataset(clean_directory / "data.yaml", tmp_path / "verification")
    assert clean_report["cross_split_leakage_detected"] is False
