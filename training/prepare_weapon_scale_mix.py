"""Train-only whole-image scale augmentation; original files and holdouts preserved."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import random
from PIL import Image, ImageOps, ImageDraw
import yaml


def scale_boxes(rows, width, height, left, top, canvas=640):
    return [[int(c),(x*width+left)/canvas,(y*height+top)/canvas,w*width/canvas,h*height/canvas]
            for c,x,y,w,h in rows]


def read_boxes(image):
    path=image.parent.parent/'labels'/(image.stem+'.txt')
    rows=[list(map(float,line.split())) for line in path.read_text().splitlines()]
    for c,x,y,w,h in rows:
        if c not in (0,1,2) or not (0<w<=1 and 0<h<=1 and
            -.00001<=x-w/2<=x+w/2<=1.00001 and -.00001<=y-h/2<=y+h/2<=1.00001):
            raise ValueError(f'Invalid source box: {path}')
    return rows


def main():
    output=Path('training/datasets/weapon-scale-mix-20261118').resolve()
    base=Path('training/datasets/weapon-label-correction-20261025').resolve()
    config=yaml.safe_load((base/'data.yaml').read_text())
    paths=(base/'train.txt').read_text().splitlines()
    unique=sorted(set(paths))
    rng=random.Random(42)
    pool=[]
    for path in unique:
        image=Path(path)
        rows=read_boxes(image)
        if rows:
            pool.append((image,rows))
    selected={}
    for cls in range(3):
        candidates=[p for p in pool if any(b[0]==cls for b in p[1])]
        rng.shuffle(candidates)
        # Bounded KIT contribution; these frames use few physical tool instances.
        kit=[p for p in candidates if 'kit-weapons-20261020' in str(p[0])][:25]
        other=[p for p in candidates if 'kit-weapons-20261020' not in str(p[0])][:100]
        for image,rows in other+kit:
            selected[str(image)]=rows
    # Verify selected source images are absent byte-for-byte from known holdouts.
    existing=Path('training/datasets/weapon-specialist-20261009')
    kitroot=Path('training/datasets/kit-weapons-20261020')
    holdout_images=[p for root in (existing,kitroot) for split in ('val','test')
                    for p in (root/split/'images').iterdir() if p.is_file()]
    holdout_hashes={hashlib.sha256(p.read_bytes()).hexdigest() for p in holdout_images}
    output.mkdir(parents=True,exist_ok=False)
    (output/'train/images').mkdir(parents=True)
    (output/'train/labels').mkdir(parents=True)
    records=[]
    review=Image.new('RGB',(1280,800),'white')
    for index,(source,rows) in enumerate(sorted(selected.items())):
        source=Path(source)
        digest=hashlib.sha256(source.read_bytes()).hexdigest()
        if digest in holdout_hashes:
            raise ValueError(f'Training/holdout duplicate: {source}')
        label=source.parent.parent/'labels'/(source.stem+'.txt')
        with Image.open(source) as picture:
            scaled=ImageOps.contain(picture.convert('RGB'),(224 if index%2 else 320,)*2)
        left=rng.randrange(641-scaled.width)
        top=rng.randrange(641-scaled.height)
        canvas=Image.new('RGB',(640,640),(114,114,114))
        canvas.paste(scaled,(left,top))
        boxes=scale_boxes(rows,scaled.width,scaled.height,left,top)
        target=output/'train/images'/f'scale_{index:04d}.jpg'
        canvas.save(target,quality=95)
        target_label=output/'train/labels'/(target.stem+'.txt')
        target_label.write_text('\n'.join(' '.join(map(str,b)) for b in boxes)+'\n')
        records.append({'source':str(source),'source_sha256':digest,
            'source_label_sha256':hashlib.sha256(label.read_bytes()).hexdigest(),
            'output':str(target),'output_sha256':hashlib.sha256(target.read_bytes()).hexdigest(),
            'scaled_dimensions':[scaled.width,scaled.height],'offset':[left,top],'boxes':boxes})
        if index<16:
            pen=ImageDraw.Draw(canvas)
            for c,x,y,w,h in boxes:
                pen.rectangle(((x-w/2)*640,(y-h/2)*640,(x+w/2)*640,(y+h/2)*640),outline='red',width=2)
            review.paste(canvas.resize((320,200)),(index%4*320,index//4*200))
    review.save(output/'scale-review.jpg')
    allpaths=paths+[r['output'] for r in records]
    rng.shuffle(allpaths)
    (output/'train.txt').write_text('\n'.join(allpaths)+'\n')
    # Existing validation is retained in full. Add a bounded date-isolated KIT
    # validation subset so model selection includes both domains.
    kitmanifest=json.loads((kitroot/'manifest.json').read_text())
    valrecords=[r for r in kitmanifest['records'] if r['split']=='val']
    rng.shuffle(valrecords)
    kitval=valrecords[:200]
    oldval=sorted(str(p.resolve()) for p in (existing/'val/images').iterdir() if p.is_file())
    valpaths=oldval+[r['output'] for r in kitval]
    (output/'val.txt').write_text('\n'.join(valpaths)+'\n')
    config['train']=str(output/'train.txt')
    config['val']=str(output/'val.txt')
    (output/'data.yaml').write_text(yaml.safe_dump(config,sort_keys=False))
    report={'state':'PREPARED','original_train_entries':len(paths),'augmented_images':len(records),
        'training_entries':len(allpaths),'augmented_class_instances':dict(Counter(int(b[0]) for r in records for b in r['boxes'])),
        'validation_images':len(valpaths),'kit_validation_images':[r['output'] for r in kitval],
        'records':records,'notice':'Derived train-only scale augmentation, not new independent photos. Whole source image retained; all source boxes transformed. Gray padding does not simulate a physical room. Source label completeness not guaranteed. Existing/KIT validation data used for selection; test/showcase excluded. Original images and labels unchanged.'}
    (output/'manifest.json').write_text(json.dumps(report,indent=2))
    print(json.dumps({k:v for k,v in report.items() if k not in ('records','kit_validation_images')},indent=2))


if __name__=='__main__':
    main()
