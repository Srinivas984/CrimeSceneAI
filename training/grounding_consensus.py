"""Offline agreement filter between separate and joint Grounding DINO prompts."""
import argparse
from collections import Counter
import json
from pathlib import Path
from training.evaluate_showcase import iou, score_image


def agreed_predictions(separate, joint, overlap=.5):
    output = []
    for candidate in separate:
        matches = [p for p in joint if p['class'] == candidate['class'] and iou(p['bbox'], candidate['bbox']) >= overlap]
        if matches:
            support = max(matches, key=lambda p: p['confidence'])
            output.append({**candidate, 'joint_prompt_score': support['confidence'],
                           'agreement_iou': iou(candidate['bbox'], support['bbox'])})
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--separate', required=True)
    parser.add_argument('--joint', required=True)
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    separate, joint = [json.loads(Path(p).read_text()) for p in (args.separate, args.joint)]
    if any(r.get('status') != 'COMPLETE' for r in (separate, joint)):
        raise ValueError('Both evaluations must be complete')
    if separate['labels_sha256'] != joint['labels_sha256'] or separate['weights_sha256'] != joint['weights_sha256']:
        raise ValueError('Model or label provenance mismatch')
    joint_images = {i['name']: i for i in joint['images']}
    if set(joint_images) != {i['name'] for i in separate['images']}:
        raise ValueError('Image sets differ')
    report = {k: v for k, v in separate.items() if k not in {'images', 'scores'}}
    report.update(images=[], scores={}, method='same-model separate/joint prompt agreement; correlated predictions, not independent verification',
                  development_notice='Filter designed after inspecting this showcase; no blind generalization claim.')
    totals = {str(t): {} for t in (.25, .4, .55)}
    for item in separate['images']:
        predictions = agreed_predictions(item['predictions'], joint_images[item['name']]['predictions'])
        report['images'].append({**item, 'predictions': predictions})
        for threshold in totals:
            for name, counts in score_image(item['truth'], predictions, float(threshold)).items():
                totals[threshold].setdefault(name, Counter()).update(counts)
    report['scores'] = totals
    output = Path(args.output)
    output.mkdir(parents=True, exist_ok=False)
    (output/'report.json').write_text(json.dumps(report, indent=2))
    print(json.dumps(totals, indent=2))


if __name__ == '__main__':
    main()
