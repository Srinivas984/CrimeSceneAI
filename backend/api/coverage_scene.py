"""Protected wider-camera reconstruction preview, in its recovered coordinate frame."""
import json
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlmodel import Session
from backend.api.assets import _safe_file
from backend.api.dependencies import require_roles
from backend.api.scene import SceneQuestion
from backend.config.settings import BASE_DIRECTORY
from backend.database.engine import engine
from backend.reconstruction.scene import read_scene_cameras, answer_scene_question
from backend.reconstruction.scene_structure import add_scene_structure
from backend.reconstruction.experimental_evidence import experimental_observations
from backend.reconstruction.intelligence import _read_ply_vertex_count

router = APIRouter(prefix='/api/demo/coverage', tags=['Room coverage preview'],
    dependencies=[Depends(require_roles('ADMIN', 'INVESTIGATOR', 'VIEWER'))])
ROOT = BASE_DIRECTORY / 'demo'
DENSE = ROOT / 'coverage-dense-20261005'
INPUT = ROOT / 'coverage-reconstruction-20261005'
SPARSE = ROOT / 'coverage-filtered-20261005/sparse'
SURFACE = ROOT / 'coverage-surface-20261007'
MESH = SURFACE / 'inspection/textured-packed.glb'
CLOUD = SURFACE / 'geometric-2.ply'


@router.get('/scene')
def coverage_scene(include_low_confidence: bool = False):
    if not MESH.is_file():
        raise HTTPException(404, 'Wider-camera surface preview is unavailable')
    cameras, warnings = read_scene_cameras(SPARSE, [])
    # Start on a furnished-room view; wall-facing cameras remain available.
    cameras.sort(key=lambda camera: (not camera['name'].startswith('photo-'), camera['name']))
    for camera in cameras:
        camera['image_id'] = camera['name']
    receipt = ROOT / 'detection-recovery-20261006/case-receipt.json'
    source_id = json.loads(receipt.read_text())['case_id'] if receipt.is_file() else None
    with Session(engine) as session:
        evidence, notices = experimental_observations(session, INPUT, SPARSE,
            include_low_confidence, source_case_id=source_id)
    metrics_path = SURFACE / 'geometric-quality.json'
    metrics = json.loads(metrics_path.read_text())['clouds'][0] if metrics_path.is_file() else None
    return add_scene_structure({'version': 1, 'case_id': 'showcase-coverage',
        'title': 'Crime scene 1 · Wider-camera reconstruction', 'status': 'EXPERIMENT_COMPLETED',
        'provenance': 'photographic_reconstruction', 'experimental': True,
        'preferred_geometry': 'surface', 'units': 'reconstruction units', 'metric_scale': None, 'up_axis': None,
        'warnings': warnings + notices + [
            'ESTIMATED surfaces from 120 recovered cameras. Synthetic photographs with known camera intrinsics.',
            'Photo-textured furniture and wall fragments are visible; plain walls, ceiling and occluded regions remain incomplete.',
            'Untextured faces appear orange. Surface interpolation and box-supported evidence positions require review.',
            'Scale and gravity are uncalibrated. Confidence probabilities for the surface are unavailable.'],
        'geometry': {'glb_url': '/api/demo/coverage/mesh', 'point_cloud_url': '/api/demo/coverage/cloud', 'preview': []},
        'cameras': cameras, 'evidence': evidence, 'relationships': [], 'annotations': [], 'trajectories': [],
        'images': [{'id': c['name'], 'file_name': c['name'], 'url': f'/api/demo/coverage/photos/{c["name"]}'} for c in cameras],
        'quality': {'images_processed': 152, 'registered_images': len(cameras),
            'dense_points': _read_ply_vertex_count(CLOUD), 'surface_metrics': metrics,
            'observations': len(evidence), 'registered_evidence': sum(e['position'] is not None for e in evidence),
            'scene_coverage': None, 'positional_error': None},
        'available_views': [{'path': '/cases/showcase-reference/scene', 'label': 'Complete Blender reference walkthrough — synthetic',
            'description': 'Authored reference scene for comparison.'}]})


@router.get('/mesh')
def coverage_mesh():
    return FileResponse(_safe_file(SURFACE, 'inspection/textured-packed.glb'), media_type='model/gltf-binary')


@router.get('/cloud')
def coverage_cloud():
    return FileResponse(_safe_file(SURFACE, 'geometric-2.ply'), media_type='application/octet-stream')


@router.get('/photos/{name}')
def coverage_photo(name: str):
    return FileResponse(_safe_file(INPUT / 'photos', name), media_type='image/png')


@router.post('/scene/query')
def coverage_query(request: SceneQuestion):
    return answer_scene_question(coverage_scene(True), request.question)
