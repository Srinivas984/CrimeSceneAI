"""Compare local baseline and forensic YOLO weights on the same validation data."""

import argparse
import csv
import json
import logging
import hashlib
from pathlib import Path

import torch
import yaml

from training.train import resolve_dataset_config
from training.metric_reporting import per_class_metrics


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


def validate_class_mapping(model_names, dataset_names):
    """Reject numeric-ID comparisons between different label ontologies."""
    def normalized(names):
        return {int(key): str(value) for key, value in
                (enumerate(names) if isinstance(names, list) else names.items())}
    if normalized(model_names) != normalized(dataset_names):
        raise ValueError('Model class IDs/names do not match the dataset. Use a compatible checkpoint or an explicit evaluated class mapping; raw COCO IDs cannot be scored as forensic IDs.')


def _evaluate(weights: Path, data: Path, output_directory: Path, run_name: str, args: argparse.Namespace, device: str) -> dict[str, object]:
    from ultralytics import YOLO

    model = YOLO(str(weights))
    dataset_names = yaml.safe_load(data.read_text(encoding='utf-8'))['names']
    validate_class_mapping(model.names, dataset_names)
    digest = hashlib.sha256(weights.read_bytes()).hexdigest()
    metrics = model.val(
        data=str(data), split=args.split, imgsz=args.imgsz, batch=args.batch, device=device,
        workers=args.workers, plots=True, project=str(output_directory), name=run_name,
        exist_ok=True, verbose=False,
    )
    results = metrics.results_dict
    precision = float(results.get("metrics/precision(B)", 0.0))
    recall = float(results.get("metrics/recall(B)", 0.0))
    class_report = per_class_metrics(metrics)
    class_aps = {name: values['ap50_95'] for name, values in class_report.items()}
    if hashlib.sha256(weights.read_bytes()).hexdigest() != digest:
        raise ValueError('Weights changed during evaluation')
    return {
        "weights": str(weights),
        "weights_sha256": digest,
        "mAP50": round(float(results.get("metrics/mAP50(B)", 0.0)), 6),
        "mAP50_95": round(float(results.get("metrics/mAP50-95(B)", 0.0)), 6),
        "precision": round(precision, 6),
        "recall": round(recall, 6),
        "f1": round((2 * precision * recall / (precision + recall)), 6) if precision + recall else 0.0,
        "inference_milliseconds": round(float(metrics.speed.get("inference", 0.0)), 4),
        "class_wise_ap": class_aps,
        "class_support": {name: values['test_instances'] for name, values in class_report.items()},
        "plots_directory": str(output_directory / run_name),
        "confusion_matrix": str(output_directory / run_name / "confusion_matrix.png"),
        "pr_curve": str(output_directory / run_name / "BoxPR_curve.png"),
    }


def _percentage_improvement(baseline: float, forensic: float, lower_is_better: bool = False) -> float | None:
    if baseline == 0:
        return None
    change = (baseline - forensic) if lower_is_better else (forensic - baseline)
    return round(change / abs(baseline) * 100, 4)


def _write_artifacts(report: dict[str, object], output_directory: Path) -> None:
    metrics = ("precision", "recall", "mAP50", "mAP50_95", "f1", "inference_milliseconds")
    baseline = report["baseline"]
    forensic = report["forensic"]
    rows = []
    for metric in metrics:
        baseline_value = float(baseline[metric])
        forensic_value = float(forensic[metric])
        lower_is_better = metric == "inference_milliseconds"
        rows.append({
            "metric": metric,
            "baseline_yolov8n": baseline_value,
            "forensic_model": forensic_value,
            "absolute_change": round(forensic_value - baseline_value, 6),
            "percentage_improvement": _percentage_improvement(baseline_value, forensic_value, lower_is_better),
            "direction": "lower is better" if lower_is_better else "higher is better",
        })
    with (output_directory / "comparison.csv").open("w", newline="", encoding="utf-8") as output:
        writer = csv.DictWriter(output, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)

    forensic_better = sum(
        1 for row in rows
        if (row["absolute_change"] < 0 if row["metric"] == "inference_milliseconds" else row["absolute_change"] > 0)
    ) >= 4 and float(forensic["mAP50_95"]) > float(baseline["mAP50_95"])
    recommendation = "Candidate improved aggregate metrics; review class-level errors and representative images before deployment." if forensic_better else "Candidate did not improve the selected aggregate metrics."
    lines = [
        "# Forensic YOLO Benchmark",
        "",
        f"- Device: `{report['device']}`",
        f"- Dataset: `{report['data']}`; split: `{report.get('split', 'unspecified')}`",
        f"- Recommendation: **{recommendation}**",
        "",
        "## Comparison",
        "",
        "| Metric | Baseline checkpoint | Candidate checkpoint | Change | Improvement |",
        "| --- | ---: | ---: | ---: | ---: |",
    ]
    for row in rows:
        improvement = "N/A (baseline is 0)" if row["percentage_improvement"] is None else f"{row['percentage_improvement']:.2f}%"
        lines.append(f"| {row['metric']} | {row['baseline_yolov8n']:.6f} | {row['forensic_model']:.6f} | {row['absolute_change']:+.6f} | {improvement} |")
    lines.extend([
        "",
        "## Per-class AP",
        "",
        "Both checkpoints were required to match the dataset's exact class IDs and names. These metrics do not establish scene independence or real-world forensic reliability.",
        "",
        "| Forensic class | AP50–95 |",
        "| --- | ---: |",
    ])
    lines.extend(f"| {name} | {f'{ap:.6f}' if ap is not None else 'N/A (not measured)'} |" for name, ap in forensic["class_wise_ap"].items())
    lines.extend([
        "",
        "## Plots",
        "",
        f"- Baseline plots: `{baseline['plots_directory']}`",
        f"- Forensic plots: `{forensic['plots_directory']}`",
        "- Each directory contains the Ultralytics confusion matrix and Box PR/P/R/F1 curves.",
    ])
    (output_directory / "benchmark.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="Compare local YOLO baseline and forensic-model validation metrics")
    parser.add_argument("--data", required=True)
    parser.add_argument("--baseline", default=str(PROJECT_ROOT / "yolov8n.pt"))
    parser.add_argument("--forensic", default=str(PROJECT_ROOT / "models" / "evidence_yolov8.pt"))
    parser.add_argument("--output-dir", default=str(PROJECT_ROOT / "training" / "results"))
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
    if output_directory.exists():
        raise SystemExit('Use a new benchmark output directory; existing reports are preserved.')
    output_directory.mkdir(parents=True)
    plots_directory = output_directory / "plots"
    device = _device(args.device)
    evaluation_data = resolve_dataset_config(data, output_directory, write_resolved_copy=True)
    baseline_metrics = _evaluate(baseline, evaluation_data, plots_directory, "baseline-yolov8n", args, device)
    forensic_metrics = _evaluate(forensic, evaluation_data, plots_directory, "forensic-evidence", args, device)
    report = {
        "device": device, "data": str(evaluation_data), "split": args.split,
        "data_config_sha256": hashlib.sha256(evaluation_data.read_bytes()).hexdigest(),
        "baseline": baseline_metrics, "forensic": forensic_metrics,
        "delta": {key: round(float(forensic_metrics[key]) - float(baseline_metrics[key]), 6) for key in ("precision", "recall", "mAP50", "mAP50_95", "f1", "inference_milliseconds")},
    }
    report_path = output_directory / "benchmark-comparison.json"
    report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    _write_artifacts(report, output_directory)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s %(message)s")
    main()
