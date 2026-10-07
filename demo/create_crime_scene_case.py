"""Explicit local import of the approved 56-photo synthetic demo and dense resume.

Preserves the source experiment, backs up SQLite, validates uploads in normal
size-limited batches, and writes only a NEW case. No authored geometry or labels
are substituted for reconstruction or detections.
"""
import hashlib
import json
import shutil
import sqlite3
import struct
import subprocess
from datetime import datetime, timezone
from pathlib import Path
import sys
from sqlmodel import Session
from backend.config.settings import RAW_DIRECTORY, POINT_CLOUD_DIRECTORY, DATABASE_DIRECTORY, MAX_UPLOAD_FILES, get_colmap_executable, is_low_confidence_detection
from backend.database.engine import engine
from backend.models.case import Case
from backend.models.image import Image
from backend.models.detection import Detection
from backend.models.reconstruction import Reconstruction
from backend.models.job import ProcessingJob
from backend.services.upload_service import validate_uploads, ValidatedUpload


def finalize_case(case_id, job_id):
    """Finalize persisted processing only; never re-run or duplicate predictions."""
    from backend.repositories.case_repository import CaseRepository
    from backend.evidence.graph.service import EvidenceGraphService
    with Session(engine) as session:
        reconstruction=CaseRepository.get_reconstruction(session,case_id)
        if reconstruction is None or reconstruction.status!='COMPLETED' or not Path(reconstruction.dense_path,'fused.ply').is_file():
            raise RuntimeError('Cannot finalize without completed recovered geometry')
        current=session.get(Case,case_id)
        current.status='COMPLETED';session.add(current);session.commit()
        EvidenceGraphService.get_or_build(session,case_id)
        if CaseRepository.get_detections(session,case_id):
            from backend.ai.reasoning.service import InvestigationService
            InvestigationService.investigate(session,case_id)
        job=session.get(ProcessingJob,job_id)
        job.status='COMPLETED';job.error=None;job.progress=100;job.current_stage='REPORT_PREPARATION';job.completed_at=datetime.now(timezone.utc)
        session.add(job);session.commit()


