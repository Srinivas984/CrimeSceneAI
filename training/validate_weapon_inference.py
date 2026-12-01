"""Compare full-frame and tiled inference on validation only; export error samples."""
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import time
from PIL import Image, ImageDraw, ImageOps
from training.evaluate_showcase import score_image
from training.tiled_inference import tiles, merge

NAMES=['Handgun','Knife','Hammer']


def predictions(model, image, offset=(0,0)):
    result=model.predict(image,imgsz=960,conf=.25,verbose=False,save=False,device=0)[0]
    x,y=offset
    return [{'class':model.names[int(b.cls.item())], 'confidence':float(b.conf.item()),
             'bbox':[v+([x,y,x,y][i]) for i,v in enumerate(b.xyxy[0].tolist())]} for b in result.boxes]


def main():
    from ultralytics import YOLO
    output=Path('training/results/validation-inference-20261025')
    output.mkdir(parents=True,exist_ok=False)
    weights=Path('training/experiments/weapon-kit-20261020-restart1/training/candidate/weights/best.pt')
    model=YOLO(str(weights))
    if [model.names[i] for i in range(3)] != NAMES:
        raise ValueError('Unexpected model class mapping')
    status={'state':'RUNNING','completed_images':0,'split':'validation_only'}
    report={'weights_sha256':hashlib.sha256(weights.read_bytes()).hexdigest(),
            'settings':{'full_imgsz':960,'tile_pixels':320,'tile_imgsz':960,'overlap':.25,'iou':.5},
            'notice':'Validation comparison at fixed thresholds, not test accuracy. Label completeness may affect FP/FN counts.',
            'datasets':{}}
    try:
        for dataset,root in [('existing',Path('training/datasets/weapon-specialist-20261009/val')),
                             ('kit',Path('training/datasets/kit-weapons-20261020/val'))]:
            records=[]
            totals={mode:{str(t):defaultdict(Counter) for t in (.25,.55)} for mode in ('full','tiled')}
            paths=sorted((root/'images').glob('*'))
            for index,path in enumerate(paths):
                label=root/'labels'/(path.stem+'.txt')
                with Image.open(path) as source:
                    image=source.convert('RGB')
                w,h=image.size
                truth=[]
                for row in label.read_text().splitlines():
                    c,x,y,bw,bh=map(float,row.split())
                    truth.append({'class':NAMES[int(c)],'bbox':[(x-bw/2)*w,(y-bh/2)*h,(x+bw/2)*w,(y+bh/2)*h]})
                start=time.monotonic()
                full=predictions(model,image)
                full_seconds=time.monotonic()-start
                start=time.monotonic()
                tiled=[]
                for left,top,right,bottom in tiles(w,h,320,.25):
                    tiled.extend(predictions(model,image.crop((left,top,right,bottom)),(left,top)))
                tiled=merge(tiled)
                record={'source':str(path.resolve()),'image_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),
                        'label_sha256':hashlib.sha256(label.read_bytes()).hexdigest(),
                        'truth':truth,'full':full,'tiled':tiled,
                        'seconds':{'full':full_seconds,'tiled':time.monotonic()-start},'scores':{}}
                for mode in ('full','tiled'):
                    record['scores'][mode]={}
                    for threshold in (.25,.55):
                        counts=score_image(truth,record[mode],threshold)
                        record['scores'][mode][str(threshold)]={k:dict(v) for k,v in counts.items()}
                        for name,c in counts.items():
                            totals[mode][str(threshold)][name].update(c)
                records.append(record)
                status.update(dataset=dataset,completed_images=index+1,total_images=len(paths))
                (output/'status.json').write_text(json.dumps(status,indent=2))
            scores={mode:{t:{name:dict(c) for name,c in classes.items()} for t,classes in thresholds.items()}
                    for mode,thresholds in totals.items()}
            report['datasets'][dataset]={'images':len(records),'scores':scores,
                'seconds':{mode:sum(r['seconds'][mode] for r in records) for mode in ('full','tiled')}}
            (output/f'{dataset}-predictions.json').write_text(json.dumps(records,indent=2))
            # Highest-error validation examples are review candidates, not automatic relabels.
            def error(record):
                return sum(c['fn']+c['fp'] for c in record['scores']['full']['0.55'].values())
            selected=sorted(records,key=error,reverse=True)[:16]
            sheet=Image.new('RGB',(1280,1120),'white')
            for i,r in enumerate(selected):
                with Image.open(r['source']) as original:
                    pw,ph=original.size
                    pic=ImageOps.contain(original.convert('RGB'),(320,240))
                pen=ImageDraw.Draw(pic)
                for color,boxes in [('green',r['truth']),('red',[b for b in r['full'] if b['confidence']>=.55])]:
                    for box in boxes:
                        a,b,c,d=box['bbox']
                        pen.rectangle((a*pic.width/pw,b*pic.height/ph,c*pic.width/pw,d*pic.height/ph),outline=color,width=2)
                left,top=i%4*320,i//4*280
                sheet.paste(pic,(left,top))
                ImageDraw.Draw(sheet).text((left+2,top+245),f'{dataset} review {i} errors={error(r)}',fill='black')
            sheet.save(output/f'{dataset}-errors.jpg')
            (output/f'{dataset}-review-index.json').write_text(json.dumps(selected,indent=2))
            (output/'report.json').write_text(json.dumps(report,indent=2))
        status['state']='COMPLETE'
        (output/'status.json').write_text(json.dumps(status,indent=2))
        print(json.dumps(report,indent=2))
    except BaseException as error:
        status.update(state='FAILED',error=f'{type(error).__name__}: {error}')
        (output/'status.json').write_text(json.dumps(status,indent=2))
        raise


if __name__=='__main__':
    main()
