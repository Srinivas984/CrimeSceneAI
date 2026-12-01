"""Write a matched comparison after the active specialist run completes."""
import json
from pathlib import Path
import time


def main():
    root=Path('training/experiments/weapon-specialist-20261009')
    monitor=root/'comparison-status.json'
    monitor.write_text(json.dumps({'state':'WAITING_FOR_TRAINING'}))
    deadline=time.monotonic()+24*3600
    while time.monotonic()<deadline:
        try:
            status=json.loads((root/'status.json').read_text())
        except (FileNotFoundError,json.JSONDecodeError):
            time.sleep(15)
            continue
        if status['state']=='FAILED':
            monitor.write_text(json.dumps({'state':'TRAINING_FAILED','error':status.get('error')}))
            return
        if status['state']=='COMPLETE':
            break
        time.sleep(15)
    else:
        monitor.write_text(json.dumps({'state':'WAIT_TIMEOUT','notice':'Check training process before resuming.'}))
        return
    baseline=json.loads((root/'baseline-weapons/metrics.json').read_text())
    candidate=json.loads((root/'candidate-test/accuracy.json').read_text())
    delta=candidate['metrics']['mAP50']-baseline['mAP50']
    report={'state':'COMPLETE','baseline_mAP50':baseline['mAP50'],
            'candidate_mAP50':candidate['metrics']['mAP50'],'change_percentage_points':delta*100,
            'production_replaced':False,
            'notice':'Development benchmark only: 233 images, 2 handgun, 10 knife and 20 hammer instances. '
                      'Candidate visual regression and source-overlap review remain necessary before deployment.'}
    monitor.write_text(json.dumps(report,indent=2))
    lines=['# Weapon specialist comparison','',
           '| Metric | Installed model | Candidate |','| --- | ---: | ---: |']
    for key in ('mAP50','mAP50_95'):
        lines.append(f"| {key} | {baseline[key]*100:.2f}% | {candidate['metrics'][key]*100:.2f}% |")
    lines += ['',f'mAP50 change: {delta*100:+.2f} percentage points.', '',report['notice'],'',
              'These are three-class detection metrics, not classification accuracy or 13-class overall mAP.',
              'Production weights have not been replaced.']
    (root/'comparison.md').write_text('\n'.join(lines)+'\n')
    print(json.dumps(report,indent=2))


if __name__=='__main__':
    main()
