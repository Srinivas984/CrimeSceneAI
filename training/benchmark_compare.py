"""Compare local baseline and forensic YOLO weights on the same validation data."""

import argparse
import json
import logging
from pathlib import Path

import torch

from train import resolve_dataset_config


LOGGER = logging.getLogger("forensic.training.comparison")
PROJECT_ROOT = Path(__file__).resolve().parents[1]


def _mean(values: object) -> float:
    try:
        values_list = list(values)  # numpy arrays and sequences
        return round(sum(float(value) for value in values_list) / len(values_list), 6) if values_list else 0.0
    except TypeError:
        return round(float(values), 6)


def _device(requested: str) -> str:
    if requested == "auto":
        return "0" if torch.cuda.is_available() else "cpu"
    return requested if requested == "cpu" or torch.cuda.is_available() else "cpu"


def _evaluate(weights: Path, data: Path, output_directory: Path, run_name: str, args: argparse.Namespace, device: str) -> dict[str, object]:
    from ultralytics import YOLO

    metrics = YOLO(str(weights)).val(
        data=str(data), split=args.split, imgsz=args.imgsz, batch=args.batch, device=device,
        workers=args.workers, plots=True, project=str(output_directory), name=run_name,
        exist_ok=True, verbose=False,
    )
    results = metrics.results_dict
    precision = float(results.get("metrics/precision(B)", 0.0))
    recall = float(results.get("metrics/recall(B)", 0.0))
    class_names = metrics.names if isinstance(metrics.names, dict) else {}
    class_aps = {
        str(class_names.get(index, index)): round(float(value), 6)
        for index, value in enumerate(metrics.box.maps)
    }
    return {
        "weights": str(weights),
        "mAP50": round(float(results.get("metrics/mAP50(B)", 0.0)), 6),
        "mAP50_95": round(float(results.get("metrics/mAP50-95(B)", 0.0)), 6),
        "precision": round(precision, 6),
        "recall": round(recall, 6),
        "f1": round((2 * precision * recall / (precision + recall)), 6) if precision + recall else 0.0,
        "inference_milliseconds": round(float(metrics.speed.get("inference", 0.0)), 4),
        "class_wise_ap": class_aps,
        "plots_directory": str(output_directory / run_name),
        "confusion_matrix": str(output_directory / run_name / "confusion_matrix.png"),
        "pr_curve": str(output_directory / run_name / "PR_curve.png"),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Compare local YOLO baseline and forensic-model validation metrics")
    parser.add_argument("--data", required=True)
    parser.add_argument("--baseline", default=str(PROJECT_ROOT / "yolov8n.pt"))
    parser.add_argument("--forensic", default=str(PROJECT_ROOT / "models" / "evidence_yolov8.pt"))
    parser.add_argument("--output-dir", default=str(PROJECT_ROOT / "training" / "benchmarks"))
    parser.add_argument("--imgsz", type=int, default=640)
    parser.add_argument("--batch", type=int, default=8)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--device", default="auto")
    parser.add_argument("--split", default="val", choices=("train", "val", "test"))
    parser.add_argument("--validate-inputs", action="store_true", help="Validate local files and exit without inference")
    args = parser.parse_args()

    data = Path(args.data).expanduser().resolve()
    baseline = Path(args.baseline).expanduser().resolve()
    forensic = Path(args.forensic).expanduser().resolve()
    missing = [str(path) for path in (data, baseline, forensic) if not path.is_file()]
    if missing:
        raise SystemExit("Required local files are missing; no download will be attempted: " + ", ".join(missing))
    if args.validate_inputs:
        print(json.dumps({"data": str(data), "baseline": str(baseline), "forensic": str(forensic), "valid": True}, indent=2))
        return

    output_directory = Path(args.output_dir).expanduser().resolve()
    output_directory.mkdir(parents=True, exist_ok=True)
    device = _device(args.device)
    evaluation_data = resolve_dataset_config(data, output_directory, write_resolved_copy=True)
    baseline_metrics = _evaluate(baseline, evaluation_data, output_directory, "baseline-yolov8n", args, device)
    forensic_metrics = _evaluate(forensic, evaluation_data, output_directory, "forensic-evidence", args, device)
    report = {
        "device": device, "baseline": baseline_metrics, "forensic": forensic_metrics,
        "delta": {key: round(float(forensic_metrics[key]) - float(baseline_metrics[key]), 6) for key in ("mAP50", "mAP50_95", "precision", "recall", "f1", "inference_milliseconds")},
    }
    report_path = output_directory / "benchmark-comparison.json"
    report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s %(message)s")
    main()
