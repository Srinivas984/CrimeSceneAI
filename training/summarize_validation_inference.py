"""Summarize saved validation predictions, including a full+tile merge ablation."""
from collections import Counter
import json
from pathlib import Path
from training.evaluate_showcase import score_image
from training.tiled_inference import merge


def main():
    root=Path('training/results/validation-inference-20261025')
    rows=[]
    for dataset in ('existing','kit'):
        path=root/f'{dataset}-predictions.json'
        if not path.exists():
            continue
        records=json.loads(path.read_text())
        for mode in ('full','tiled','full_plus_tiled'):
            for threshold in (.25,.55):
                counts=Counter(tp=0,fp=0,fn=0)
                per_class={name:Counter(tp=0,fp=0,fn=0) for name in ('Handgun','Knife','Hammer')}
                for r in records:
                    predictions=merge(r['full']+r['tiled']) if mode=='full_plus_tiled' else r[mode]
                    for name,c in score_image(r['truth'],predictions,threshold).items():
                        counts.update(c)
                        per_class[name].update(c)
                tp,fp,fn=counts['tp'],counts['fp'],counts['fn']
                seconds=sum(sum(r['seconds'].values()) if mode=='full_plus_tiled' else r['seconds'][mode] for r in records)
                rows.append(dict(dataset=dataset,mode=mode,confidence=threshold,images=len(records),**counts,
                    precision=tp/(tp+fp) if tp+fp else None,recall=tp/(tp+fn) if tp+fn else None,
                    f1=2*tp/(2*tp+fp+fn) if 2*tp+fp+fn else None,
                    seconds_per_image=seconds/len(records),per_class={k:dict(v) for k,v in per_class.items()}))
    (root/'summary.json').write_text(json.dumps(rows,indent=2))
    lines=['# Validation inference comparison','',
        'IoU >=0.50, exact-class one-to-one matching. Validation only; these are fixed-threshold precision/recall, not mAP or test accuracy. Timing includes warmup and is approximate. Full+tile timing sums the two saved inference timings and excludes merge overhead.','',
        '| Dataset | Mode | Confidence | TP | FP | FN | Precision | Recall | F1 | sec/image |',
        '| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |']
    for r in rows:
        percent=lambda v: 'N/A' if v is None else f'{v*100:.2f}%'
        lines.append(f"| {r['dataset']} | {r['mode']} | {r['confidence']} | {r['tp']} | {r['fp']} | {r['fn']} | {percent(r['precision'])} | {percent(r['recall'])} | {percent(r['f1'])} | {r['seconds_per_image']:.3f} |")
    lines+=['','Class-specific counts are in summary.json. KIT contains no labelled handguns. Missing labels may make valid predictions count as false positives. Dataset review is separate from metric calculation.']
    (root/'SUMMARY.md').write_text('\n'.join(lines)+'\n')
    print('\n'.join(lines))


if __name__=='__main__':
    main()
