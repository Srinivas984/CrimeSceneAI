"""Create a separate recovery-preview case from evaluated model predictions."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import shutil
import sqlite3
from uuid import uuid4

from sqlmodel import Session
from backend.config.settings import RAW_DIRECTORY, DATABASE_DIRECTORY, is_low_confidence_detection
from backend.database.engine import engine
from backend.evidence.class_registry import map_evidence_label
from backend.evidence.graph.service import EvidenceGraphService
from backend.models.case import Case
from backend.models.image import Image
from backend.models.detection import Detection
from backend.models.reconstruction import Reconstruction
from backend.repositories.case_repository import CaseRepository


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-case', required=True)
    parser.add_argument('--report', required=True)
    parser.add_argument('--labels', default='demo/validation/showcase-labels-20260930-verified/labels.json')
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    output = Path(args.output)
    if output.exists():
        raise ValueError('Use a new receipt directory')
    report_path, label_path = Path(args.report), Path(args.labels)
    report, labels = [json.loads(p.read_text()) for p in (report_path, label_path)]
    if report.get('status') != 'COMPLETE' or report['labels_sha256'] != hashlib.sha256(label_path.read_bytes()).hexdigest():
        raise ValueError('Expected complete, provenance-matched evaluation')
    expected = {item['name']: item['sha256'] for item in labels['images']}
    predictions = {item['name']: item['predictions'] for item in report['images']}
    if set(expected) != set(predictions):
        raise ValueError('Prediction/source sets differ')
    with Session(engine) as session:
        source_case = CaseRepository.get_case_by_id(session, args.source_case)
        images = CaseRepository.get_images(session, args.source_case)
        reconstruction = CaseRepository.get_reconstruction(session, args.source_case)
        if not source_case or not reconstruction or {i.file_name for i in images} != set(expected):
            raise ValueError('Source case is missing expected images/reconstruction')
        for image in images:
            if hashlib.sha256(Path(image.file_path).read_bytes()).hexdigest() != expected[image.file_name]:
                raise ValueError(f'Case source hash mismatch: {image.file_name}')
        output.mkdir(parents=True)
        with sqlite3.connect(str(DATABASE_DIRECTORY/'forensic.db')) as source_db:
            with sqlite3.connect(str(output/'database-before.db')) as backup:
                source_db.backup(backup)
        case_id = str(uuid4())
        target = RAW_DIRECTORY/case_id
        target.mkdir(parents=True, exist_ok=False)
        notice = ('DETECTION RECOVERY PREVIEW. Synthetic source photographs. Grounding DINO tiny '
                  'with separate/joint prompt agreement; development evaluation on this scene. '
                  'Scores are uncalibrated. Gun/knife/hammer proposals only; stain detection remains unresolved. '
                  'Existing photographic reconstruction copied for comparison; geometry quality has not improved. '
                  f'Original case: {source_case.id}. Prediction report SHA256: {hashlib.sha256(report_path.read_bytes()).hexdigest()}')
        case = Case(id=case_id, title='Crime scene 1 - detection recovery preview', description=notice,
                    status='COMPLETED_WITH_WARNINGS', image_count=len(images))
        session.add(case)
        session.flush()
        counts = Counter()
        for original in images:
            destination = target/original.file_name
            shutil.copy2(original.file_path, destination)
            if hashlib.sha256(destination.read_bytes()).hexdigest() != expected[original.file_name]:
                raise ValueError('Copied image integrity failure')
            image = Image(case_id=case_id, file_name=original.file_name, file_path=str(destination),
                          file_type=original.file_type, file_size=original.file_size)
            session.add(image)
            session.flush()
            for item in predictions[original.file_name]:
                if item['class'] not in {'Handgun', 'Knife', 'Hammer'}:
                    continue
                confidence = float(item['confidence'])
                low = is_low_confidence_detection(confidence)
                session.add(Detection(case_id=case_id, image_id=image.id,
                    object_name=map_evidence_label(item['class']), source_class=item['class'],
                    confidence=confidence, low_confidence=low, bbox=json.dumps(item['bbox'])))
                counts['audit_only' if low else item['class']] += 1
        sparse = target/'sparse/0'
        shutil.copytree(Path(reconstruction.sparse_path), sparse)
        dense = target/'dense'
        dense.mkdir()
        hashes = {}
        for name in ('fused.ply', 'scene-mesh.ply', 'scene-mesh.json'):
            source = Path(reconstruction.dense_path)/name
            if source.exists():
                shutil.copy2(source, dense/name)
                digest = hashlib.sha256(source.read_bytes()).hexdigest()
                if hashlib.sha256((dense/name).read_bytes()).hexdigest() != digest:
                    raise ValueError('Copied reconstruction integrity failure')
                hashes[name] = digest
        session.add(Reconstruction(case_id=case_id, status='COMPLETED', sparse_path=str(sparse),
            dense_path=str(dense), model_path=str(dense), mesh_path=str(dense/'scene-mesh.ply'),
            point_cloud_path=f'/api/assets/point-clouds/{case_id}/fused.ply'))
        session.commit()
        receipt = {'case_id': case_id, 'source_case_id': source_case.id, 'notice': notice,
                   'detection_counts': dict(counts), 'geometry_sha256': hashes,
                   'report': str(report_path.resolve()), 'model_sha256': report['weights_sha256'],
                   'status': 'IMPORTED_GRAPH_PENDING'}
        (output/'case-receipt.json').write_text(json.dumps(receipt, indent=2))
        graph = EvidenceGraphService.rebuild(session, case_id)
        receipt.update(status='COMPLETE', graph_id=graph.id, graph_statistics=json.loads(graph.statistics))
        (output/'case-receipt.json').write_text(json.dumps(receipt, indent=2))
        print(json.dumps({k: v for k, v in receipt.items() if k != 'graph_statistics'}, indent=2))


if __name__ == '__main__':
    main()
