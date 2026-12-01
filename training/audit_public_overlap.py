"""Compare downloaded image bytes and perceptual hashes with existing splits."""
import argparse
from collections import defaultdict
import hashlib
import json
from pathlib import Path
from PIL import Image, ImageOps


def dhash(path):
    with Image.open(path) as image:
        pixels = list(ImageOps.grayscale(image).resize((9, 8)).getdata())
    value = 0
    for y in range(8):
        for x in range(8):
            value = (value << 1) | (pixels[y*9+x] > pixels[y*9+x+1])
    return value


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True)
    parser.add_argument('--public-root', default='training/datasets/openimages-weapons-20261008')
    parser.add_argument('--recursive', action='store_true', help='Read images in nested provider folders')
    args = parser.parse_args()
    destination = Path(args.output)
    if destination.exists():
        raise ValueError('Use a new report path')
    groups = {}
    for name, root in [('public', Path(args.public_root)),
                       ('existing', Path('training/clean_dataset'))]:
        records = []
        paths = root.rglob('*') if name == 'public' and args.recursive else root.glob('*/images/*')
        for path in sorted(paths):
            if path.suffix.lower() not in {'.jpg', '.jpeg', '.png', '.webp', '.bmp'}:
                continue
            records.append({'path': str(path), 'split': path.parent.parent.name,
                            'sha256': hashlib.sha256(path.read_bytes()).hexdigest(), 'dhash': dhash(path)})
        groups[name] = records
        print(name, len(records), flush=True)
    matches = []
    for public in groups['public']:
        for existing in groups['existing']:
            distance = (public['dhash'] ^ existing['dhash']).bit_count()
            exact = public['sha256'] == existing['sha256']
            if exact or distance <= 4:
                matches.append({'public': public['path'], 'existing': existing['path'],
                                'existing_split': existing['split'], 'exact': exact, 'dhash_distance': distance})
    cross_split = []
    for i, first in enumerate(groups['public']):
        for second in groups['public'][i+1:]:
            if first['split'] != second['split']:
                distance = (first['dhash'] ^ second['dhash']).bit_count()
                if distance <= 4:
                    cross_split.append({'first': first['path'], 'second': second['path'], 'dhash_distance': distance})
    report = {'state': 'COMPLETE', 'counts': {key: len(value) for key, value in groups.items()},
              'cross_dataset_matches': matches, 'public_cross_split_candidates': cross_split,
              'notice': 'dHash distance <=4 identifies review candidates, not proven duplicates. '
                        'Byte hashes miss resized or edited copies. No images or labels changed.'}
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(report, indent=2))
    print(json.dumps({'cross_dataset_candidates': len(matches), 'exact': sum(m['exact'] for m in matches),
                      'public_cross_split_candidates': len(cross_split)}))


if __name__ == '__main__':
    main()
