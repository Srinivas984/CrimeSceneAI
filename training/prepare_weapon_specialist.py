"""Build an isolated three-class development dataset; keep new sequences in train."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import shutil
import yaml


def main():
    output = Path('training/datasets/weapon-specialist-20261009').resolve()
    output.mkdir(parents=True, exist_ok=False)
    audit = json.loads(Path('training/results/dasci-review-20261008/audit.json').read_text())
    overlap = json.loads(Path('training/results/dasci-review-20261008/overlap.json').read_text())
    excluded = {Path(r['public']).resolve() for r in overlap['cross_dataset_matches']}
    flagged = {'armas (489).jpg', 'armas (1991).jpg', 'armas (1252).jpg'}
    recovery = Path('training/datasets/recovery-20260930').resolve()
    manifest = json.loads((recovery/'manifest.json').read_text())
    reviewed = json.loads(Path('training/results/label-review-20261005/findings.json').read_text())
    bad_old = {r['image'] for r in reviewed['findings'] if r['status'].startswith('VISUALLY_VERIFIED')}
    mapping = {4:0,8:1,3:2}
    records, exclusions = [], []
    seen = set()
    heldout = set()
    clean = Path('training/clean_dataset').resolve()
    for split in ('valid','test'):
        heldout.update(hashlib.sha256(p.read_bytes()).hexdigest() for p in (clean/split/'images').iterdir() if p.is_file())
    def add(image, split, rows, origin):
        digest = hashlib.sha256(image.read_bytes()).hexdigest()
        if split == 'train' and (digest in seen or digest in heldout):
            exclusions.append({'image':str(image),'reason':'duplicate_or_heldout_hash'})
            return
        if split == 'train':
            seen.add(digest)
        name = f'{origin}_{image.stem}'
        target = output/split/'images'/(name+image.suffix.lower())
        labels = output/split/'labels'/(name+'.txt')
        target.parent.mkdir(parents=True,exist_ok=True)
        labels.parent.mkdir(parents=True,exist_ok=True)
        shutil.copy2(image,target)
        labels.write_text('\n'.join(rows)+ ('\n' if rows else ''))
        records.append({'source':str(image),'split':split,'sha256':digest,'boxes':len(rows),'output':str(target)})
    for entry in manifest['retained']:
        if entry['split'] != 'train':
            continue
        image = recovery/'train/images'/Path(entry['source']).name
        label = recovery/'train/labels'/(image.stem+'.txt')
        if image.name in bad_old:
            exclusions.append({'image':str(image),'reason':'reviewed_label_error'})
            continue
        if hashlib.sha256(image.read_bytes()).hexdigest()!=entry['sha256'] or hashlib.sha256(label.read_bytes()).hexdigest()!=entry['label_sha256']:
            raise ValueError('Recovery source changed')
        rows=[]
        for line in label.read_text().splitlines():
            fields=line.split()
            if fields and int(fields[0]) in mapping:
                rows.append(str(mapping[int(fields[0])])+' '+' '.join(fields[1:]))
        add(image,'train',rows,'existing')
    for source_split, split in [('valid','val'),('test','test')]:
        for image in sorted((clean/source_split/'images').iterdir()):
            if image.suffix.lower() not in {'.jpg','.jpeg','.png'}:
                continue
            rows=[]
            for line in (clean/source_split/'labels'/(image.stem+'.txt')).read_text().splitlines():
                fields=line.split()
                if fields and int(fields[0]) in mapping:
                    rows.append(str(mapping[int(fields[0])])+' '+' '.join(fields[1:]))
            add(image,split,rows,'existing')
    for item in audit['records']:
        image=Path(item['image']).resolve()
        if image in excluded or image.name in flagged:
            exclusions.append({'image':str(image),'reason':'overlap_candidate_or_visual_flag'})
            continue
        rows=[]
        for box in item['boxes']:
            cls={'pistol':0,'knife':1}[box['class']]
            x1,y1,x2,y2=box['bbox_xyxy']
            rows.append(f'{cls} {(x1+x2)/2/item["width"]:.9f} {(y1+y2)/2/item["height"]:.9f} {(x2-x1)/item["width"]:.9f} {(y2-y1)/item["height"]:.9f}')
        add(image,'train',rows,'dasci')
    config={'path':str(output),'train':str(output/'train/images'),'val':str(output/'val/images'),'test':str(output/'test/images'),'names':['Handgun','Knife','Hammer']}
    (output/'data.yaml').write_text(yaml.safe_dump(config,sort_keys=False))
    report={'state':'DEVELOPMENT_CANDIDATE','counts':dict(Counter(r['split'] for r in records)),
        'records':records,'exclusions':exclusions,
        'notice':'New DaSCI images are training-only, so its video sequences are not randomly split. Existing held-out splits are preserved. Visual review is partial and near-duplicate detection incomplete. Three-class metrics cannot be compared directly with 13-class mAP. Background labels reflect existing annotation completeness.'}
    (output/'manifest.json').write_text(json.dumps(report,indent=2))
    print(json.dumps({'counts':report['counts'],'exclusions':len(exclusions)}))


if __name__ == '__main__':
    main()
