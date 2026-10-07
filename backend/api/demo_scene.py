"""Synthetic reference assets; never substituted for recovered case geometry."""
import json
import hashlib
import threading
import os
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlmodel import Session

from backend.api.assets import _safe_file
from backend.api.dependencies import require_roles
from backend.config.settings import BASE_DIRECTORY, MAX_REQUEST_BYTES
from backend.database.engine import engine
from backend.jobs.manager import job_manager
from backend.jobs.service import create_job
from backend.services.upload_service import ValidatedUpload, store_upload_intake
from backend.api.scene import SceneQuestion
from backend.reconstruction.scene import answer_scene_question, read_scene_cameras
from backend.reconstruction.intelligence import _read_ply_vertex_count
from backend.reconstruction.experimental_evidence import experimental_observations
from backend.reconstruction.scene_structure import add_scene_structure

router = APIRouter(prefix="/api/demo", tags=["Synthetic laboratory reference"])
read = Depends(require_roles("ADMIN", "INVESTIGATOR", "VIEWER"))
write = Depends(require_roles("ADMIN", "INVESTIGATOR"))
DEMO_DIRECTORY = Path(os.getenv("FORENSIC_DEMO_DIRECTORY", BASE_DIRECTORY / "demo" / "generated"))
_import_lock = threading.Lock()
SHOWCASE_DIRECTORY = BASE_DIRECTORY / 'demo' / 'showcase-room-20260927-v4'


@router.get('/showcase/scene')
def showcase_scene(_user=read):
    """Authored reference only; never substitute this mesh for case recovery."""
    path = SHOWCASE_DIRECTORY / 'truth.json'
    if not path.is_file() or not (SHOWCASE_DIRECTORY / 'authored-reference.glb').is_file():
        raise HTTPException(404, 'Showcase reference is unavailable')
    truth = json.loads(path.read_text())
    evidence = [{**o, 'label': f'T{i:03}', 'source_class': None, 'confidence': None,
                 'entity_id': o['id'], 'node_id': None, 'image_id': None, 'bbox': None,
                 'coordinate_source': 'synthetic_ground_truth', 'coordinate_confidence': 1,
                 'status': 'CONFIRMED', 'status_confidence': 1, 'observations': [],
                 'low_confidence': False} for i, o in enumerate(truth['objects'], 1)]
    receipt = SHOWCASE_DIRECTORY / 'case-receipt.json'
    return add_scene_structure({'version': 1, 'case_id': 'showcase-reference',
        'title': 'Crime scene 1 · Blender reference walkthrough',
        'status': 'SYNTHETIC_REFERENCE', 'provenance': 'synthetic_ground_truth',
        'units': 'metres (authored)', 'metric_scale': 1, 'up_axis': 'Y',
        'warnings': [truth['notice'], 'REFERENCE ONLY: complete authored Blender geometry, not a successful photo reconstruction.',
                     'T-labels and CONFIRMED status describe authored objects only, not detector findings or real evidence.',
                     'Known renderer intrinsics were used for the separate reconstruction experiment.'],
        'geometry': {'glb_url': '/api/demo/showcase/reference.glb', 'preview': []},
        'evidence': evidence, 'cameras': [{**c, 'image_id': c['name'], 'status': 'CONFIRMED',
            'confidence': 1} for c in truth['cameras']],
        'images': [{'id': c['name'], 'file_name': c['name'],
            'url': f'/api/demo/showcase/photos/{c["name"]}'} for c in truth['cameras']],
        'relationships': [], 'trajectories': [], 'annotations': [],
        'imported_case': json.loads(receipt.read_text()) if receipt.exists() else None,
        'quality': {'images_processed': len(truth['cameras']), 'observations': len(evidence),
                    'registered_evidence': None, 'registered_images': None,
                    'positional_error': None, 'scene_coverage': None}})


@router.get('/showcase/reference.glb')
def showcase_mesh(_user=read):
    return FileResponse(_safe_file(SHOWCASE_DIRECTORY, 'authored-reference.glb'), media_type='model/gltf-binary')


