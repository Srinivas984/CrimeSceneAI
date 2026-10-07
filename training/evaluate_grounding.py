"""Evaluate a local Grounding DINO snapshot on the frozen showcase images."""
import argparse
from collections import Counter
import hashlib
import inspect
import json
import os
from pathlib import Path
import sys
import time

from training.evaluate_showcase import score_image
from training.tiled_inference import merge


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--model', required=True)
    parser.add_argument('--labels', default='demo/validation/showcase-labels-20260930-verified/labels.json')
    parser.add_argument('--output', required=True)
    parser.add_argument('--device', default='cuda')
    parser.add_argument('--limit', type=int)
    parser.add_argument('--joint', action='store_true', help='Joint evidence and furniture vocabulary')
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    sys.path.insert(0, str(root/'.runtime/grounding-deps'))
    os.environ['HF_HUB_OFFLINE'] = '1'
    os.environ['HF_HUB_DISABLE_IMPLICIT_TOKEN'] = '1'
    import torch
    import transformers
    from transformers import AutoProcessor, AutoModelForZeroShotObjectDetection
    from PIL import Image
    torch.set_num_threads(4)
    labels = json.loads(Path(args.labels).read_text())
    if labels.get('split') != 'evaluation_only_do_not_train' or labels.get('status') != 'COMPLETE':
        raise ValueError('Expected complete frozen evaluation labels')
    if len(labels['images']) != labels['expected_images']:
        raise ValueError('Incomplete evaluation images')
    output = Path(args.output)
    output.mkdir(parents=True, exist_ok=False)
    model_path = Path(args.model).resolve()
    if not (model_path/'model.safetensors').is_file():
        raise ValueError('Expected a local safetensors snapshot')
    processor = AutoProcessor.from_pretrained(model_path, local_files_only=True)
    model = AutoModelForZeroShotObjectDetection.from_pretrained(model_path, local_files_only=True).to(args.device).eval()
    prompts = {'Handgun': 'a handgun.', 'Knife': 'a knife.', 'Hammer': 'a hammer.', 'Blood': 'a blood stain.'}
    joint_prompt = 'a handgun. a knife. a hammer. a blood stain. a table. a sofa. a cabinet. a rug. a floor. a chair.'
    report = {'status': 'RUNNING', 'model': str(model_path), 'transformers': transformers.__version__,
              'weights_sha256': hashlib.sha256((model_path/'model.safetensors').read_bytes()).hexdigest(),
              'labels_sha256': hashlib.sha256(Path(args.labels).read_bytes()).hexdigest(),
              'prompts': joint_prompt if args.joint else prompts, 'joint': args.joint, 'device': args.device, 'images': [],
              'notice': 'Model scores are not calibrated probabilities. Single synthetic scene, not independent real-world validation.',
              'expected_images': len(labels['images']), 'iou': .5}
    parameters = inspect.signature(processor.post_process_grounded_object_detection).parameters
    threshold_keyword = 'threshold' if 'threshold' in parameters else 'box_threshold'
    totals = {str(t): {} for t in (.25, .4, .55)}
    started = time.perf_counter()
    for item in labels['images'][:args.limit]:
        path = Path(item['source_image'])
        if hashlib.sha256(path.read_bytes()).hexdigest() != item['sha256']:
            raise ValueError('Source image changed')
        predictions = []
        with Image.open(path) as source:
            image = source.convert('RGB')
        if image.size != (item['width'], item['height']):
            raise ValueError('Image/label dimensions differ')
        for name, prompt in ([('joint', joint_prompt)] if args.joint else prompts.items()):
            inputs = processor(images=image, text=prompt, return_tensors='pt').to(args.device)
            with torch.inference_mode():
                outputs = model(**inputs)
            result = processor.post_process_grounded_object_detection(outputs, inputs.input_ids,
                **{threshold_keyword: .25}, text_threshold=.25, target_sizes=[image.size[::-1]])[0]
            text_labels = result.get('text_labels', result.get('labels', []))
            for index, (box, confidence) in enumerate(zip(result['boxes'], result['scores'])):
                class_name = name
                if args.joint:
                    label = str(text_labels[index]).strip().lower()
                    matched = [key for key, value in prompts.items() if label in {value.rstrip('.'), value[2:].rstrip('.')}]
                    if len(matched) != 1:
                        continue
                    class_name = matched[0]
                predictions.append({'class': class_name, 'confidence': float(confidence), 'bbox': box.tolist()})
        predictions = merge(predictions)
        report['images'].append({'name': item['name'], 'truth': item['boxes'], 'predictions': predictions})
        for threshold in totals:
            for name, counts in score_image(item['boxes'], predictions, float(threshold)).items():
                totals[threshold].setdefault(name, Counter()).update(counts)
        report['scores'] = totals
        report['elapsed_seconds'] = time.perf_counter()-started
        (output/'report.json').write_text(json.dumps(report, indent=2))
        print(f"{len(report['images'])}/{len(labels['images'])}: {item['name']} ({len(predictions)} predictions)", flush=True)
    report['status'] = 'COMPLETE' if len(report['images']) == len(labels['images']) else 'PARTIAL'
    (output/'report.json').write_text(json.dumps(report, indent=2))
    print(json.dumps(report['scores'], indent=2))


if __name__ == '__main__':
    main()
