"""Isolated label quarantine and small-object augmentation, training split only."""
import argparse
import hashlib
import json
import shutil
from pathlib import Path

import yaml
from PIL import Image


def scaled_rows(rows, fraction, left, top):
    return [[c, x*fraction+left, y*fraction+top, w*fraction, h*fraction]
            for c, x, y, w, h in rows]


def prepare(source, destination, findings):
    source, destination = Path(source).resolve(), Path(destination).resolve()
    if destination.exists():
        raise ValueError('Use a new output directory')
    reviewed = json.loads(Path(findings).read_text())
    excluded = {r['image'] for r in reviewed['findings']
                if r['status'].startswith('VISUALLY_VERIFIED')}
    config = yaml.safe_load((source/'data.yaml').read_text())
    if not (source/'manifest.json').is_file():
        raise ValueError('Expected a recovery dataset with a source manifest')
    manifest = json.loads((source/'manifest.json').read_text())
    audited = {(r['split'], Path(r['source']).name): r for r in manifest.get('retained', [])}
    inputs = []
    for split in ('train', 'val', 'test'):
        for image in sorted((source/config[split]).iterdir()):
            if image.suffix.lower() not in {'.png', '.jpg', '.jpeg', '.webp', '.bmp'}:
                continue
            label = image.parent.parent/'labels'/(image.stem+'.txt')
            expected = audited.get((split, image.name))
            if expected is None or hashlib.sha256(image.read_bytes()).hexdigest() != expected['sha256'] or hashlib.sha256(label.read_bytes()).hexdigest() != expected['label_sha256']:
                raise ValueError(f'Input differs from audited manifest: {image}')
            inputs.append((split, image, label))
    found = {p.name for split, p, _ in inputs if split == 'train'}
    if not excluded <= found:
        raise ValueError('Reviewed quarantine images not found in training split')
    destination.mkdir(parents=True)
    report = {'status': 'IN_PROGRESS', 'source': str(source), 'excluded': [], 'retained': [],
              'augmented': [], 'backgrounds': [],
              'notice': 'Development candidate only. Training-only scale copies and individually reviewed background crops; no showcase images.'}
    for index, (split, image, label) in enumerate(inputs):
        if index % 250 == 0:
            print(f'Preparing {index}/{len(inputs)} source images', flush=True)
        digest = hashlib.sha256(image.read_bytes()).hexdigest()
        label_digest = hashlib.sha256(label.read_bytes()).hexdigest()
        if split == 'train' and image.name in excluded:
            report['excluded'].append({'image': str(image), 'sha256': digest, 'reason': 'verified_annotation_error'})
            continue
        images = destination/split/'images'
        labels = destination/split/'labels'
        images.mkdir(parents=True, exist_ok=True)
        labels.mkdir(parents=True, exist_ok=True)
        shutil.copy2(image, images/image.name)
        shutil.copy2(label, labels/label.name)
        report['retained'].append({'image': str(image), 'sha256': digest, 'label_sha256': label_digest, 'split': split})
        rows = [list(map(float, line.split())) for line in label.read_text().splitlines() if line.strip()]
        # Keep all existing annotations, not just the target class. Synthetic
        # letterbox background is disclosed and is not a real negative scene.
        if split == 'train' and any(int(r[0]) in {0, 3, 4, 8} for r in rows):
            fractions = (.25, .375, .5) if any(int(r[0]) in {0, 3} for r in rows) else (.375,)
            for fraction in fractions:
                pixels = round(640*fraction)
                offset = (640-pixels)//2
                with Image.open(image) as original:
                    thumb = original.convert('RGB').resize((pixels, pixels), Image.Resampling.LANCZOS)
                canvas = Image.new('RGB', (640, 640), (114, 114, 114))
                canvas.paste(thumb, (offset, offset))
                name = f'scale{round(fraction*1000)}_' + image.stem
                canvas.save(images/(name+'.png'))
                mapped = scaled_rows(rows, fraction, offset/640, offset/640)
                (labels/(name+'.txt')).write_text(''.join(
                    f'{int(r[0])} ' + ' '.join(f'{v:.9f}' for v in r[1:]) + '\n' for r in mapped))
                report['augmented'].append({'source': str(image), 'output': name+'.png', 'fraction': fraction})
        if hashlib.sha256(image.read_bytes()).hexdigest() != digest or hashlib.sha256(label.read_bytes()).hexdigest() != label_digest:
            raise ValueError('Source changed during preparation')
    train_inputs = {image.name: image for split, image, _ in inputs if split == 'train'}
    for index, crop in enumerate(reviewed.get('reviewed_background_crops', [])):
        if crop.get('status') != 'VISUALLY_VERIFIED_BACKGROUND':
            raise ValueError('Background crop must have an explicit visual review')
        image = train_inputs[crop['image']]
        if hashlib.sha256(image.read_bytes()).hexdigest() != crop['sha256']:
            raise ValueError('Background source hash differs from reviewed image')
        with Image.open(image) as original:
            left, top, right, bottom = crop['rectangle_xyxy_pixels']
            if not (0 <= left < right <= original.width and 0 <= top < bottom <= original.height):
                raise ValueError('Background crop outside source image')
            background = original.convert('RGB').crop((left, top, right, bottom))
        name = f'reviewed_background_{index:03d}'
        background.save(destination/'train/images'/(name+'.png'))
        (destination/'train/labels'/(name+'.txt')).write_text('')
        report['backgrounds'].append(dict(crop, output=name+'.png'))
    for split in ('train', 'val', 'test'):
        config[split] = str(destination/split/'images')
    config['path'] = str(destination)
    (destination/'data.yaml').write_text(yaml.safe_dump(config, sort_keys=False))
    report['status'] = 'COMPLETE'
    (destination/'manifest.json').write_text(json.dumps(report, indent=2))
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', default='training/datasets/recovery-20260930')
    parser.add_argument('--findings', default='training/results/label-review-20261005/findings.json')
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    report = prepare(args.source, args.output, args.findings)
    print({k: len(report[k]) for k in ('retained', 'excluded', 'augmented', 'backgrounds')})
