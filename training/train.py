"""Explicit, local-only training command for the forensic YOLO model."""

import argparse
import logging
import os
from pathlib import Path

import torch
import yaml


LOGGER = logging.getLogger("forensic.training")
PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUTPUT_DIRECTORY = PROJECT_ROOT / "training" / "runs" / "forensic-evidence"
CLEAN_DATA_PATH = PROJECT_ROOT / "training" / "clean_dataset" / "data.yaml"


def resolve_device(requested_device: str) -> str:
    """Prefer the first CUDA GPU, with an explicit and safe CPU fallback."""
    if requested_device != "auto":
        if requested_device != "cpu" and not torch.cuda.is_available():
            LOGGER.warning("CUDA device %s was requested but CUDA is unavailable; using CPU.", requested_device)
            return "cpu"
        return requested_device
    if torch.cuda.is_available():
        LOGGER.info("CUDA detected: %s", torch.cuda.get_device_name(0))
        return "0"
    LOGGER.warning("CUDA is unavailable; training will use CPU and will be substantially slower.")
    return "cpu"


def resolve_dataset_config(data_path: Path, output_directory: Path, write_resolved_copy: bool) -> Path:
    """Make conventional Roboflow ../split paths usable after Dataset Manager import."""
    try:
        payload = yaml.safe_load(data_path.read_text(encoding="utf-8")) or {}
    except (OSError, yaml.YAMLError) as error:
        raise SystemExit(f"Could not parse dataset config: {data_path}") from error
    if not isinstance(payload, dict):
        raise SystemExit("Dataset config must contain a YAML mapping")

    changed = False
    for split in ("train", "val", "test"):
        value = payload.get(split)
        if not isinstance(value, str):
            continue
        direct_path = (data_path.parent / value).resolve()
        candidate_parts = [part for part in Path(value).parts if part not in {"..", "."}]
        imported_path = (data_path.parent / Path(*candidate_parts)).resolve()
        if not direct_path.is_dir() and value.startswith("../") and imported_path.is_dir():
            payload[split] = str(imported_path)
            changed = True

    if not changed or not write_resolved_copy:
        return data_path
    output_directory.mkdir(parents=True, exist_ok=True)
    resolved_path = output_directory / "resolved-data.yaml"
    resolved_path.write_text(yaml.safe_dump(payload, sort_keys=False), encoding="utf-8")
    LOGGER.info("Using normalized local dataset config: %s", resolved_path)
    return resolved_path


def resolve_resume_checkpoint(resume_value: bool | str, output_directory: Path) -> Path:
    checkpoint = output_directory / "weights" / "last.pt" if resume_value is True else Path(resume_value).expanduser()
    checkpoint = checkpoint.resolve()
    if not checkpoint.is_file():
        raise SystemExit(f"Resume checkpoint not found: {checkpoint}")
    return checkpoint


