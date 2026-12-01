"""Train with KIT additions, then evaluate frozen checkpoints on held-out splits."""
import json
import argparse
from pathlib import Path
import subprocess
import sys
import time


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',default='training/experiments/weapon-kit-20261020')
    args=parser.parse_args()
    output=Path(args.output)
    output.mkdir(parents=True,exist_ok=False)
    status={'state':'TRAINING','production_replaced':False,'started_unix':time.time(),
            'notice':'Research experiment with KIT images for scientific use. No automated deployment.'}
    def save():
        (output/'pipeline-status.json').write_text(json.dumps(status,indent=2))
    save()
    baseline='training/experiments/weapon-balanced-20261010-v2/candidate/weights/best.pt'
    try:
        train=output/'training'
        subprocess.run([sys.executable,'-m','training.run_weapon_resolution','--data',
            'training/datasets/weapon-kit-combined-20261020/data.yaml','--weights',baseline,
            '--output',str(train)],check=True)
        status['state']='EVALUATING'
        save()
        candidate=str(train/'candidate/weights/best.pt')
        results={}
        for name,weights in [('baseline',baseline),('candidate',candidate)]:
            results[name]={}
            for dataset,data in [('existing','training/datasets/weapon-specialist-20261009/data.yaml'),
                                 ('kit','training/datasets/kit-weapons-20261020/data.yaml')]:
                destination=output/f'{name}-{dataset}-test'
                subprocess.run([sys.executable,'-m','training.report_model_accuracy','--weights',weights,
                    '--data',data,'--output',str(destination),'--device','0','--imgsz','960'],check=True)
                report=json.loads((destination/'accuracy.json').read_text())
                results[name][dataset]={'metrics':report['metrics'],'per_class':report['per_class']}
        status.update(state='COMPLETE',results=results,
            notice='Existing test: limited weapon support. KIT test: capture date isolated, tools/room may recur. Neither establishes independent crime-scene performance. Production not replaced.')
        save()
    except BaseException as error:
        status.update(state='FAILED',error=f'{type(error).__name__}: {error}')
        save()
        raise


if __name__ == '__main__':
    main()
