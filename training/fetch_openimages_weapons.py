"""Acquire a bounded, provenance-preserving Open Images weapon subset.

Retains official splits. No case photos or existing training artifacts are changed.
Annotations may be incomplete for unverified classes; inspect before training.
"""
import argparse
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
import csv
import hashlib
import io
import json
from pathlib import Path
import time

import requests
from PIL import Image, ImageDraw
import yaml

CLASSES = {'/m/0gxl3': 0, '/m/04ctx': 1, '/m/058qzx': 1, '/m/03l9g': 2}
NAMES = ['Handgun', 'Knife', 'Hammer']
URLS = {
    'train': 'https://storage.googleapis.com/openimages/v6/oidv6-train-annotations-bbox.csv',
    'validation': 'https://storage.googleapis.com/openimages/v5/validation-annotations-bbox.csv',
    'test': 'https://storage.googleapis.com/openimages/v5/test-annotations-bbox.csv',
}


def select_boxes(root, split):
    target = root / f'{split}-annotations.json'
    if target.exists():
        return json.loads(target.read_text())
    grouped = defaultdict(list)
    excluded = set()
    with requests.get(URLS[split], stream=True, timeout=(20, 180)) as response:
        response.raise_for_status()
        response.encoding = 'utf-8'
        rows = csv.DictReader(response.iter_lines(chunk_size=1024*1024, decode_unicode=True))
        for count, row in enumerate(rows, 1):
            if row['LabelName'] in CLASSES:
                identity = row['ImageID']
                if any(int(row.get(k, 0)) for k in ('IsGroupOf', 'IsDepiction', 'IsInside')):
                    excluded.add(identity)
                x1, x2, y1, y2 = (float(row[k]) for k in ('XMin', 'XMax', 'YMin', 'YMax'))
                if not (0 <= x1 < x2 <= 1 and 0 <= y1 < y2 <= 1):
                    excluded.add(identity)
                grouped[identity].append({'class_id': CLASSES[row['LabelName']],
                    'bbox': [x1, y1, x2, y2], 'source_class': row['LabelName']})
            if count % 1000000 == 0:
                print(f'{split}: scanned {count:,} rows, found {len(grouped)} target images', flush=True)
    result = {key: values for key, values in grouped.items() if key not in excluded}
    target.write_text(json.dumps(result), encoding='utf-8')
    return result


def clean_boxes(boxes):
    # Knife and Kitchen knife can annotate the same physical object.
    from training.evaluate_showcase import iou
    result = []
    for box in boxes:
        if not any(b['class_id'] == box['class_id'] and iou(b['bbox'], box['bbox']) >= .95 for b in result):
            result.append(box)
    return result


def fetch_image(job):
    root, split, identity, boxes = job
    images, labels = root / split / 'images', root / split / 'labels'
    path = images / f'{identity}.jpg'
    url = f'https://open-images-dataset.s3.amazonaws.com/{split}/{identity}.jpg'
    for attempt in range(3):
        try:
            if not path.exists():
                response = requests.get(url, timeout=(15, 90))
                response.raise_for_status()
                with Image.open(io.BytesIO(response.content)) as picture:
                    picture.verify()
                path.write_bytes(response.content)
            with Image.open(path) as picture:
                width, height = picture.size
                picture.verify()
            boxes = clean_boxes(boxes)
            lines = []
            for box in boxes:
                x1, y1, x2, y2 = box['bbox']
                lines.append(f"{box['class_id']} {(x1+x2)/2:.9f} {(y1+y2)/2:.9f} {x2-x1:.9f} {y2-y1:.9f}")
            (labels / f'{identity}.txt').write_text('\n'.join(lines) + '\n')
            return {'id': identity, 'split': split, 'source_url': url, 'boxes': boxes,
                    'width': width, 'height': height,
                    'sha256': hashlib.sha256(path.read_bytes()).hexdigest()}
        except Exception as error:
            if attempt == 2:
                return {'id': identity, 'split': split, 'error': str(error)}
            time.sleep(attempt + 1)


