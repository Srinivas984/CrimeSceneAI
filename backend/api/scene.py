"""Authenticated read-only scene manifest and retrieval assistant."""
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from sqlmodel import Session

from backend.api.assets import _safe_file
from backend.api.dependencies import require_roles
from backend.config.settings import RAW_DIRECTORY
from backend.database.engine import engine
from backend.reconstruction.scene import build_scene, answer_scene_question

router = APIRouter(prefix="/api/cases", tags=["Interactive scene"],
                   dependencies=[Depends(require_roles("ADMIN", "INVESTIGATOR", "VIEWER"))])


@router.get("/{case_id}/scene")
def get_scene(case_id: str, include_low_confidence: bool = False):
    with Session(engine) as session:
        scene = build_scene(session, case_id, include_low_confidence)
        if scene is None:
            raise HTTPException(404, "Case not found")
        # Link the separately preserved experiment only to its actual source case.
        # Lazy import avoids the demo router's SceneQuestion import cycle.
        import json
        from backend.api.demo_scene import DEMO_DIRECTORY, _analysis_sources_match, _surface_available
        receipt = DEMO_DIRECTORY / 'import-receipt.json'
        analysis_path = DEMO_DIRECTORY / 'analysis-a/analysis.json'
        scene['available_views'] = []
        from backend.api.demo_scene import SHOWCASE_DIRECTORY
        try:
            showcase_receipt = json.loads((SHOWCASE_DIRECTORY / 'case-receipt.json').read_text())
            reference_cases = {showcase_receipt.get('case_id')}
            recovery_receipt = SHOWCASE_DIRECTORY.parent / 'detection-recovery-20261006/case-receipt.json'
            if recovery_receipt.is_file():
                recovery = json.loads(recovery_receipt.read_text())
                if recovery.get('source_case_id') == showcase_receipt.get('case_id') and recovery.get('status') == 'COMPLETE':
                    reference_cases.add(recovery.get('case_id'))
            if case_id in reference_cases and (SHOWCASE_DIRECTORY / 'authored-reference.glb').is_file():
                from backend.api.coverage_scene import MESH
                if MESH.is_file():
                    scene['available_views'].append({'path': '/cases/showcase-coverage/scene',
                        'label': 'Wider-camera photo-textured reconstruction',
                        'description': 'Recovered furniture and wall fragments from 120 camera views. Estimated surfaces; room coverage remains incomplete.'})
                scene['available_views'].append({'path': '/cases/showcase-reference/scene',
                    'label': 'Complete Blender reference walkthrough — synthetic',
                    'description': 'Authored source design with reference objects, not detected evidence or photo-recovered geometry. The original reconstruction remains below.'})
        except (OSError, ValueError, TypeError):
            pass
        try:
            if receipt.is_file() and json.loads(receipt.read_text())['case_id'] == case_id:
                if analysis_path.is_file() and _analysis_sources_match(json.loads(analysis_path.read_text()), DEMO_DIRECTORY):
                    if _surface_available():
                        scene['available_views'].append({'path':'/cases/synthetic-surface/scene',
                            'label':'Explore coloured room surface',
                            'description':'Walk through the surface derived from the recovered dense points. ESTIMATED interpolation with missing regions; not complete room recovery.'})
                    scene['available_views'].append({'path':'/cases/synthetic-calibrated/scene',
                        'label':'Explore detailed reconstructed room',
                        'description':'Separate COLMAP result from these same synthetic photographs, using known camera intrinsics. Positions are estimates; original case artifacts are retained.'})
                if (DEMO_DIRECTORY / 'ground-truth.glb').is_file():
                    scene['available_views'].append({'path':'/cases/synthetic-lab/scene',
                        'label':'Explore Blender reference room',
                        'description':'Complete authored synthetic room and labelled reference objects. This view shows the source design, not YOLO detections or recovered geometry.'})
        except (OSError, ValueError, KeyError, TypeError):
            pass
        return scene


@router.get("/{case_id}/scene/mesh")
def get_scene_mesh(case_id: str):
    return FileResponse(_safe_file(RAW_DIRECTORY, f"{case_id}/dense/scene-mesh.ply"), media_type="application/octet-stream")


class SceneQuestion(BaseModel):
    question: str = Field(min_length=1, max_length=500)


@router.post("/{case_id}/scene/query")
def query_scene(case_id: str, request: SceneQuestion):
    # Low-confidence observations are auditable but explicitly labelled in the answer.
    return answer_scene_question(get_scene(case_id, include_low_confidence=True), request.question)
