"""Apply one visually reviewed missing annotation to an isolated dataset copy."""
import hashlib
import json
from pathlib import Path
import shutil
from PIL import Image, ImageDraw
import yaml


def main():
    review=json.loads(Path('training/results/hammer-review-20261010/index.json').read_text())
    source=Path(review[43]['image'])
    label=source.parent.parent/'labels'/(source.stem+'.txt')
    out=Path('training/datasets/weapon-label-correction-20261025').resolve()
    out.mkdir(parents=True,exist_ok=False)
    before={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in (source,label)}
    with Image.open(source) as original:
        if original.size != (640,640):
            raise ValueError('Reviewed coordinates require the 640x640 source')
        picture=original.convert('RGB')
    # Full-resolution manual visual annotation: include visible blade and handle.
    x1,y1,x2,y2=73,406,484,515
    row=f'1 {(x1+x2)/1280:.9f} {(y1+y2)/1280:.9f} {(x2-x1)/640:.9f} {(y2-y1)/640:.9f}'
    (out/'train/images').mkdir(parents=True)
    (out/'train/labels').mkdir(parents=True)
    target=out/'train/images'/source.name
    shutil.copy2(source,target)
    (out/'train/labels'/(source.stem+'.txt')).write_text(label.read_text().rstrip()+'\n'+row+'\n')
    ImageDraw.Draw(picture).rectangle((x1,y1,x2,y2),outline='red',width=2)
    picture.save(out/'review.png')
    base=Path('training/datasets/weapon-kit-combined-20261020')
    paths=(base/'train.txt').read_text().splitlines()
    if str(source) in paths:
        raise ValueError('Expected previously quarantined source to be absent')
    paths.append(str(target))
    (out/'train.txt').write_text('\n'.join(paths)+'\n')
    config=yaml.safe_load((base/'data.yaml').read_text())
    config['train']=str(out/'train.txt')
    (out/'data.yaml').write_text(yaml.safe_dump(config,sort_keys=False))
    if any(hashlib.sha256(Path(p).read_bytes()).hexdigest()!=digest for p,digest in before.items()):
        raise ValueError('Source changed')
    report={'state':'PREPARED_NOT_TRAINED','source_hashes':before,'added_class':'Knife',
        'added_bbox_xyxy':[x1,y1,x2,y2],'annotation_method':'Manual full-resolution visual box',
        'existing_hammer_label':'preserved','new_training_images':1,'training_entries':len(paths),
        'notice':'Single targeted correction, not an exhaustive dataset relabel. Validation/test unchanged; no training launched.'}
    (out/'manifest.json').write_text(json.dumps(report,indent=2))
    print(json.dumps(report,indent=2))


if __name__=='__main__':
    main()