@router.get('/showcase/photos/{name}')
def showcase_photo(name: str, _user=read):
    return FileResponse(_safe_file(SHOWCASE_DIRECTORY / 'photos', name), media_type='image/png')


@router.post('/showcase/scene/query')
def query_showcase(request: SceneQuestion, _user=read):
    return answer_scene_question(showcase_scene(_user), request.question)


def _analysis_sources_match(analysis, root):
    """Fail closed on stale derived transforms; never apply them to other geometry."""
    sources = analysis.get('sources')
    if not isinstance(sources, dict) or not sources:
        return False
    root = root.resolve()
    try:
        for name, digest in sources.items():
            path = (root / name).resolve()
            if not path.is_relative_to(root) or not path.is_file():
                return False
            if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
                return False
    except (OSError, ValueError, TypeError):
        return False
    return True


@router.get("/scene")
def synthetic_scene(_user=read):
    path = DEMO_DIRECTORY / "truth.json"
    if not path.is_file():
        raise HTTPException(404, "Generate demo/build_synthetic_scene.py with Blender first")
    truth = json.loads(path.read_text(encoding="utf-8"))
    evidence = [{"id":o["id"], "label":f"T{i:03}", "class":o["class"], "category":o["category"],
                 "source_class":None, "confidence":None, "entity_id":o["id"], "node_id":None,
                 "image_id":o["observations"][0]["image"] if o["observations"] else None,
                 "bbox":o["observations"][0]["bbox"] if o["observations"] else None,
                 "position":o["position"], "coordinate_source":"synthetic_ground_truth", "coordinate_confidence":1,
                 "status":"CONFIRMED", "observations":o["observations"], "low_confidence":False}
                for i,o in enumerate(truth["objects"],1)]
    receipt = DEMO_DIRECTORY / "import-receipt.json"
    return add_scene_structure({"version":1, "case_id":"synthetic-lab", "title":"Apartment Laboratory · Synthetic Reference",
            "status":"SYNTHETIC_REFERENCE", "provenance":"synthetic_ground_truth", "units":truth["units"],
            "metric_scale":1, "up_axis":"Y", "warnings":[truth["notice"],
                "T-labels are authored ground-truth objects, not YOLO detections. Projected boxes do not certify visibility.",
                "Compare with the separately processed case to assess recovered geometry and detections."],
            "geometry":{"glb_url":"/api/demo/assets/ground-truth.glb", "preview":[]},
            "evidence":evidence, "cameras":[{**c,"image_id":c["name"],"status":"CONFIRMED"} for c in truth["cameras"]],
            "images":[{"id":c["name"],"file_name":c["name"],"url":f'/api/demo/photos/{c["name"]}'} for c in truth["cameras"]],
            "relationships":[], "trajectories":[], "annotations":[],
            "imported_case":json.loads(receipt.read_text()) if receipt.exists() else None,
            "calibrated_scene_available":(DEMO_DIRECTORY/'diagnostics/calibrated/dense/fused.ply').is_file(),
            "quality":{"images_processed":len(truth["cameras"]), "observations":len(evidence),
                       "registered_evidence":None, "registered_images":None, "positional_error":None,"scene_coverage":None}})


@router.get("/assets/ground-truth.glb")
def synthetic_mesh(_user=read):
    return FileResponse(_safe_file(DEMO_DIRECTORY,"ground-truth.glb"),media_type="model/gltf-binary")


@router.post("/scene/query")
def query_reference(request: SceneQuestion, _user=read):
    return answer_scene_question(synthetic_scene(_user), request.question)


