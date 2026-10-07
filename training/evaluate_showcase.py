"""Read-only model evaluation on authored visible-silhouette labels.

Never imports labels into a case or trains on the frozen showcase scene.
"""
import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path


def iou(a, b):
    intersection = max(0, min(a[2], b[2]) - max(a[0], b[0])) * max(0, min(a[3], b[3]) - max(a[1], b[1]))
    union = (a[2]-a[0])*(a[3]-a[1]) + (b[2]-b[0])*(b[3]-b[1]) - intersection
    return intersection / union if union > 0 else 0.0


def score_image(truth, predictions, threshold, overlap=.5):
    """Confidence-ordered one-to-one exact-class matching; duplicates are FP."""
    remaining = set(range(len(truth)))
    counts = {name: Counter(tp=0, fp=0, fn=0) for name in
              sorted({x['class'] for x in truth + predictions})}
    for pred in sorted(predictions, key=lambda x: -x['confidence']):
        if pred['confidence'] < threshold:
            continue
        candidates = [(iou(pred['bbox'], truth[j]['bbox']), j) for j in remaining
                      if truth[j]['class'] == pred['class']]
        best = max(candidates, default=(0, -1))
        if best[0] >= overlap and best[1] >= 0:
            remaining.remove(best[1])
            counts[pred['class']]['tp'] += 1
        else:
            counts[pred['class']]['fp'] += 1
    for j in remaining:
        counts[truth[j]['class']]['fn'] += 1
    return counts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--labels', required=True)
    parser.add_argument('--weights', default='models/evidence_yolov8.pt')
    parser.add_argument('--output', required=True)
    parser.add_argument('--imgsz', type=int, default=640)
    parser.add_argument('--tiled', action='store_true', help='Experimental overlapping tiles, not deployed inference')
    args = parser.parse_args()
    labels = json.loads(Path(args.labels).read_text())
    if labels.get('split') != 'evaluation_only_do_not_train':
        raise ValueError('Expected frozen evaluation labels')
    if labels.get('status') != 'COMPLETE' or len(labels['images']) != labels.get('expected_images'):
        raise ValueError('Label export is incomplete')
    output = Path(args.output)
    output.mkdir(parents=True, exist_ok=False)
    weights = Path(args.weights)
    digest = hashlib.sha256(weights.read_bytes()).hexdigest()
    from ultralytics import YOLO
    model = YOLO(str(weights))
    report = {'weights_sha256': digest, 'labels_sha256': hashlib.sha256(Path(args.labels).read_bytes()).hexdigest(),
              'imgsz': args.imgsz, 'tiled': args.tiled, 'iou': .5, 'matching': 'exact class, confidence-ordered one-to-one',
              'scope': 'single synthetic scene; not an independent real-world accuracy estimate', 'images': [], 'scores': {}}
    totals = {str(t): {} for t in (.25, .55)}
    for item in labels['images']:
        path = Path(item['source_image'])
        if hashlib.sha256(path.read_bytes()).hexdigest() != item['sha256']:
            raise ValueError(f'Source image changed: {path}')
        if args.tiled:
            from PIL import Image
            from training.tiled_inference import predict
            with Image.open(path) as source:
                if source.size != (item['width'], item['height']):
                    raise ValueError('Label/image dimension mismatch')
                predictions = predict(model, source.convert('RGB'), args.imgsz)
        else:
            result = model.predict(str(path), imgsz=args.imgsz, conf=.25, verbose=False, save=False)[0]
            if tuple(result.orig_shape) != (item['height'], item['width']):
                raise ValueError('Label/image dimension mismatch')
            predictions = [{'class': model.names[int(box.cls.item())], 'confidence': float(box.conf.item()),
                            'bbox': box.xyxy[0].tolist()} for box in result.boxes]
        report['images'].append({'name': item['name'], 'truth': item['boxes'], 'predictions': predictions})
        for threshold in (.25, .55):
            for name, counts in score_image(item['boxes'], predictions, threshold).items():
                totals[str(threshold)].setdefault(name, Counter()).update(counts)
    for threshold, classes in totals.items():
        report['scores'][threshold] = {}
        for name, c in sorted(classes.items()):
            report['scores'][threshold][name] = dict(c, precision=c['tp']/(c['tp']+c['fp']) if c['tp']+c['fp'] else None,
                                                    recall=c['tp']/(c['tp']+c['fn']) if c['tp']+c['fn'] else None)
    if hashlib.sha256(weights.read_bytes()).hexdigest() != digest:
        raise ValueError('Weights changed during evaluation')
    (output/'report.json').write_text(json.dumps(report, indent=2))
    print(json.dumps({'images': len(report['images']), 'scores': report['scores']}, indent=2))


if __name__ == '__main__':
    main()