def main():
    root=Path('demo/showcase-room-20260927-v4').resolve()
    receipt=root/'case-receipt.json'
    if '--finalize-existing' in sys.argv:
        state=json.loads(receipt.read_text())
        finalize_case(state['case_id'],state['job_id'])
        state.update(status='COMPLETED',stage='ready_for_browser_validation');state.pop('error',None)
        receipt.write_text(json.dumps(state,indent=2))
        print('Finalized',state['case_id'])
        return
    if receipt.exists(): raise RuntimeError('A case was already created; inspect its receipt before retrying')
    report=json.loads((root/'pipeline.json').read_text())
    photos=sorted((root/'photos').glob('*.png'))
    assert {p.name for p in photos}=={f'photo-{i:03}.png' for i in range(1,57)}
    for offset in range(0,len(photos),MAX_UPLOAD_FILES):
        batch=photos[offset:offset+MAX_UPLOAD_FILES]
        validate_uploads([ValidatedUpload(p.name,'image/png',p.read_bytes()) for p in batch])
    for p in photos:
        assert hashlib.sha256(p.read_bytes()).hexdigest()==report['source_sha256'][p.name]
    backup=Path('.demo-checkpoints')/('crime-scene-1-'+datetime.now().strftime('%Y%m%d-%H%M%S'))
    backup.mkdir(parents=True,exist_ok=False)
    with sqlite3.connect(str(DATABASE_DIRECTORY/'forensic.db')) as original, sqlite3.connect(str(backup/'forensic.db')) as target:
        original.backup(target)
    now=datetime.now(timezone.utc)
    case=Case(title='crime scene 1',description='Synthetic Blender room: 56 rendered views, handgun, knife, hammer and simulated stain. Known synthetic intrinsics used; poses and geometry recovered by COLMAP. Actual detector outputs only. No claim of a real crime scene.',status='RECONSTRUCTING',image_count=56)
    case_dir=RAW_DIRECTORY/case.id
    case_dir.mkdir(parents=True,exist_ok=False)
    images=[]
    for photo in photos:
        dest=case_dir/photo.name;shutil.copy2(photo,dest)
        images.append(Image(case_id=case.id,file_name=photo.name,file_path=str(dest),file_type='image/png',file_size=dest.stat().st_size))
    job=ProcessingJob(case_id=case.id,status='RUNNING',progress=40,current_stage='RECONSTRUCTION',started_at=now)
    record=Reconstruction(case_id=case.id,status='RUNNING')
    with Session(engine) as session:
        session.add(case);session.flush();session.add_all(images+[job,record]);session.commit()
        for item in [case,job,record,*images]: session.refresh(item)
    state={'case_id':case.id,'title':'crime scene 1','job_id':job.id,'backup':str(backup.resolve()),'status':'RUNNING','stage':'copy_valid_reconstruction','commands':[]}
    def save(): receipt.write_text(json.dumps(state,indent=2))
    def progress(stage,percent):
        state['stage']=stage;save()
        with Session(engine) as session:
            current=session.get(ProcessingJob,job.id);current.current_stage=stage;current.progress=percent;session.add(current);session.commit()
    def run(stage,command,timeout=14400):
        state['stage']=stage;state['commands'].append(command);save()
        with (root/f'case-{stage}.log').open('w',encoding='utf-8') as log:
            subprocess.run(command,stdout=log,stderr=subprocess.STDOUT,check=True,timeout=timeout)
    save()
    try:
        source=root/'reconstruction'
        shutil.copytree(source/'sparse',case_dir/'sparse')
        shutil.copytree(source/'dense',case_dir/'dense')
        shutil.copy2(source/'database.db',case_dir/'database.db')
        dense=case_dir/'dense'
        colmap=get_colmap_executable()
        progress('RECONSTRUCTION',45)
        run('stereo',[colmap,'patch_match_stereo','--workspace_path',str(dense),'--PatchMatchStereo.geom_consistency','1','--PatchMatchStereo.filter','1'])
        run('fusion',[colmap,'stereo_fusion','--workspace_path',str(dense),'--input_type','geometric','--StereoFusion.num_threads','4','--output_path',str(dense/'fused.ply')])
        run('surface',[colmap,'poisson_mesher','--input_path',str(dense/'fused.ply'),'--output_path',str(dense/'surface-full.ply'),'--PoissonMeshing.depth','10','--PoissonMeshing.trim','5','--PoissonMeshing.num_threads','4'])
        run('surface_display',['C:/Program Files/Blender Foundation/Blender 5.1/blender.exe','--background','--python-exit-code','1','--python','demo/simplify_recovered_surface.py','--','--input',str(dense/'surface-full.ply'),'--output',str(dense/'scene-mesh.ply')])
        published=POINT_CLOUD_DIRECTORY/case.id;published.mkdir(parents=True,exist_ok=False)
        shutil.copy2(dense/'fused.ply',published/'fused.ply')
        def camera_count(path):
            with path.open('rb') as stream: return struct.unpack('<Q',stream.read(8))[0]
        sparse=max((case_dir/'sparse').glob('*/images.bin'),key=camera_count).parent
        with Session(engine) as session:
            r=session.get(Reconstruction,record.id)
            r.status='COMPLETED';r.sparse_path=str(sparse);r.dense_path=str(dense);r.model_path=str(dense);r.mesh_path=str(dense/'scene-mesh.ply');r.point_cloud_path=f'/api/assets/point-clouds/{case.id}/fused.ply'
            session.add(r);session.commit()
        progress('YOLO_DETECTION',75)
        from backend.detection.detector import detect_objects
        from backend.evidence.class_registry import map_evidence_label
        with Session(engine) as session:
            for image in images:
                result=detect_objects(image.file_path,image.id)
                for item in result['detections']:
                    session.add(Detection(case_id=case.id,image_id=image.id,object_name=map_evidence_label(item['class']),source_class=item['class'],confidence=item['confidence'],low_confidence=item.get('low_confidence',is_low_confidence_detection(item['confidence'])),bbox=item['bbox'],processed_image=result['processed_image']))
            session.commit()
        finalize_case(case.id,job.id)
        state.update(status='COMPLETED',stage='ready_for_browser_validation');save()
    except Exception as error:
        state.update(status='FAILED',error=str(error));save()
        with Session(engine) as session:
            current=session.get(Case,case.id);current.status='PROCESSING_FAILED';session.add(current)
            current_job=session.get(ProcessingJob,job.id);current_job.status='FAILED';current_job.error=str(error);session.add(current_job)
            r=session.get(Reconstruction,record.id)
            if r.status!='COMPLETED': r.status='FAILED';r.error=str(error);session.add(r)
            session.commit()
        raise


if __name__=='__main__': main()
