"""Measure camera alignment against synthetic truth without rewriting artifacts.

Alignment uses alternating registered camera centres; remaining cameras are held out.
This is a synthetic benchmark, not validation of physical forensic accuracy.
"""
import argparse
import json
from pathlib import Path

import numpy as np
from sqlmodel import Session

from backend.database.engine import engine
from backend.reconstruction.scene import build_scene, read_scene_cameras


def fit_similarity(source, target):
    source, target = np.asarray(source, dtype=float), np.asarray(target, dtype=float)
    if source.shape != target.shape or source.ndim != 2 or source.shape[1] != 3 or len(source) < 3:
        raise ValueError("At least three matching 3D camera centres are required")
    a, b = source-source.mean(axis=0), target-target.mean(axis=0)
    if np.linalg.matrix_rank(a) < 2:
        raise ValueError("Collinear reference cameras cannot determine the alignment")
    u, singular, vt = np.linalg.svd(b.T @ a / len(source))
    correction=np.eye(3);correction[2,2]=np.linalg.det(u@vt)
    rotation=u@correction@vt
    scale=np.trace(np.diag(singular)@correction)/(a*a).sum()*len(source)
    translation=target.mean(axis=0)-scale*rotation@source.mean(axis=0)
    return scale,rotation,translation


def benchmark(case_id, truth_path, sparse_directory=None):
    truth=json.loads(Path(truth_path).read_text(encoding='utf-8'))
    if sparse_directory:
        cameras, warnings = read_scene_cameras(Path(sparse_directory), [])
        scene = {'cameras': cameras, 'evidence': [], 'quality': {'warnings': warnings}}
    else:
        with Session(engine) as session:
            scene=build_scene(session,case_id,include_low_confidence=True)
    if scene is None: raise ValueError('Case not found')
    cameras={c['name']:c for c in truth['cameras']}
    # Match fit/held-out splits across experiments even when COLMAP assigns different IDs.
    pairs=sorted(((c,cameras[c['name']]) for c in scene['cameras'] if c['name'] in cameras), key=lambda pair: pair[0]['name'])
    report={'case_id':case_id,'source_truth':str(Path(truth_path).resolve()),'quality':scene['quality'],
            'camera_pairs':len(pairs),'camera_alignment':None,'object_position_error':None,
            'raw_detections':[{'class':e['class'],'confidence':e['confidence'],'coordinate_source':e['coordinate_source']} for e in scene['evidence']],
            'limitations':['Synthetic camera positions are a reference, not production metric calibration.',
                           'Camera residuals do not establish evidence-object accuracy or complete room coverage.',
                           'Ground truth was never inserted into detections, graph nodes, or reconstructed geometry.',
                           'Object position error is unavailable without reliably matched, registered object observations.']}
    if len(pairs)>=6:
        source=np.array([p[0]['position'] for p in pairs]);target=np.array([p[1]['position'] for p in pairs])
        train=np.arange(0,len(pairs),2);test=np.arange(1,len(pairs),2)
        scale,rotation,translation=fit_similarity(source[train],target[train])
        transformed=scale*(source@rotation.T)+translation
        errors=np.linalg.norm(transformed-target,axis=1)
        report['camera_alignment']={'fit_camera_count':len(train),'held_out_camera_count':len(test),
                                    'held_out_rmse_metres':float(np.sqrt(np.mean(errors[test]**2))),
                                    'held_out_mean_error_metres':float(errors[test].mean()),
                                    'scale_for_evaluation_only':float(scale),
                                    'rotation_for_evaluation_only':rotation.tolist(),
                                    'translation_for_evaluation_only':translation.tolist(),
                                    'per_camera_error_metres':{p[0]['name']:float(e) for p,e in zip(pairs,errors)}}
    return report


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    source=parser.add_mutually_exclusive_group(required=True)
    source.add_argument('--case')
    source.add_argument('--sparse',help='Isolated recovered model; no application database access')
    parser.add_argument('--truth',required=True)
    parser.add_argument('--output',required=True)
    args=parser.parse_args()
    report=benchmark(args.case,args.truth,args.sparse)
    output=Path(args.output);output.parent.mkdir(parents=True,exist_ok=True)
    output.write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps(report,indent=2))
