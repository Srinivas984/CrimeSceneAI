"""Create a conservative candidate dataset, preserving every original artifact."""
import argparse
import hashlib
import json
import shutil
from collections import defaultdict
from pathlib import Path

import yaml

from training.audit_labels import validate_label


def prepare(source, destination):
    source, destination = Path(source).resolve(), Path(destination).resolve()
    if destination.exists():
        raise ValueError('Use a new destination')
    config = yaml.safe_load((source/'data.yaml').read_text())
    groups = defaultdict(list)
    for split in ('train', 'val', 'test'):
        folder = source/config[split]
        for image in sorted(folder.iterdir()):
            if image.suffix.lower() not in {'.png', '.jpg', '.jpeg', '.webp', '.bmp'}:
                continue
            label = folder.parent/'labels'/f'{image.stem}.txt'
            if not label.exists():
                raise ValueError(f'Missing label: {label}')
            lines = [line.strip() for line in label.read_text().splitlines() if line.strip()]
            if any(validate_label(line, len(config['names'])) for line in lines):
                raise ValueError(f'Invalid label: {label}')
            canonical = sorted(tuple(map(float, line.split())) for line in lines)
            digest = hashlib.sha256(image.read_bytes()).hexdigest()
            groups[digest].append((split, image, label, canonical))
    destination.mkdir(parents=True)
    manifest = {'source': str(source), 'status': 'IN_PROGRESS', 'retained': [], 'excluded': [],
                'notice': 'Candidate copy only. No new background labels; no showcase images. Class IDs and original splits preserved.'}
    for digest, records in groups.items():
        reason = ('cross_split_duplicate' if len({r[0] for r in records}) > 1 else
                  'inconsistent_annotations' if len({str(r[3]) for r in records}) > 1 else None)
        if reason:
            manifest['excluded'].extend({'source': str(r[1]), 'reason': reason, 'sha256': digest} for r in records)
            continue
        split, image, label, _ = records[0]
        image_out = destination/split/'images'/image.name
        label_out = destination/split/'labels'/label.name
        image_out.parent.mkdir(parents=True, exist_ok=True)
        label_out.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(image, image_out)
        shutil.copy2(label, label_out)
        if hashlib.sha256(image_out.read_bytes()).hexdigest() != digest:
            raise ValueError('Copy integrity failure')
        manifest['retained'].append({'source': str(image), 'split': split, 'sha256': digest,
                                     'label_sha256': hashlib.sha256(label.read_bytes()).hexdigest()})
        manifest['excluded'].extend({'source': str(r[1]), 'reason': 'redundant_exact_copy', 'sha256': digest} for r in records[1:])
    for split in ('train', 'val', 'test'):
        config[split] = str(destination/split/'images')
    config['path'] = str(destination)
    (destination/'data.yaml').write_text(yaml.safe_dump(config, sort_keys=False))
    manifest['status'] = 'COMPLETE'
    (destination/'manifest.json').write_text(json.dumps(manifest, indent=2))
    return manifest


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', default='training/clean_dataset')
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    result = prepare(args.source, args.output)
    print({key: len(result[key]) for key in ('retained', 'excluded')})
