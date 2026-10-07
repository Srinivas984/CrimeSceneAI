"""Read-only source audit: build deterministic training-label review sheets."""
import argparse
import hashlib
import json
from collections import defaultdict
from pathlib import Path

from PIL import Image, ImageDraw, ImageOps
import yaml


def review(dataset, output, classes=('Hammer', 'Knife', 'Handgun', 'Blood'), limit=16):
    dataset, output = Path(dataset).resolve(), Path(output).resolve()
    if output.exists():
        raise ValueError('Use a new output directory')
    if limit < 1:
        raise ValueError('limit must be positive')
    config = yaml.safe_load((dataset / 'data.yaml').read_text())
    names = config['names']
    names = dict(enumerate(names)) if isinstance(names, list) else names
    folder = dataset / config['train']
    records = defaultdict(list)
    for path in sorted(folder.iterdir()):
        if path.suffix.lower() not in {'.png', '.jpg', '.jpeg', '.webp', '.bmp'}:
            continue
        label = folder.parent / 'labels' / (path.stem + '.txt')
        for row, line in enumerate(label.read_text().splitlines()):
            if not line.strip():
                continue
            class_id, x, y, w, h = map(float, line.split())
            name = names[int(class_id)]
            if name in classes:
                records[name].append({'image': str(path), 'label': str(label), 'row': row,
                    'bbox_xywh_normalized': [x, y, w, h], 'area_fraction': w * h})
    output.mkdir(parents=True)
    report = {'dataset': str(dataset), 'split': 'train',
              'notice': 'Review aid only; existing labels are not independently verified. No source edits.',
              'classes': {}}
    for name in classes:
        ordered = sorted(records[name], key=lambda r: (r['area_fraction'], r['image'], r['row']))
        count = min(limit, len(ordered))
        indices = sorted({round(i * (len(ordered)-1) / max(1, count-1)) for i in range(count)})
        selected = [ordered[i] for i in indices]
        sheets = []
        for i, record in enumerate(selected):
            page_index = i // 16
            position = i % 16
            if position == 0:
                remaining = min(16, len(selected)-i)
                sheets.append(Image.new('RGB', (1280, 280 * max(1, (remaining+3)//4)), 'white'))
            sheet = sheets[page_index]
            draw = ImageDraw.Draw(sheet)
            path = Path(record['image'])
            record['image_sha256'] = hashlib.sha256(path.read_bytes()).hexdigest()
            record['label_sha256'] = hashlib.sha256(Path(record['label']).read_bytes()).hexdigest()
            with Image.open(path) as source:
                preview = ImageOps.contain(source.convert('RGB'), (320, 240))
            x, y, w, h = record['bbox_xywh_normalized']
            pen = ImageDraw.Draw(preview)
            pen.rectangle(((x-w/2)*preview.width, (y-h/2)*preview.height,
                           (x+w/2)*preview.width, (y+h/2)*preview.height), outline='red', width=2)
            left, top = (position % 4)*320, (position // 4)*280
            sheet.paste(preview, (left, top))
            draw.text((left+4, top+242), f'{i+1}: {name} area={w*h:.4f}', fill='black')
            draw.text((left+4, top+256), path.name[:42], fill='black')
        for index, sheet in enumerate(sheets):
            suffix = '' if len(sheets) == 1 else f'-{index+1:02d}'
            sheet.save(output / f'{name}{suffix}.jpg')
        report['classes'][name] = {'instances': len(ordered), 'samples': selected}
    (output / 'review.json').write_text(json.dumps(report, indent=2))
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dataset', default='training/datasets/recovery-20260930')
    parser.add_argument('--output', required=True)
    parser.add_argument('--classes', nargs='+', default=['Hammer', 'Knife', 'Handgun', 'Blood'])
    parser.add_argument('--limit', type=int, default=16)
    args = parser.parse_args()
    result = review(args.dataset, args.output, args.classes, args.limit)
    print({k: v['instances'] for k, v in result['classes'].items()})