@router.get('/calibrated/scene')
def calibrated_scene(_user=read, include_low_confidence: bool = False):
    directory = DEMO_DIRECTORY/'diagnostics/calibrated'
    cloud = directory/'dense/fused.ply'
    if not cloud.is_file():
        raise HTTPException(404, 'Calibrated experiment has not completed')
    # Raw geometry uses recovered artifacts only; optional analysis explicitly
    # aligns camera centres to the synthetic reference without substituting its mesh.
    models = sorted((directory/'sparse').glob('*/images.bin'))
    candidates = [(model.parent, read_scene_cameras(model.parent, [])) for model in models]
    sparse_directory, (cameras, warnings) = max(candidates, key=lambda result: len(result[1][0]), default=(None, ([], [])))
    with Session(engine) as session:
        evidence, evidence_warnings = experimental_observations(session, DEMO_DIRECTORY, sparse_directory, include_low_confidence=include_low_confidence)
    for camera in cameras:
        camera['image_id'] = camera['name']
    result = {'version':1, 'case_id':'synthetic-calibrated',
            'title':'Apartment Laboratory · Calibrated Photographic Reconstruction',
            'status':'EXPERIMENT_COMPLETED', 'provenance':'photographic_reconstruction',
            'experimental':True, 'metric_scale':None, 'up_axis':None, 'units':'reconstruction units',
            'surface_scene_available':_surface_available(),
            'warnings':warnings+evidence_warnings+[
                'Experimental reconstruction from rendered photographs using independently known camera intrinsics.',
                'Camera poses and geometry were estimated by COLMAP, not copied from the authored room.',
                'Original case artifacts are unchanged. This is not a promoted production reconstruction.',
                'Existing detections are included only for byte-identical source images. Coordinates are independently associated in this experimental frame; the source graph is unchanged.',
                'Scale and gravity are uncalibrated in this viewer. Surface completeness is not measured.'],
            'geometry':{'point_cloud_url':'/api/demo/calibrated/point-cloud',
                        'mesh_url':'/api/demo/calibrated/mesh' if (directory/'dense/scene-mesh.ply').is_file() else None,
                        'preview':[]},
            'evidence':evidence, 'relationships':[], 'trajectories':[], 'annotations':[], 'cameras':cameras,
            'images':[{'id':c['name'], 'file_name':c['name'], 'url':f'/api/demo/photos/{c["name"]}'} for c in cameras],
            'quality':{'images_processed':len(list((DEMO_DIRECTORY/'photos').glob('photo-*.png'))),
                       'registered_images':len(cameras), 'dense_points':_read_ply_vertex_count(cloud),
                       'registered_evidence':sum(e['position'] is not None for e in evidence), 'observations':len(evidence), 'scene_coverage':None, 'positional_error':None}}
    analysis_path = DEMO_DIRECTORY/'analysis-a/analysis.json'
    if analysis_path.is_file():
        # Derived frame metadata is explicit; original clouds and graph are untouched.
        analysis = json.loads(analysis_path.read_text(encoding='utf-8'))
        if not _analysis_sources_match(analysis, DEMO_DIRECTORY):
            result['warnings'].append('Derived alignment is stale or unverifiable; displaying the original uncalibrated reconstruction instead.')
            return add_scene_structure(result)
        result['alignment'] = analysis['transform']
        result['geometry']['transform'] = analysis['transform']
        result['evidence'] = _filter_analysis_observations(analysis['evidence'], include_low_confidence)
        result['entities'] = analysis['proposed_entities']
        result['cameras'] = [{**c, 'image_id':c['name']} for c in analysis['cameras']]
        result.update(metric_scale=1, up_axis='Y', units='metres (synthetic camera-aligned estimate)')
        errors = [r['error_cm'] for r in analysis['object_errors'] if r['error_cm'] is not None]
        result['quality'].update(observations=len(result['evidence']), registered_evidence=sum(e.get('position') is not None for e in result['evidence']),
                                 positional_error=sum(errors)/len(errors) if errors else None,
                                 positional_error_unit='cm; class-matched diagnostic, includes possible false positives',
                                 object_errors=analysis['object_errors'], alignment=analysis['transform'])
        result['warnings'] = warnings + analysis['limitations'] + [analysis['transform']['notice']]
        surface_path = DEMO_DIRECTORY/'analysis-a/surface-metrics.json'
        if surface_path.is_file():
            result['quality']['surface_metrics'] = json.loads(surface_path.read_text())['clouds'][0]
    return add_scene_structure(result)


