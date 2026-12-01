"""Render deterministic full-box review sheets from the structural audit."""
import json
from pathlib import Path
from collections import defaultdict
from PIL import Image, ImageDraw, ImageOps


def main():
    root = Path('training/results/dasci-review-20261008')
    report = json.loads((root/'audit.json').read_text())
    grouped = defaultdict(list)
    for record in report['records']:
        for name in {box['class'] for box in record['boxes']}:
            grouped[name].append(record)
    selected = {}
    for name, records in grouped.items():
        records.sort(key=lambda r: (min((b['bbox_xyxy'][2]-b['bbox_xyxy'][0])*(b['bbox_xyxy'][3]-b['bbox_xyxy'][1])/(r['width']*r['height']) for b in r['boxes'] if b['class']==name),r['image']))
        indices = sorted({round(i*(len(records)-1)/31) for i in range(32)})
        selected[name] = [records[i] for i in indices]
        for page in range(2):
            sheet = Image.new('RGB',(1280,1120),'white')
            for position, record in enumerate(selected[name][page*16:(page+1)*16]):
                with Image.open(record['image']) as source:
                    picture = ImageOps.contain(source.convert('RGB'),(320,240))
                pen = ImageDraw.Draw(picture)
                for box in record['boxes']:
                    x1,y1,x2,y2=box['bbox_xyxy']
                    pen.rectangle((x1*picture.width/record['width'],y1*picture.height/record['height'],x2*picture.width/record['width'],y2*picture.height/record['height']),outline='red',width=2)
                x,y=position%4*320,position//4*280
                sheet.paste(picture,(x,y))
                ImageDraw.Draw(sheet).text((x+3,y+245),Path(record['image']).name,fill='black')
            sheet.save(root/f'{name}-review-{page+1}.jpg')
    (root/'sample-index.json').write_text(json.dumps(selected,indent=2))


if __name__ == '__main__':
    main()
