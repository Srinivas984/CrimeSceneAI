"""Read existing COLMAP/truth only; write a NEW derived analysis directory."""
import argparse
import hashlib
import json
from pathlib import Path
import numpy as np
from sqlmodel import Session
from backend.database.engine import engine
from backend.reconstruction.scene import read_scene_cameras
from backend.reconstruction.experimental_evidence import experimental_observations
from backend.reconstruction.spatial_analysis import similarity, transform_points, transform_camera, ray_cloud_estimate, propose_entities, read_cloud


def prepare(root, output):
    if output.exists(): raise ValueError('Use a new analysis output directory; existing artifacts are never overwritten')
    directory = root/'diagnostics/calibrated'
    models = sorted((directory/'sparse').glob('*/images.bin'))
    sparse, cameras = max(((p.parent, read_scene_cameras(p.parent, [])[0]) for p in models), key=lambda pair:len(pair[1]))
    truth = json.loads((root/'truth.json').read_text())
    reference = {c['name']: c for c in truth['cameras']}
    pairs = sorted([c for c in cameras if c['name'] in reference], key=lambda c:c['name'])
    if len(pairs) < 6: raise ValueError('Six cameras required for separate fit and held-out evaluation')
    source = np.array([c['position'] for c in pairs]); target = np.array([reference[c['name']]['position'] for c in pairs])
    transform = similarity(source[::2], target[::2])
    errors = np.linalg.norm(transform_points(source, transform)-target, axis=1)
    rmse = float(np.sqrt(np.mean(errors[1::2]**2)))
    transform.update(confidence=float(1/(1+rmse/.05)), held_out_rmse_metres=rmse,
                     fit_camera_count=len(source[::2]), held_out_camera_count=len(source[1::2]),
                     notice='Synthetic camera-centre calibration; known intrinsics supplied; no object truth used for placement')
    cloud_path = directory/'dense/fused.ply'
    cloud = read_cloud(cloud_path)
    with Session(engine) as session:
        observations, warnings = experimental_observations(session, root, sparse, include_low_confidence=True)
    by_name = {c['name']:c for c in cameras}
    for observation in observations:
        if observation['position'] is None and observation['image_id'] in by_name:
            observation.update(ray_cloud_estimate(cloud, by_name[observation['image_id']], observation['bbox'], transform['scale'], rmse))
        elif observation['position'] is not None:
            observation['uncertainty_metres'] = rmse
            observation['uncertainty_note'] = 'Alignment residual only; feature/background association uncertainty is uncalibrated'
        if observation['position'] is not None:
            observation['position'] = transform_points([observation['position']], transform)[0].tolist()
        observation['coordinate_frame'] = 'synthetic_aligned_metres'
        observation['status_confidence'] = observation['coordinate_confidence']
        observation['label'] = observation['label'].replace('E', 'E-', 1)
    groups = propose_entities(observations)
    for group in groups:
        for item in observations:
            if item['id'] in group['observation_ids']:
                item['proposed_entity_id'] = group['id'] if len(group['observation_ids'])>1 else None
    # Evaluate only a uniquely class-matched truth object; never use truth to place/merge observations.
    table = []
    for item in observations:
        candidates = [o for o in truth['objects'] if o['class'].casefold()==item['class'].casefold()]
        ground = candidates[0]['position'] if len(candidates)==1 else None
        error = float(np.linalg.norm(np.array(item['position'])-ground)*100) if ground is not None and item['position'] is not None else None
        table.append({'object':item['class'], 'observation_id':item['id'], 'image':item['image_id'], 'ground_truth':ground,
                      'reconstructed':item['position'], 'error_cm':error, 'status':item['status'],
                      'matching':'Unique class match for evaluation only; detector identity is not independently verified' if ground else 'Ambiguous or absent truth class'})
    report = {'transform':transform, 'evidence':observations, 'proposed_entities':groups, 'object_errors':table,
              'cameras':[transform_camera(c, transform) for c in cameras], 'warnings':warnings,
              'source_cloud_sha256':hashlib.sha256(cloud_path.read_bytes()).hexdigest(),
              'sources':{str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest() for p in [root/'truth.json', sparse/'images.bin', sparse/'cameras.bin', sparse/'points3D.bin', cloud_path]},
              'counts':{'detections':len(observations), 'placed':sum(o['position'] is not None for o in observations),
                        'unknown':sum(o['position'] is None for o in observations), 'proposed_groups':sum(len(g['observation_ids'])>1 for g in groups)},
              'limitations':['Ray estimates may land on background within the detection box.', 'Support scores and uncertainty radii are heuristic, not calibrated probabilities or confidence intervals.', 'No new CONFIRMED evidence; two-feature minimum unchanged.', 'Original case database and artifacts untouched.']}
    output.mkdir(parents=True)
    (output/'analysis.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    lines = ['# A: evidence in the aligned experimental scene', '', json.dumps(report['counts']), '',
             f'Held-out camera RMSE: {rmse*100:.4f} cm. Known renderer intrinsics were used.', '',
             '| Object / image | Ground truth (m) | Reconstructed (m) | Error (cm) | Status |', '|---|---|---|---|---|']
    lines += [f"| {r['object']} / {r['image']} | {r['ground_truth']} | {r['reconstructed']} | {r['error_cm']} | {r['status']} |" for r in table]
    lines += ['', *report['limitations'], '', 'Surface precision/completeness are measured separately against the authored mesh.']
    (output/'report.md').write_text('\n'.join(lines), encoding='utf-8')
    print(json.dumps({'counts':report['counts'],'camera_rmse_cm':rmse*100,'object_errors':table},indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True); parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args(); prepare(args.root, args.output)
