"""Identify source-ID overlap and produce conservative novel-data manifests."""
from collections import Counter, defaultdict
import json
from pathlib import Path
from PIL import Image, ImageOps, ImageDraw


def main():
    root = Path('training/datasets/openimages-weapons-20261008')
    output = Path('training/results/openimages-review-20261008/novelty')
    output.mkdir(parents=True, exist_ok=False)
    existing = defaultdict(list)
    for path in Path('training/clean_dataset').glob('*/images/*'):
        existing[path.name.split('_jpg')[0].split('.rf.')[0]].append(str(path))
    matches = json.loads(Path('training/results/openimages-review-20261008/overlap.json').read_text())['cross_dataset_matches']
    perceptual = defaultdict(list)
    for match in matches:
        perceptual[Path(match['public']).stem].append(match)
    records = json.loads((root/'manifest.json').read_text())
    accepted, excluded = [], []
    for record in records:
        identity = record['id']
        reasons = []
        if identity in existing:
            reasons.append('existing_source_id')
        if identity in perceptual:
            reasons.append('perceptual_overlap_candidate')
        if identity == '85a576810d506d48':
            reasons.append('reviewed_multi_instance_box')
        entry = dict(record, exclusion_reasons=reasons,
                     existing_source_matches=existing.get(identity, []))
        (excluded if reasons else accepted).append(entry)
    summary = {'state': 'REVIEW_REQUIRED', 'source_id_overlap_images': sum(r['id'] in existing for r in records),
        'retained_images': dict(Counter(r['split'] for r in accepted)),
        'retained_boxes': {split: dict(Counter(str(b['class_id']) for r in accepted if r['split']==split for b in r['boxes']))
                          for split in ['train','validation','test']},
        'excluded_images': len(excluded),
        'notice': 'Conservative exclusions include unconfirmed perceptual matches. Remaining images are candidates, not verified labels.'}
    (output/'summary.json').write_text(json.dumps(summary, indent=2))
    (output/'retained.json').write_text(json.dumps(accepted, indent=2))
    (output/'excluded.json').write_text(json.dumps(excluded, indent=2))
    heldout = [m for m in matches if m['existing_split'] in ('valid','test')][:12]
    sheet = Image.new('RGB', (1000, 250*len(heldout)), 'white')
    for i, match in enumerate(heldout):
        for j, key in enumerate(['public','existing']):
            with Image.open(match[key]) as im:
                preview = ImageOps.contain(im.convert('RGB'), (490,220))
            sheet.paste(preview, (j*500,i*250))
        ImageDraw.Draw(sheet).text((5,i*250+225), f"{Path(match['public']).stem} vs existing {match['existing_split']}; dHash={match['dhash_distance']}", fill='black')
    if heldout:
        sheet.save(output/'heldout-overlap.jpg')
    print(json.dumps(summary, indent=2))


if __name__ == '__main__':
    main()
