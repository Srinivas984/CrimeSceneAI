"""Audit KIT annotations, isolate capture dates and create a three-class dataset."""
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import random
import re
import shutil
from PIL import Image, ImageDraw, ImageOps
import yaml
from training.audit_public_overlap import dhash

RAW = Path('training/datasets/kit-bimanual-20261020/raw/bimacs_object_detection_data').resolve()
OUT = Path('training/datasets/kit-weapons-20261020').resolve()


def parse_labels(text, names):
    boxes = []
    for line in text.splitlines():
        fields = line.split()
        if len(fields) != 5:
            raise ValueError('Expected class and four normalized coordinates')
        cls = int(fields[0])
        x,y,w,h = map(float,fields[1:])
        if not 0 <= cls < len(names) or not (0 < w <= 1 and 0 < h <= 1 and
            -.00001 <= x-w/2 <= x+w/2 <= 1.00001 and -.00001 <= y-h/2 <= y+h/2 <= 1.00001):
            raise ValueError('Invalid box or class ID')
        if names[cls] in ('knife','hammer'):
            boxes.append([{'knife':1,'hammer':2}[names[cls]],x,y,w,h])
    return boxes


def main():
    OUT.mkdir(parents=True,exist_ok=False)
    names = (RAW/'object_class_names.txt').read_text().splitlines()
    if names[2] != 'knife' or names[6] != 'hammer':
        raise ValueError('Unexpected provider mapping')
    records,excluded = [],[]
    for image in sorted((RAW/'images').glob('*.jpg')):
        label = RAW/'labels'/(image.stem+'.txt')
        try:
            boxes = parse_labels(label.read_text(),names)
            match = re.match(r'(recording|snapshot)_(\d{2}-\d{2}-\d{4})_',image.name)
            if not match:
                raise ValueError('Capture date unavailable')
            with Image.open(image) as source:
                width,height = source.size
                source.verify()
            records.append({'source':str(image),'label_source':str(label),'date':match[2],
                'sha256':hashlib.sha256(image.read_bytes()).hexdigest(),
                'label_sha256':hashlib.sha256(label.read_bytes()).hexdigest(),
                'dhash':dhash(image),'width':width,'height':height,'boxes':boxes})
        except (ValueError,OSError) as error:
            excluded.append({'image':str(image),'reason':str(error)})
    dates = sorted({r['date'] for r in records})
    random.Random(42).shuffle(dates)
    if len(dates) < 4:
        raise ValueError('Insufficient capture dates for grouped holdouts')
    # Freeze capture-date split before model evaluation; keep same recording together.
    n = max(1,round(len(dates)*.2))
    date_split = {d:('test' if i<n else 'val' if i<2*n else 'train') for i,d in enumerate(dates)}
    prior = []
    for path in Path('training/clean_dataset').glob('*/images/*'):
        if path.suffix.lower() in ('.jpg','.jpeg','.png'):
            prior.append((str(path),hashlib.sha256(path.read_bytes()).hexdigest(),dhash(path)))
    exact_seen,accepted = {},[]
    for r in sorted(records,key=lambda r:({'test':0,'val':1,'train':2}[date_split[r['date']]],r['source'])):
        split = date_split[r['date']]
        matches = [p for p,sha,dh in prior if sha == r['sha256'] or (dh ^ r['dhash']).bit_count() <= 4]
        if matches or r['sha256'] in exact_seen:
            excluded.append({'image':r['source'],'reason':'existing_overlap_candidate_or_exact_duplicate','matches':matches})
            continue
        exact_seen[r['sha256']] = split
        accepted.append(dict(r,split=split))
    # No claim that a capture-date split contains different rooms or tool instances.
    stats = defaultdict(Counter)
    for r in accepted:
        split=r['split']
        stats[split]['images'] += 1
        stats[split]['empty_target_labels'] += not r['boxes']
        for cls,*_ in r['boxes']:
            stats[split][{1:'Knife',2:'Hammer'}[cls]] += 1
        source=Path(r['source'])
        target=OUT/split/'images'/source.name
        target.parent.mkdir(parents=True,exist_ok=True)
        label=OUT/split/'labels'/(source.stem+'.txt')
        label.parent.mkdir(parents=True,exist_ok=True)
        shutil.copy2(source,target)
        label.write_text('\n'.join(' '.join(map(str,b)) for b in r['boxes']) + ('\n' if r['boxes'] else ''))
        r['output']=str(target)
    config={'path':str(OUT),'train':str(OUT/'train/images'),'val':str(OUT/'val/images'),
            'test':str(OUT/'test/images'),'names':['Handgun','Knife','Hammer']}
    (OUT/'data.yaml').write_text(yaml.safe_dump(config,sort_keys=False))
    report={'state':'PREPARED_PENDING_VISUAL_REVIEW','provider_names':names,'date_split':date_split,
        'stats':dict(stats),'records':accepted,'excluded':excluded,
        'notice':'Capture dates kept separate. Subjects not identified by archive filenames; tools and room may recur across dates. Existing-dataset dHash <=4 candidates excluded conservatively; not proof of independent sources. Same-date video frames remain correlated. No handgun examples in KIT.'}
    (OUT/'manifest.json').write_text(json.dumps(report,indent=2))
    review=OUT/'review'
    review.mkdir()
    selected=[]
    for split in ('train','val','test'):
        for cls in (1,2):
            pool=[r for r in accepted if r['split']==split and any(b[0]==cls for b in r['boxes'])]
            if not pool:
                raise ValueError(f'Missing class {cls} in {split}')
            picks=[pool[i] for i in sorted({round(j*(len(pool)-1)/15) for j in range(16)})]
            sheet=Image.new('RGB',(1280,1120),'white')
            for i,r in enumerate(picks):
                with Image.open(r['source']) as source:
                    picture=ImageOps.contain(source.convert('RGB'),(320,240))
                pen=ImageDraw.Draw(picture)
                for c,x,y,w,h in r['boxes']:
                    pen.rectangle(((x-w/2)*picture.width,(y-h/2)*picture.height,
                        (x+w/2)*picture.width,(y+h/2)*picture.height),outline='red' if c==2 else 'blue',width=2)
                x,y=i%4*320,i//4*280
                sheet.paste(picture,(x,y))
                ImageDraw.Draw(sheet).text((x+3,y+245),f'{split} class {cls} / {len(selected)}',fill='black')
                selected.append(r)
            sheet.save(review/f'{split}-{cls}.jpg')
    (review/'index.json').write_text(json.dumps(selected,indent=2))
    print(json.dumps({'stats':dict(stats),'dates':date_split,'excluded':len(excluded)},indent=2))


if __name__ == '__main__':
    main()
