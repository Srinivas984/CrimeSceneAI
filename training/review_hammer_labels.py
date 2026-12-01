"""Render all existing hammer training annotations for human/visual review."""
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageOps


def main():
    root = Path('training/datasets/weapon-specialist-20261009/train')
    output = Path('training/results/hammer-review-20261010')
    output.mkdir(parents=True, exist_ok=False)
    records = []
    for image in sorted((root/'images').iterdir()):
        rows = [list(map(float, line.split())) for line in
                (root/'labels'/(image.stem+'.txt')).read_text().splitlines()]
        if any(row[0] == 2 for row in rows):
            records.append({'image': str(image.resolve()), 'boxes': rows})
    for start in range(0, len(records), 16):
        sheet = Image.new('RGB', (1280, 1120), 'white')
        for index, record in enumerate(records[start:start+16]):
            with Image.open(record['image']) as source:
                picture = ImageOps.contain(source.convert('RGB'), (320, 240))
            pen = ImageDraw.Draw(picture)
            for cls,x,y,w,h in record['boxes']:
                pen.rectangle(((x-w/2)*picture.width,(y-h/2)*picture.height,
                               (x+w/2)*picture.width,(y+h/2)*picture.height),
                              outline='red' if cls == 2 else 'blue', width=2)
            left,top = index%4*320,index//4*280
            sheet.paste(picture, (left,top))
            ImageDraw.Draw(sheet).text((left+4,top+245),f'Index {start+index}',fill='black')
        sheet.save(output/f'page-{start//16+1}.jpg')
    (output/'index.json').write_text(json.dumps(records,indent=2))
    print(f'{len(records)} hammer-positive images, {(len(records)+15)//16} pages')


if __name__ == '__main__':
    main()