def _filter_analysis_observations(observations, include_low_confidence=False):
    """Derived audit reports must obey the same default triage as case queries."""
    from backend.config.settings import is_low_confidence_detection
    return [item for item in observations if include_low_confidence or not (
        item.get('low_confidence', False) or is_low_confidence_detection(item['confidence']))]


@router.get('/calibrated/point-cloud')
def calibrated_cloud(_user=read):
    return FileResponse(_safe_file(DEMO_DIRECTORY/'diagnostics/calibrated/dense', 'fused.ply'), media_type='application/octet-stream')


@router.get('/calibrated/surface-scene')
def surface_scene(_user=read, include_low_confidence: bool = False):
    scene = calibrated_scene(_user, include_low_confidence=include_low_confidence)
    if not _surface_available():
        raise HTTPException(404, 'Expanded recovered surface is unavailable')
    scene.update(case_id='synthetic-surface', title='Recovered room surface · estimated interpolation', preferred_geometry='surface')
    scene['geometry']['mesh_url']='/api/demo/calibrated/surface-preview'
    scene['warnings'].append('Expanded Poisson surface interpolates between recovered points. It may bridge unobserved gaps and does not prove complete room or object recovery.')
    return scene


def _surface_available():
    try:
        report = json.loads((DEMO_DIRECTORY/'diagnostics/surface-20260926/provenance.json').read_text())
        required = {'diagnostics/calibrated/dense/fused.ply', 'diagnostics/surface-20260926/room-display.ply'}
        return required.issubset(report.get('sources', {})) and _analysis_sources_match(report, DEMO_DIRECTORY)
    except (OSError, ValueError, TypeError):
        return False


@router.get('/calibrated/surface-preview')
def surface_preview(_user=read):
    if not _surface_available():
        raise HTTPException(404, 'Expanded recovered surface is unavailable or stale')
    return FileResponse(_safe_file(DEMO_DIRECTORY/'diagnostics/surface-20260926', 'room-display.ply'), media_type='application/octet-stream')


@router.post('/calibrated/surface-scene/query')
def query_surface(request: SceneQuestion, _user=read):
    return answer_scene_question(surface_scene(_user), request.question)


@router.get('/calibrated/mesh')
def calibrated_mesh(_user=read):
    return FileResponse(_safe_file(DEMO_DIRECTORY/'diagnostics/calibrated/dense', 'scene-mesh.ply'), media_type='application/octet-stream')


@router.post('/calibrated/scene/query')
def query_calibrated(request: SceneQuestion, _user=read):
    return answer_scene_question(calibrated_scene(_user), request.question)


@router.get("/photos/{filename}")
def synthetic_photo(filename: str, _user=read):
    return FileResponse(_safe_file(DEMO_DIRECTORY / "photos",filename),media_type="image/png")


@router.post("/import",status_code=201)
def import_demo(_user=write):
    """Explicit import via existing intake and worker, with an idempotency receipt."""
    with _import_lock:
        receipt = DEMO_DIRECTORY / "import-receipt.json"
        if receipt.exists():
            return json.loads(receipt.read_text())
        photos = sorted((DEMO_DIRECTORY/"photos").glob("photo-*.png"))
        if not photos or not (DEMO_DIRECTORY/"truth.json").is_file():
            raise HTTPException(409,"Synthetic source render is incomplete")
        if sum(p.stat().st_size for p in photos) > MAX_REQUEST_BYTES:
            raise HTTPException(413,"Synthetic source photographs exceed the upload limit")
        uploads = [ValidatedUpload(p.name,"image/png",p.read_bytes()) for p in photos]
        with Session(engine) as session:
            case = store_upload_intake(session,uploads)
            case.title = f"Synthetic Apartment · Recovered from {len(photos)} Rendered Photos"
            case.description = "Synthetic benchmark. Predictions and recovered geometry are separate from authored ground truth."
            session.add(case); session.commit()
            job = create_job(session,case.id)
            result = {"case_id":case.id,"job_id":job.id}
            receipt.write_text(json.dumps(result,indent=2),encoding="utf-8")
        job_manager.enqueue(result["job_id"])
        return result
