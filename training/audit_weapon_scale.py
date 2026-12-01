"""Read-only label/scale audit before selecting the next training experiment."""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dataset', required=True)
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    root, output = Path(args.dataset), Path(args.output)
    output.mkdir(parents=True, exist_ok=False)
    manifest = json.loads((root / 'manifest.json').read_text())
    counts = defaultdict(Counter)
    invalid = []
    for record in manifest['records']:
        image = Path(record['output'])
        label = image.parent.parent / 'labels' / (image.stem + '.txt')
        key = record['split'] + '/' + ('dasci' if image.name.startswith('dasci_') else 'existing')
        counts[key]['images'] += 1
        rows = label.read_text().splitlines()
        counts[key]['empty_labels'] += not rows
        for row in rows:
            try:
                cls, x, y, w, h = map(float, row.split())
                if cls not in (0, 1, 2) or not (0 < w <= 1 and 0 < h <= 1 and
                    0 <= x-w/2 <= x+w/2 <= 1.000001 and 0 <= y-h/2 <= y+h/2 <= 1.000001):
                    raise ValueError('invalid normalized box')
                name = ('Handgun', 'Knife', 'Hammer')[int(cls)]
                counts[key][name] += 1
                # Relative area only; not pixel size after letterboxing.
                counts[key][name + '_area_below_1pct'] += w*h < .01
            except ValueError:
                invalid.append({'label': str(label), 'row': row})
    report = {'counts': dict(counts), 'invalid': invalid,
              'manifest_sha256': hashlib.sha256((root/'manifest.json').read_bytes()).hexdigest(),
              'notice': 'Structural audit only. Empty labels are not visually verified negatives. No images or labels changed.'}
    (output/'audit.json').write_text(json.dumps(report, indent=2))
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
