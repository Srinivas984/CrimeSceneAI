import importlib.util
import json
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SCRIPT_PATH = PROJECT_ROOT / "training" / "check_dataset_leakage.py"
SPEC = importlib.util.spec_from_file_location("check_dataset_leakage", SCRIPT_PATH)
leakage = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(leakage)


def test_detects_cross_split_duplicates_without_changing_images(tmp_path):
    for split in ("train", "valid", "test"):
        (tmp_path / split / "images").mkdir(parents=True)
    (tmp_path / "train" / "images" / "shared.jpg").write_bytes(b"same-image")
    (tmp_path / "valid" / "images" / "shared-copy.jpg").write_bytes(b"same-image")
    (tmp_path / "train" / "images" / "train-only.jpg").write_bytes(b"train-image")
    (tmp_path / "test" / "images" / "test-only.jpg").write_bytes(b"test-image")
    data_path = tmp_path / "data.yaml"
    data_path.write_text("train: train/images\nval: valid/images\ntest: test/images\n", encoding="utf-8")
    output_directory = tmp_path / "reports"

    report = leakage.analyze_dataset(data_path, output_directory)

    assert report["total_images"] == 4
    assert report["unique_images"] == 3
    assert report["duplicate_images"] == 1
    assert report["cross_split_leakage_detected"] is True
    assert report["cross_split_duplicates"]["train↔validation"]["duplicate_hashes"] == 1
    assert (output_directory / "leaked_images.csv").is_file()
    persisted = json.loads((output_directory / "leakage_report.json").read_text(encoding="utf-8"))
    assert persisted["leaked_image_record_count"] == 2