def contact_sheet(root, records, split):
    candidates = [r for r in records if r['split'] == split and 'error' not in r]
    for cls, name in enumerate(NAMES):
        selected = [r for r in candidates if any(b['class_id'] == cls for b in r['boxes'])][:12]
        sheet = Image.new('RGB', (1200, 960), 'white')
        for index, row in enumerate(selected):
            with Image.open(root / split / 'images' / f"{row['id']}.jpg") as original:
                picture = original.convert('RGB')
            draw = ImageDraw.Draw(picture)
            for box in row['boxes']:
                x1, y1, x2, y2 = box['bbox']
                draw.rectangle((x1*picture.width, y1*picture.height, x2*picture.width, y2*picture.height), outline='red', width=3)
            picture.thumbnail((300, 285))
            x, y = index % 4 * 300, index // 4 * 320
            sheet.paste(picture, (x, y))
            ImageDraw.Draw(sheet).text((x+3, y+288), row['id'], fill='black')
        sheet.save(root / f'review-{split}-{name}.jpg')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True)
    parser.add_argument('--splits', nargs='+', default=['validation', 'test', 'train'], choices=list(URLS))
    parser.add_argument('--max-per-class', type=int, default=1500)
    args = parser.parse_args()
    root = Path(args.output).resolve()
    root.mkdir(parents=True, exist_ok=True)
    records = []
    status = {'state': 'DOWNLOADING', 'source': 'Open Images official bounding boxes',
              'class_names': NAMES, 'annotation_urls': URLS,
              'annotations_license': 'CC BY 4.0', 'images_license': 'Listed as CC BY 2.0; retain source attribution',
              'limitation': 'Partial class verification; visual review required. Not an independent crime-scene benchmark.'}
    def save():
        (root / 'status.json').write_text(json.dumps(status, indent=2))
    save()
    try:
        for split in args.splits:
            status.update(split=split, phase='FILTERING_ANNOTATIONS')
            save()
            boxes = select_boxes(root, split)
            counts = Counter()
            chosen = []
            for identity in sorted(boxes, key=lambda k: hashlib.sha256(k.encode()).hexdigest()):
                classes = {row['class_id'] for row in boxes[identity]}
                if any(counts[cls] < args.max_per_class for cls in classes):
                    chosen.append(identity)
                    counts.update(classes)
            for folder in ('images', 'labels'):
                (root / split / folder).mkdir(parents=True, exist_ok=True)
            status.update(phase='DOWNLOADING_IMAGES', selected=len(chosen), downloaded=0)
            save()
            jobs = [(root, split, identity, boxes[identity]) for identity in chosen]
            with ThreadPoolExecutor(max_workers=8) as pool:
                for index, record in enumerate(pool.map(fetch_image, jobs), 1):
                    records.append(record)
                    if index % 50 == 0:
                        status.update(downloaded=index)
                        save()
                        print(f'{split}: {index}/{len(chosen)} downloaded', flush=True)
            contact_sheet(root, records, split)
            (root / 'manifest.json').write_text(json.dumps(records, indent=2))
        hashes = defaultdict(list)
        for record in records:
            if 'sha256' in record:
                hashes[record['sha256']].append((record['split'], record['id']))
        duplicates = [values for values in hashes.values() if len(values) > 1]
        (root / 'duplicates.json').write_text(json.dumps(duplicates, indent=2))
        (root / 'data.yaml').write_text(yaml.safe_dump({'path': str(root), 'train': 'train/images',
            'val': 'validation/images', 'test': 'test/images', 'names': NAMES}, sort_keys=False))
        status.update(state='READY_FOR_REVIEW', counts=dict(Counter(r['split'] for r in records if 'error' not in r)),
                      failures=sum('error' in r for r in records), duplicate_groups=len(duplicates))
        save()
    except BaseException as error:
        status.update(state='FAILED', error=f'{type(error).__name__}: {error}')
        save()
        raise


if __name__ == '__main__':
    main()
