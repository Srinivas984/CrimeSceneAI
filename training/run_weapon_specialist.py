"""Train and evaluate isolated weapon specialist; never deploy automatically."""
import json
import argparse
from pathlib import Path
import subprocess
import sys
import time


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--resume',action='store_true')
    args=parser.parse_args()
    dataset=Path('training/datasets/weapon-specialist-20261009')
    output=Path('training/experiments/weapon-specialist-20261009')
    if args.resume:
        status=json.loads((output/'status.json').read_text())
        checkpoint=output/'candidate/weights/last.pt'
        if status['state'] not in ('PAUSED','FAILED') or not checkpoint.is_file():
            raise ValueError('Resume requires a paused/failed run and saved checkpoint')
        status.pop('pause_reason',None)
        status.pop('error',None)
        status['state']='RESUMING'
    else:
        output.mkdir(parents=True,exist_ok=False)
        status={'state':'WAITING_FOR_DATASET','production_replaced':False}
    def save():
        (output/'status.json').write_text(json.dumps(status,indent=2))
    save()
    try:
        deadline=time.monotonic()+1800
        while not (dataset/'manifest.json').exists():
            if time.monotonic()>deadline:
                raise RuntimeError('Dataset preparation timeout')
            time.sleep(5)
        manifest=json.loads((dataset/'manifest.json').read_text())
        from ultralytics import YOLO
        status.update(state='TRAINING',dataset_counts=manifest['counts'],epochs_requested=60)
        save()
        model=YOLO(str(checkpoint) if args.resume else '.runtime/models/yolov8s.pt')
        def progress(trainer):
            status.update(epoch_completed=min(trainer.epoch+1,trainer.epochs),
                          validation_metrics={k:float(v) for k,v in trainer.metrics.items()})
            save()
        model.add_callback('on_fit_epoch_end',progress)
        if args.resume:
            model.train(resume=True)
        else:
            model.train(data=str((dataset/'data.yaml').resolve()),epochs=60,patience=15,imgsz=640,batch=8,
                    device=0,workers=0,cache=False,amp=False,optimizer='AdamW',lr0=.001,
                    cos_lr=True,seed=42,mosaic=.5,mixup=0,degrees=5,scale=.4,close_mosaic=10,
                    project=str(output.resolve()),name='candidate',exist_ok=False)
        status['state']='EVALUATING'
        save()
        subprocess.run([sys.executable,'-m','training.report_model_accuracy','--weights',
                        str(output/'candidate/weights/best.pt'),'--data',str(dataset/'data.yaml'),
                        '--output',str(output/'candidate-test'),'--device','0'],check=True)
        scores=json.loads((output/'candidate-test/accuracy.json').read_text())['metrics']
        status.update(state='COMPLETE',candidate_test=scores,
                      notice='Three-class development result. Matched baseline and visual regression review required before promotion.')
        save()
    except BaseException as error:
        status.update(state='FAILED',error=f'{type(error).__name__}: {error}')
        save()
        raise


if __name__ == '__main__':
    main()