def configure_amp_validation(skip_check: bool) -> None:
    """Keep AMP training available when Ultralytics' startup probe is unavailable."""
    from ultralytics.engine import trainer as trainer_module

    original_check_amp = trainer_module.check_amp

    if skip_check:
        def check_amp_without_startup_probe(_model: object) -> bool:
            LOGGER.warning(
                "Skipping Ultralytics' startup AMP validation; AMP training remains enabled. "
                "Use --no-amp if training shows AMP-related instability."
            )
            return True

        trainer_module.check_amp = check_amp_without_startup_probe
        return

    def check_amp_with_fallback(model: object) -> bool:
        try:
            return original_check_amp(model)
        except Exception as error:
            LOGGER.warning(
                "Ultralytics' startup AMP validation failed unexpectedly (%s). "
                "Continuing with AMP enabled; use --no-amp if training is unstable.",
                error,
            )
            return True

    trainer_module.check_amp = check_amp_with_fallback


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Train a forensic YOLO model from local files only")
    parser.add_argument("--data", help="Path to the validated YOLO data.yaml (required unless resuming)")
    parser.add_argument(
        "--clean",
        action="store_true",
        help="Train using training/clean_dataset/data.yaml.",
    )
    parser.add_argument("--base-model", default=str(PROJECT_ROOT / "yolov8n.pt"), help="Local .pt weights to fine-tune")
    parser.add_argument("--epochs", type=int, default=100)
    parser.add_argument("--batch", type=int, default=8)
    parser.add_argument("--imgsz", type=int, default=640)
    parser.add_argument("--device", default="auto", help="auto, cpu, or a CUDA device such as 0")
    parser.add_argument("--workers", type=int, default=min(4, max(1, (os.cpu_count() or 4) // 2)))
    parser.add_argument("--cache", choices=("disk", "ram", "false"), default="disk")
    parser.add_argument("--optimizer", default="AdamW")
    parser.add_argument("--lr0", type=float, default=0.001)
    parser.add_argument("--patience", type=int, default=25)
    parser.add_argument("--output-dir", default=str(DEFAULT_OUTPUT_DIRECTORY))
    parser.add_argument("--resume", nargs="?", const=True, default=False, help="Resume the latest run or a supplied checkpoint")
    parser.add_argument("--no-amp", action="store_true", help="Disable automatic mixed precision")
    parser.add_argument(
        "--skip-amp-check",
        action="store_true",
        help="Skip Ultralytics' startup AMP validation while keeping AMP training enabled.",
    )
    parser.add_argument("--no-augment", action="store_true", help="Disable the conservative default augmentations")
    parser.add_argument("--print-config", action="store_true", help="Print the resolved configuration and exit without training")
    return parser


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s %(message)s")
    args = build_parser().parse_args()

    if args.clean and args.data:
        raise SystemExit("--clean cannot be combined with --data")
    if args.clean:
        args.data = str(CLEAN_DATA_PATH)

    output_directory = Path(args.output_dir).expanduser().resolve()
    if args.resume:
        checkpoint = resolve_resume_checkpoint(args.resume, output_directory)
        if args.print_config:
            print(yaml.safe_dump({"resume": True, "checkpoint": str(checkpoint)}, sort_keys=False))
            return
        from ultralytics import YOLO
        LOGGER.info("Resuming training from checkpoint: %s", checkpoint)
        configure_amp_validation(args.skip_amp_check)
        YOLO(str(checkpoint)).train(resume=True)
        return

    if not args.data:
        raise SystemExit("--data is required when starting a new training run")
    if output_directory.exists() and any(output_directory.iterdir()):
        raise SystemExit("Training output directory is not empty. Use a new candidate directory or explicit --resume; existing runs are preserved.")
    data_path = Path(args.data).expanduser().resolve()
    base_model = Path(args.base_model).expanduser().resolve()
    if not data_path.is_file():
        raise SystemExit(f"Dataset config not found: {data_path}")
    if not base_model.is_file():
        raise SystemExit(f"Base model must be available locally; no download will be attempted: {base_model}")
    if args.epochs < 1 or args.batch < 1 or args.imgsz < 32 or args.workers < 0:
        raise SystemExit("epochs, batch, imgsz, and workers must be valid positive values")
    device = resolve_device(args.device)
    training_data = resolve_dataset_config(data_path, output_directory, write_resolved_copy=not args.print_config)
    training_arguments = {
        "data": str(training_data), "epochs": args.epochs,
        "batch": args.batch, "imgsz": args.imgsz, "device": device, "workers": args.workers,
        "cache": False if args.cache == "false" else args.cache, "optimizer": args.optimizer,
        "lr0": args.lr0, "patience": args.patience, "amp": not args.no_amp, "resume": args.resume,
    }
    if not args.no_augment:
        training_arguments.update({"hsv_h": 0.015, "hsv_s": 0.7, "hsv_v": 0.4, "degrees": 5.0, "translate": 0.1, "scale": 0.4, "fliplr": 0.5, "mosaic": 1.0, "mixup": 0.1, "close_mosaic": 10})
    if args.print_config:
        print(yaml.safe_dump(training_arguments, sort_keys=False))
        return

    from ultralytics import YOLO
    configure_amp_validation(args.skip_amp_check)
    model = YOLO(str(base_model))
    model.train(project=str(output_directory.parent), name=output_directory.name, exist_ok=True, **training_arguments)


if __name__ == "__main__":
    main()
