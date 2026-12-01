"""Measure production weapon-only AP on original held-out test images."""
import json
import hashlib
from pathlib import Path
import yaml


def main():
    from ultralytics import YOLO
    from training.benchmark_compare import validate_class_mapping
    output = Path('training/experiments/weapon-specialist-20261009/baseline-weapons')
    output.mkdir(parents=True, exist_ok=False)
    source = Path('training/clean_dataset/data.yaml').resolve()
    config = yaml.safe_load(source.read_text())
    config['path'] = str(source.parent)
    resolved = output/'data.yaml'
    resolved.write_text(yaml.safe_dump(config))
    weights = Path('models/evidence_yolov8.pt')
    digest = hashlib.sha256(weights.read_bytes()).hexdigest()
    model = YOLO(str(weights))
    validate_class_mapping(model.names, config['names'])
    # CPU keeps the active training job's GPU memory available.
    import torch
    torch.set_num_threads(2)
    metrics = model.val(data=str(resolved.resolve()),split='test',imgsz=640,
                        batch=4,workers=0,device='cpu',plots=False,
                        project=str(output.resolve()),name='validation')
    rows=[]
    for position, class_id in enumerate(metrics.box.ap_class_index):
        name=metrics.names[int(class_id)]
        if name in ('Handgun','Knife','Hammer'):
            rows.append({'class':name,'instances':int(metrics.nt_per_class[int(class_id)]),
                         'AP50':float(metrics.box.ap50[position]),
                         'AP50_95':float(metrics.box.ap[position])})
    if len(rows)!=3 or hashlib.sha256(weights.read_bytes()).hexdigest()!=digest:
        raise ValueError('Missing target class or checkpoint changed')
    report={'checkpoint_sha256':digest,'classes':rows,
            'mAP50':sum(r['AP50'] for r in rows)/3,
            'mAP50_95':sum(r['AP50_95'] for r in rows)/3,
            'notice':'Mean over Handgun, Knife, Hammer only on the original clean test split. '
                      'Same images as specialist test; class mapping follows names. '
                      'CPU baseline vs GPU candidate may cause small numerical differences. '
                      'Test support is small: no general real-world accuracy claim.'}
    (output/'metrics.json').write_text(json.dumps(report,indent=2))
    print(json.dumps(report,indent=2))


if __name__ == '__main__':
    main()
