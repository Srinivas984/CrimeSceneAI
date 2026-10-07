"""Render model boxes beside evaluation labels without changing source photos."""
import argparse
import hashlib
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


def render(report_path, labels_path, output, names, threshold=.55):
    report = json.loads(Path(report_path).read_text())
    labels = json.loads(Path(labels_path).read_text())
    if report.get('labels_sha256') != hashlib.sha256(Path(labels_path).read_bytes()).hexdigest():
        raise ValueError('Evaluation label provenance mismatch')
    destination = Path(output)
    destination.mkdir(parents=True, exist_ok=False)
    predictions = {item['name']: item for item in report['images']}
    sources = {item['name']: item for item in labels['images']}
    font_path = Path('C:/Windows/Fonts/arial.ttf')
    font = ImageFont.truetype(str(font_path), 24) if font_path.exists() else ImageFont.load_default()
    manifest = []
    for name in names:
        if name not in predictions or name not in sources:
            raise ValueError(f'Missing evaluated image: {name}')
        item = sources[name]
        path = Path(item['source_image'])
        if hashlib.sha256(path.read_bytes()).hexdigest() != item['sha256']:
            raise ValueError('Source image changed')
        with Image.open(path) as original:
            original = original.convert('RGB')
        canvas = Image.new('RGB', (original.width*2, original.height+60), '#101b21')
        pen = ImageDraw.Draw(canvas)
        counts = []
        for column, (title, boxes, color) in enumerate((
            (f'MODEL: score >= {threshold:.2f}', [p for p in predictions[name]['predictions'] if p['confidence'] >= threshold], '#ffb347'),
            ('AUTHORED REFERENCE: evaluation labels only', item['boxes'], '#00ee99'))):
            frame = original.copy()
            draw = ImageDraw.Draw(frame)
            for box in boxes:
                x1, y1, x2, y2 = box['bbox']
                draw.rectangle((x1, y1, x2, y2), outline=color, width=4)
                caption = box['class'] + (f" {box['confidence']:.2f}" if 'confidence' in box else '')
                position = (max(0, x1), max(0, y1-29))
                rect = draw.textbbox(position, caption, font=font)
                draw.rectangle(rect, fill='#101b21')
                draw.text(position, caption, font=font, fill=color)
            canvas.paste(frame, (column*original.width, 60))
            pen.text((column*original.width+12, 15), title, fill=color, font=font)
            counts.append(len(boxes))
        artifact = destination/(Path(name).stem+'.jpg')
        canvas.save(artifact, quality=93)
        manifest.append({'name': name, 'source_sha256': item['sha256'], 'predictions': counts[0],
                         'reference_labels': counts[1], 'artifact': str(artifact)})
    (destination/'manifest.json').write_text(json.dumps(manifest, indent=2))
    return manifest


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--report', required=True)
    parser.add_argument('--labels', default='demo/validation/showcase-labels-20260930-verified/labels.json')
    parser.add_argument('--output', required=True)
    parser.add_argument('--threshold', type=float, default=.55)
    parser.add_argument('--names', nargs='+', default=['photo-006.png', 'photo-019.png', 'photo-024.png', 'photo-025.png', 'photo-028.png'])
    args = parser.parse_args()
    print(json.dumps(render(args.report, args.labels, args.output, args.names, args.threshold), indent=2))
