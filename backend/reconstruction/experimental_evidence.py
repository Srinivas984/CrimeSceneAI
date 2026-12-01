"""Read-only experimental registration of existing byte-matched observations."""
import hashlib
import json
import math
from pathlib import Path

from backend.evidence.graph.registration import associate_detections_in_sparse_model, _parse_box
from backend.reconstruction.scene import evidence_category
from backend.repositories.case_repository import CaseRepository


def digest(path):
    value = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            value.update(block)
    return value.digest()


def experimental_observations(session, demo_directory, sparse_directory, include_low_confidence=False, source_case_id=None):
    """No graph nodes/coordinates are copied or updated in the source case."""
    receipt = Path(demo_directory)/'import-receipt.json'
    if source_case_id is None and not receipt.is_file():
        return [], ['No imported source case is linked to this experiment.']
    case_id = source_case_id or json.loads(receipt.read_text(encoding='utf-8'))['case_id']
    images = CaseRepository.get_images(session, case_id)
    by_id = {image.id: image for image in images}
    accepted, verified, warnings = [], {}, []
    detections = (CaseRepository.get_detections(session, case_id, include_low_confidence=True)
                  if include_low_confidence else CaseRepository.get_detections(session, case_id))
    for detection in sorted(detections, key=lambda item: item.id):
        image = by_id.get(detection.image_id)
        if image is None:
            continue
        if image.id not in verified:
            source = Path(demo_directory)/'photos'/image.file_name
            try:
                verified[image.id] = (Path(image.file_name).name == image.file_name and
                                      digest(source) == digest(image.file_path))
            except OSError:
                verified[image.id] = False
        if not verified[image.id]:
            warnings.append(f'Observation {detection.id} omitted: original image identity could not be verified.')
            continue
        accepted.append(detection)
    coordinates = associate_detections_in_sparse_model(accepted, images, sparse_directory)
    observations = []
    for index, detection in enumerate(accepted, 1):
        coordinate = coordinates[detection.id]
        xyz = [coordinate.x, coordinate.y, coordinate.z]
        registered = coordinate.source == 'reconstructed_3d' and all(v is not None and math.isfinite(v) for v in xyz)
        image = by_id[detection.image_id]
        box = _parse_box(detection.bbox)
        observations.append({'id':detection.id, 'label':f'E{index:03}', 'class':detection.object_name,
            'category':evidence_category(detection.object_name), 'source_class':detection.source_class,
            'confidence':detection.confidence, 'low_confidence':bool(getattr(detection, 'low_confidence', False)),
            'source_case_id':case_id, 'source_image_id':image.id, 'image_id':image.file_name,
            'bbox':list(box) if box else None,
            'entity_id':detection.entity_id, 'node_id':None, 'position':xyz if registered else None,
            'coordinate_source':'reconstructed_3d' if registered else 'image_plane_fallback',
            'coordinate_confidence':coordinate.confidence if registered else 0,
            'coordinate_frame':'calibrated_colmap_experiment', 'status':'ESTIMATED' if registered else 'UNKNOWN',
            'registration_support':coordinate.observation_count, 'dimensions':None, 'segmentation':None})
    return observations, warnings
