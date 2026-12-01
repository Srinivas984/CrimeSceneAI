"""Prepare reversible sampling lists; never mutate source labels or held-out splits."""
import hashlib
import json
from pathlib import Path
import random
import yaml


def main():
    root = Path('training/datasets/weapon-specialist-20261009').resolve()
    output = Path('training/datasets/weapon-balanced-reviewed-20261010').resolve()
    output.mkdir(parents=True, exist_ok=False)
    reviewed = json.loads(Path('training/results/hammer-review-20261010/index.json').read_text())
    flags = {
        1:'possible missing toy-hammer annotation',
        8:'statue depiction', 16:'ambiguous wooden tool', 17:'axe-like tool',
        33:'illustrated/product graphic',35:'rendered illustration',
        43:'full-resolution confirmed visible knife without corresponding box',
        54:'visible folding knife without corresponding box',
        58:'multiple ambiguous axe-like tools',
        62:'gavel rather than target workshop hammer',72:'axe-like tool',
        82:'tool collage with incomplete/ambiguous annotation'}
    excluded = {reviewed[i]['image']: reason for i,reason in flags.items()}
    groups = {'hammer': [], 'other_positive': [], 'empty': []}
    label_hashes = {}
    for image in sorted((root/'train/images').iterdir()):
        if str(image) in excluded:
            continue
        label = root/'train/labels'/(image.stem+'.txt')
        rows = label.read_text().splitlines()
        classes = {int(row.split()[0]) for row in rows}
        group = 'hammer' if 2 in classes else 'other_positive' if classes else 'empty'
        groups[group].append(str(image))
        label_hashes[str(label)] = hashlib.sha256(label.read_bytes()).hexdigest()
    # Bounded repeat sampling is not new data and does not claim extra independent examples.
    paths = groups['other_positive'] + groups['empty'] + groups['hammer']*6
    random.Random(42).shuffle(paths)
    (output/'train.txt').write_text('\n'.join(paths)+'\n')
    config = yaml.safe_load((root/'data.yaml').read_text())
    config['train'] = str(output/'train.txt')
    (output/'data.yaml').write_text(yaml.safe_dump(config,sort_keys=False))
    report = {'state':'PREPARED_NOT_TRAINED', 'unique_images':sum(map(len,groups.values())),
              'training_entries':len(paths), 'groups':{k:len(v) for k,v in groups.items()},
              'hammer_repeat_factor':6, 'excluded':excluded, 'label_hashes':label_hashes,
              'notice':'All 16 initially flagged images inspected at full resolution; indices 45,49,60,85 restored after inspection disproved thumbnail concerns. Remaining flags include precautionary class-scope exclusions, not all annotation errors. Other images received contact-sheet review only. Source files unchanged. Empty labels remain unverified. Validation/test paths unchanged. Repetition adds no independent data.'}
    (output/'manifest.json').write_text(json.dumps(report,indent=2))
    print(json.dumps({k:v for k,v in report.items() if k not in ('excluded','label_hashes')},indent=2))


if __name__ == '__main__':
    main()
