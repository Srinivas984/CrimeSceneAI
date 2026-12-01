"""Curate a reproducible train-only KIT tool-contrast supplement; preserve all holdouts."""
import json
from pathlib import Path
from collections import Counter
import yaml


def main():
    base = Path('training/datasets/weapon-scale-mix-20261118')
    kit = Path('training/datasets/kit-weapons-20261020')
    out = Path('training/datasets/weapon-tool-contrast-v1').resolve()
    records = json.loads((kit/'manifest.json').read_text())['records']
    original = (base/'train.txt').read_text().splitlines()
    existing = {Path(p).resolve() for p in original}
    held = [r['dhash'] for r in records if r['split'] != 'train']
    selected, counts = [], Counter()
    for r in records:
        p = Path(r['output']).resolve()
        if r['split'] != 'train' or p in existing:
            continue
        ids = {int(line.split()[0]) for line in Path(r['label_source']).read_text().splitlines() if line.strip()}
        if not r['boxes'] and not ids.intersection({3, 5, 14}):
            continue
        kind = 'positive' if r['boxes'] else 'lookalike_negative'
        key = (p.stem.split('_rgb_frame_')[0] if not p.stem.startswith('snapshot_') else r['date'], kind)
        if counts[key] >= 2 or any((r['dhash'] ^ h).bit_count() <= 4 for h in held):
            continue
        held.append(r['dhash'])
        selected.append(dict(path=str(p), kind=kind, sha256=r['sha256'], date=r['date']))
        counts[key] += 1
    if not selected:
        raise ValueError('No eligible samples')
    out.mkdir(exist_ok=False)
    (out/'train.txt').write_text('\n'.join(original+[r['path'] for r in selected])+'\n')
    config = yaml.safe_load((base/'data.yaml').read_text())
    config['train'] = str(out/'train.txt')
    (out/'data.yaml').write_text(yaml.safe_dump(config))
    (out/'supplement.json').write_text(json.dumps(selected, indent=2))
    print(Counter(r['kind'] for r in selected))


if __name__ == '__main__':
    main()
