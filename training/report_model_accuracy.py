"""Run fresh held-out YOLO detection evaluation; never invent true negatives."""
import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--weights', default='models/evidence_yolov8.pt')
    parser.add_argument('--data', default='training/clean_dataset/data.yaml')
    parser.add_argument('--output', required=True, help='New directory; existing results are never overwritten')
    parser.add_argument('--device', default='cpu')
    parser.add_argument('--imgsz', type=int, default=640)
    args = parser.parse_args()
    weights, data, output = Path(args.weights).resolve(), Path(args.data).resolve(), Path(args.output)
    if not weights.is_file() or not data.is_file():
        raise SystemExit('Checkpoint and labelled dataset configuration must exist')
    output.mkdir(parents=True, exist_ok=False)
    import ultralytics
    import yaml
    from ultralytics import YOLO
    from training.metric_reporting import per_class_metrics
    from training.benchmark_compare import validate_class_mapping
    config = yaml.safe_load(data.read_text(encoding='utf-8'))
    config['path'] = str(data.parent)
    resolved = output / 'resolved-data.yaml'
    resolved.write_text(yaml.safe_dump(config, sort_keys=False), encoding='utf-8')
    model = YOLO(str(weights))
    validate_class_mapping(model.names, config['names'])
    digest = hashlib.sha256(weights.read_bytes()).hexdigest()
    metrics = model.val(data=str(resolved.resolve()), split='test', imgsz=args.imgsz,
        batch=8, workers=0, device=args.device, project=str(output.resolve()),
        name='validation', exist_ok=False, plots=True)
    scores = {'precision': float(metrics.box.mp), 'recall': float(metrics.box.mr),
              'mAP50': float(metrics.box.map50), 'mAP50_95': float(metrics.box.map)}
    if hashlib.sha256(weights.read_bytes()).hexdigest() != digest:
        raise RuntimeError('Checkpoint changed during evaluation')
    report = {'evaluated_at_utc': datetime.now(timezone.utc).isoformat(),
        'weights': str(weights), 'weights_sha256': digest,
        'dataset_yaml': str(data), 'dataset_yaml_sha256': hashlib.sha256(data.read_bytes()).hexdigest(),
        'split': 'test', 'ultralytics_version': ultralytics.__version__,
        'settings': {'imgsz': args.imgsz, 'batch': 8, 'workers': 0, 'device': args.device},
        'metrics': scores, 'per_class': per_class_metrics(metrics),
        'notice': 'Object detection has no standard classification accuracy: true negatives are undefined. '
                  'mAP50 is a detection metric, not percent of images correctly classified. '
                  'This evaluates the supplied test split, not independent real-world crime scenes. '
                  'Precision and recall are Ultralytics aggregate metrics at its selected operating point.'}
    (output / 'accuracy.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    lines = ['# Detection checkpoint evaluation', '',
        f"Evaluated checkpoint: `{weights}`", '',
        f"Evaluated: {report['evaluated_at_utc']}; split: test; input resolution: {args.imgsz}.", '',
        '| Metric | Result |', '| --- | ---: |']
    lines += [f'| {name} | {value * 100:.2f}% |' for name, value in scores.items()]
    lines += ['', '## Per-class results', '', '| Class | Labelled instances | AP50–95 |', '| --- | ---: | ---: |']
    for name, values in report['per_class'].items():
        ap = values['ap50_95']
        lines.append(f"| {name} | {values['test_instances']} | {'Not measured' if ap is None else f'{ap * 100:.2f}%'} |")
    lines += ['', '## Report wording', '',
        f"The evaluated object-detection checkpoint achieved **{scores['mAP50'] * 100:.2f}% mAP@0.50** "
        f"and **{scores['mAP50_95'] * 100:.2f}% mAP@0.50:0.95** on the supplied held-out test split.",
        '', report['notice'], '', f"Checkpoint SHA-256: `{report['weights_sha256']}`", '',
        'Class scope: ' + ', '.join(report['per_class']) + '. '
        'Absent classes are reported as not measured, never substituted with overall AP.']
    (output / 'accuracy.md').write_text('\n'.join(lines) + '\n', encoding='utf-8')
    print(json.dumps({'metrics': scores, 'report': str(output / 'accuracy.md')}, indent=2))


if __name__ == '__main__':
    main()
