"""Explicit evaluation command for an already-trained YOLO weights file."""
import argparse
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate forensic YOLO weights")
    parser.add_argument("--weights", required=True)
    parser.add_argument("--data", required=True)
    args = parser.parse_args()
    if not Path(args.weights).is_file() or not Path(args.data).is_file(): raise SystemExit("Both --weights and --data must exist")
    from ultralytics import YOLO
    YOLO(args.weights).val(data=args.data)


if __name__ == "__main__": main()
