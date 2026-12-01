"""Audit downloaded DaSCI XML labels automatically after acquisition completes."""
from collections import Counter
import json
from pathlib import Path
import time
import xml.etree.ElementTree as ET
from PIL import Image


def main():
    root = Path('training/datasets/dasci-detection-20261008')
    output = Path('training/results/dasci-review-20261008')
    output.mkdir(parents=True, exist_ok=True)
    state = output / 'status.json'
    state.write_text(json.dumps({'state':'WAITING_FOR_DOWNLOAD'}))
    deadline = time.monotonic() + 8*3600
    while time.monotonic() < deadline:
        try:
            status = json.loads((root/'status.json').read_text())
        except (FileNotFoundError, json.JSONDecodeError):
            time.sleep(10)
            continue
        if status.get('state') == 'READY_FOR_REVIEW':
            break
        time.sleep(10)
    else:
        raise RuntimeError('Download did not finish within eight hours')
    state.write_text(json.dumps({'state':'AUDITING'}))
    records, issues, counts = [], [], Counter()
    for folder, image_folder, label_folder in [('Knife_detection','Images','annotations'),('Pistol detection','Weapons','xmls')]:
        images = {p.stem.lower(): p for p in (root/folder/image_folder).iterdir() if p.suffix.lower() in {'.jpg','.jpeg','.png'}}
        matched = set()
        for label in sorted((root/folder/label_folder).glob('*.xml')):
            try:
                xml = ET.parse(label).getroot()
                image = images.get(label.stem.lower())
                if image is None:
                    raise ValueError('Missing matching image')
                matched.add(image.stem.lower())
                with Image.open(image) as picture:
                    width, height = picture.size
                    picture.verify()
                declared = (int(xml.findtext('size/width')), int(xml.findtext('size/height')))
                if declared != (width,height):
                    raise ValueError(f'Dimension mismatch: XML {declared}, image {(width,height)}')
                boxes=[]
                for obj in xml.findall('object'):
                    name=obj.findtext('name')
                    box=[float(obj.findtext('bndbox/'+k)) for k in ('xmin','ymin','xmax','ymax')]
                    if not (0 <= box[0] < box[2] <= width and 0 <= box[1] < box[3] <= height):
                        raise ValueError(f'Invalid box: {box}')
                    counts[name]+=1
                    boxes.append({'class':name,'bbox_xyxy':box})
                records.append({'image':str(image),'label':str(label),'width':width,'height':height,'boxes':boxes})
            except Exception as error:
                issues.append({'label':str(label),'error':str(error)})
        issues.extend({'image':str(image),'error':'Missing XML'} for stem,image in images.items() if stem not in matched)
    report={'state':'STRUCTURAL_AUDIT_COMPLETE','images_parsed':len(records),'class_instances':dict(counts),
            'download_failures':status.get('failures'), 'issues':issues,'records':records,
            'notice':'Structural checks only. Visual label review, duplicate/sequence grouping and independent split construction required before training.'}
    (output/'audit.json').write_text(json.dumps(report,indent=2))
    state.write_text(json.dumps({k:v for k,v in report.items() if k not in ('records','issues')},indent=2))
    print(json.dumps({'images':len(records),'issues':len(issues),'classes':dict(counts)}))


if __name__ == '__main__':
    main()
