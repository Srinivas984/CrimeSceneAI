"""Isolated scale experiment with per-domain validation comparisons; no deployment."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import time
from training.training_progress import write_status


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--resume',action='store_true')
    args=parser.parse_args()
    output=Path('training/experiments/weapon-scale-mix-20261118').resolve()
    data=Path('training/datasets/weapon-scale-mix-20261118/data.yaml').resolve()
    baseline=Path('training/experiments/weapon-kit-20261020-restart1/training/candidate/weights/best.pt').resolve()
    production=Path('models/evidence_yolov8.pt')
    digest=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
    if not data.is_file():
        raise ValueError('Prepare the dataset first')
    if args.resume:
        status=json.loads((output/'pipeline-status.json').read_text())
        if status['state']=='COMPLETE':
            raise ValueError('Experiment already complete')
        if status['production_sha256']!=digest(production) or status['baseline_sha256']!=digest(baseline):
            raise ValueError('Checkpoint changed since original run')
    else:
        output.mkdir(parents=True,exist_ok=False)
        status={'state':'STARTING','started_unix':time.time(),'production_replaced':False,
                'production_sha256':digest(production),'baseline_sha256':digest(baseline)}
    def save():
        write_status(output/'pipeline-status.json',status)
    save()
    try:
        train=output/'training'
        training_status=json.loads((train/'status.json').read_text()) if (train/'status.json').exists() else {}
        if training_status.get('state')!='COMPLETE':
            command=[sys.executable,'-m','training.run_weapon_resolution','--data',str(data),
                     '--weights',str(baseline),'--output',str(train),'--profile','scale-mix']
            if args.resume and training_status:
                command.append('--resume')
            status['state']='TRAINING'
            save()
            subprocess.run(command,check=True)
        status['state']='COMPARING_VALIDATION'
        save()
        from ultralytics import YOLO
        from training.metric_reporting import per_class_metrics
        results={}
        for name,weights in [('baseline',baseline),('candidate',train/'candidate/weights/best.pt')]:
            results[name]={}
            for domain,yaml in [('existing','training/datasets/weapon-specialist-20261009/data.yaml'),
                                ('kit','training/datasets/kit-weapons-20261020/data.yaml')]:
                cached=output/f'{name}-{domain}.json'
                if cached.exists():
                    results[name][domain]=json.loads(cached.read_text())
                    continue
                model=YOLO(str(weights))
                m=model.val(data=str(Path(yaml).resolve()),split='val',imgsz=960,batch=2,
                    workers=0,device=0,plots=False,project=str(output),name=f'{name}-{domain}-validation')
                result={'weights_sha256':digest(weights),'split':'val',
                        'mAP50':float(m.box.map50),'mAP50_95':float(m.box.map),
                        'precision':float(m.box.mp),'recall':float(m.box.mr),
                        'per_class':{class_name:{'ap50_95':values['ap50_95'],
                            'validation_instances':values['test_instances']}
                            for class_name,values in per_class_metrics(m).items()}}
                write_status(cached,result)
                results[name][domain]=result
        improved=all(results['candidate'][domain][metric]>=results['baseline'][domain][metric]
                     for domain in ('existing','kit') for metric in ('mAP50','mAP50_95'))
        if digest(production)!=status['production_sha256']:
            raise ValueError('Production checkpoint changed externally')
        lines=['# Scale-mix validation comparison','',
            '| Domain | Model | mAP50 | mAP50-95 | Precision | Recall |',
            '| --- | --- | ---: | ---: | ---: | ---: |']
        for domain in ('existing','kit'):
            for name in ('baseline','candidate'):
                r=results[name][domain]
                values=' | '.join(f'{r[k]*100:.2f}%' for k in ('mAP50','mAP50_95','precision','recall'))
                lines.append(f'| {domain} | {name} | {values} |')
        decision='Passes the no-regression validation gate; independent test review required before deployment.' if improved else 'Does not pass the no-regression validation gate; do not deploy.'
        lines+=['',decision,'','Validation data was used for selection. These are not independent test accuracy estimates. KIT has no handgun labels. Per-class support is in JSON reports. Production checkpoint unchanged.']
        (output/'COMPARISON.md').write_text('\n'.join(lines)+'\n')
        status.update(state='COMPLETE',results=results,validation_gate_passed=improved,decision=decision)
        save()
    except BaseException as error:
        status.update(state='FAILED',error=f'{type(error).__name__}: {error}')
        save()
        raise


if __name__=='__main__':
    main()
