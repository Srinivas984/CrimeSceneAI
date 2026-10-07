"""Experimental tiled inference; no persistence or ground-truth inputs."""
from training.evaluate_showcase import iou


def tiles(width, height, size=640, overlap=.25):
    if min(width, height, size) <= 0 or not 0 <= overlap < 1:
        raise ValueError('Invalid tile dimensions or overlap')
    def starts(length):
        step = max(1, int(size * (1 - overlap)))
        return sorted(set(list(range(0, max(1, length - size + 1), step)) + [max(0, length - size)]))
    return [(x, y, min(x + size, width), min(y + size, height))
            for y in starts(height) for x in starts(width)]


def merge(predictions, overlap=.5):
    kept = []
    for prediction in sorted(predictions, key=lambda p: -p['confidence']):
        if not any(p['class'] == prediction['class'] and iou(p['bbox'], prediction['bbox']) > overlap for p in kept):
            kept.append(prediction)
    return kept


def predict(model, image, size=640):
    predictions = []
    for left, top, right, bottom in tiles(*image.size, size):
        result = model.predict(image.crop((left, top, right, bottom)), imgsz=size, conf=.25,
                               verbose=False, save=False)[0]
        for box in result.boxes:
            x1, y1, x2, y2 = box.xyxy[0].tolist()
            predictions.append({'class': model.names[int(box.cls.item())],
                'confidence': float(box.conf.item()),
                'bbox': [x1 + left, y1 + top, x2 + left, y2 + top]})
    return merge(predictions)
