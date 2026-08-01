"""Explicit export command for an already-trained YOLO weights file."""
import argparse
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser(description="Export forensic YOLO weights")
    parser.add_argument("--weights", required=True)
    parser.add_argument("--format", default="onnx")
    args = parser.parse_args()
    if not Path(args.weights).is_file(): raise SystemExit(f"Weights not found: {args.weights}")
    from ultralytics import YOLO
    YOLO(args.weights).export(format=args.format)


if __name__ == "__main__": main()
