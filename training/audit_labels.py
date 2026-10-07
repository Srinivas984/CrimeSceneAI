"""Read-only label, background, duplicate-label and source-stem split audit."""
import argparse
import hashlib
import json
import math
from collections import Counter, defaultdict
from pathlib import Path

import yaml


def validate_label(line, class_count):
    fields = line.split()
    if len(fields) != 5:
        return 'expected_class_and_four_coordinates'
    try:
        cls = int(fields[0])
        x, y, w, h = map(float, fields[1:])
    except ValueError:
        return 'invalid_number'
    if not 0 <= cls < class_count:
        return 'unknown_class'
    if not all(math.isfinite(v) for v in (x, y, w, h)):
        return 'nonfinite_coordinate'
    if not (0 <= x <= 1 and 0 <= y <= 1 and 0 < w <= 1 and 0 < h <= 1):
        return 'invalid_normalized_box'
    if min(x-w/2, y-h/2) < -1e-5 or max(x+w/2, y+h/2) > 1.00001:
        return 'box_outside_image'
    return None


def audit(root):
    config = yaml.safe_load((root/'data.yaml').read_text())
    names = config['names']
    hashes, stems = defaultdict(list), defaultdict(set)
    report = {'dataset': str(root.resolve()), 'splits': {}, 'issues': []}
    for key in ('train', 'val', 'test'):
        folder = (root/config[key]).resolve()
        counts = Counter()
        summary = Counter(images=0, empty_labels=0, missing_labels=0)
        for image in sorted(folder.iterdir()):
            if image.suffix.lower() not in {'.jpg', '.jpeg', '.png', '.webp', '.bmp'}:
                continue
            summary['images'] += 1
            label = folder.parent/'labels'/f'{image.stem}.txt'
            stems[image.name.split('.rf.')[0]].add(key)
            if not label.exists():
                summary['missing_labels'] += 1
                report['issues'].append({'image': str(image), 'reason': 'missing_label'})
                continue
            lines = [line.strip() for line in label.read_text().splitlines() if line.strip()]
            summary['empty_labels'] += not bool(lines)
            for number, line in enumerate(lines, 1):
                reason = validate_label(line, len(names))
                if reason:
                    report['issues'].append({'label': str(label), 'line': number, 'reason': reason})
                else:
                    counts[names[int(line.split()[0])]] += 1
            digest = hashlib.sha256(image.read_bytes()).hexdigest()
            canonical = tuple(sorted(tuple(float(x) for x in line.split()) for line in lines)) if all(validate_label(line, len(names)) is None for line in lines) else tuple(lines)
            hashes[digest].append({'image': str(image), 'split': key, 'labels': canonical})
        report['splits'][key] = dict(summary, instances=dict(counts))
    report['cross_split_source_stems'] = {k: sorted(v) for k, v in stems.items() if len(v)>1}
    report['conflicting_identical_images'] = [records for records in hashes.values() if len({str(r['labels']) for r in records})>1]
    report['duplicate_image_records'] = sum(len(v)-1 for v in hashes.values())
    report['limitations'] = 'Filename stems are only a source-family heuristic. This does not prove semantic label accuracy or scene independence.'
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dataset', default='training/clean_dataset')
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    target = Path(args.output)
    if target.exists():
        raise ValueError('Use a new report path')
    report = audit(Path(args.dataset))
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(report, indent=2))
    print(json.dumps({k: v for k, v in report.items() if k not in ('issues', 'conflicting_identical_images')}, indent=2))
    print('label issues:', len(report['issues']), 'conflicting duplicate groups:', len(report['conflicting_identical_images']))


if __name__ == '__main__':
    main()
