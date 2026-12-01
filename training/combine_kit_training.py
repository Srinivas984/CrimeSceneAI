"""Add date-isolated KIT training frames to the existing weapon sampling list."""
from collections import Counter, defaultdict
import json
from pathlib import Path
import random
import re
import yaml


def select_frames(records, limit=5):
    if limit < 1:
        raise ValueError('Frame limit must be positive')
    groups = defaultdict(list)
    for record in records:
        if record['split'] != 'train' or not record['boxes']:
            continue
        stem = Path(record['output']).stem
        group = re.sub(r'_rgb_frame_\d+$','',stem)
        # Snapshot captures on the same date are also bounded.
        if stem.startswith('snapshot_'):
            group = 'snapshot_' + record['date']
        groups[group].append(record)
    selected=[]
    for group,items in sorted(groups.items()):
        items.sort(key=lambda r:r['output'])
        count=min(limit,len(items))
        indices=sorted({round(j*(len(items)-1)/(count-1))
                        for j in range(count)}) if count>1 else [0]
        selected.extend(items[i] for i in indices)
    return selected


def main():
    kit=Path('training/datasets/kit-weapons-20261020').resolve()
    output=Path('training/datasets/weapon-kit-combined-20261020').resolve()
    report=json.loads((kit/'manifest.json').read_text())
    review=json.loads((kit/'review/decision.json').read_text())
    if review['decision'] != 'ACCEPT_FOR_EXPERIMENT':
        raise ValueError('Visual review must accept the dataset first')
    selected=select_frames(report['records'])
    if not selected:
        raise ValueError('No new training examples')
    old=Path('training/datasets/weapon-balanced-reviewed-20261010')
    original=(old/'train.txt').read_text().splitlines()
    paths=original+[r['output'] for r in selected]
    random.Random(42).shuffle(paths)
    output.mkdir(parents=True,exist_ok=False)
    (output/'train.txt').write_text('\n'.join(paths)+'\n')
    config=yaml.safe_load((old/'data.yaml').read_text())
    config['train']=str(output/'train.txt')
    # Select on the unchanged old validation split. KIT holdouts stay independent.
    (output/'data.yaml').write_text(yaml.safe_dump(config,sort_keys=False))
    counts=Counter({1:0,2:0})
    for r in selected:
        counts.update(int(b[0]) for b in r['boxes'])
    manifest={'state':'PREPARED','new_kit_images':len(selected),
        'new_kit_boxes':dict(counts),'train_entries':len(paths),'kit_records':selected,
        'kit_evaluation_yaml':str(kit/'data.yaml'),
        'notice':'Maximum 5 positive frames per recording; snapshot groups capped at 5 per capture date. No KIT val/test frames enter training. Existing validation/test paths unchanged. Existing repeated samples are preserved. New dates do not imply new physical tools/rooms.'}
    (output/'manifest.json').write_text(json.dumps(manifest,indent=2))
    print(json.dumps({k:v for k,v in manifest.items() if k!='kit_records'},indent=2))


if __name__ == '__main__':
    main()
