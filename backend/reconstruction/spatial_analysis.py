"""Pure geometry for the synthetic alignment experiment; never writes case data.

Confidence values are support scores, not calibrated probabilities of identity.
Truth is used for frame calibration/evaluation only, never for ray placement.
"""
import hashlib
import numpy as np


def similarity(source, target):
    source, target = np.asarray(source, float), np.asarray(target, float)
    if source.shape != target.shape or source.ndim != 2 or source.shape[1] != 3 or len(source) < 3:
        raise ValueError('At least three corresponding camera centres required')
    if not np.isfinite(source).all() or not np.isfinite(target).all():
        raise ValueError('Nonfinite camera centres')
    a, b = source-source.mean(0), target-target.mean(0)
    if min(np.linalg.matrix_rank(a), np.linalg.matrix_rank(b)) < 2:
        raise ValueError('Degenerate camera alignment')
    u, singular, vt = np.linalg.svd(b.T @ a / len(a))
    correction = np.eye(3); correction[2, 2] = np.linalg.det(u @ vt)
    rotation = u @ correction @ vt
    scale = float(np.sum(singular * np.diag(correction)) / np.mean(np.sum(a*a, axis=1)))
    return {'scale': scale, 'rotation': rotation.tolist(),
            'translation': (target.mean(0)-scale*rotation @ source.mean(0)).tolist(),
            'status': 'ESTIMATED', 'confidence': 0.0}


def transform_points(points, transform):
    return transform['scale'] * (np.asarray(points, float) @ np.asarray(transform['rotation']).T) + transform['translation']


def transform_camera(camera, transform):
    rotation = np.asarray(transform['rotation'])
    return {**camera, 'position': transform_points([camera['position']], transform)[0].tolist(),
            'forward': (rotation @ camera['forward']).tolist(), 'up': (rotation @ camera['up']).tolist(),
            'status': 'ESTIMATED', 'confidence': transform['confidence']}


def ray_cloud_estimate(points, camera, bbox, scale=1.0, alignment_error=0.0):
    """Cast the box centre's pixel cone; select the nearest supported depth layer.

Only PINHOLE/SIMPLE_PINHOLE cameras are accepted (no guessed distortion).
Uncertainty is a conservative support radius plus alignment residual, not a CI.
"""
    unknown = {'position': None, 'status': 'UNKNOWN', 'coordinate_confidence': 0.0,
               'uncertainty_metres': None, 'dense_support': 0, 'reason': 'No supported ray/cloud intersection'}
    intrinsic = camera.get('intrinsics') or {}
    if intrinsic.get('model_id') not in (0, 1) or bbox is None:
        return {**unknown, 'reason': 'Missing box or unsupported camera distortion model'}
    box = np.asarray(bbox, float)
    if box.shape != (4,) or not np.isfinite(box).all() or box[2] <= box[0] or box[3] <= box[1]:
        return {**unknown, 'reason': 'Invalid bounding box'}
    p = intrinsic['parameters']
    fx, fy, cx, cy = p if intrinsic['model_id'] == 1 else (p[0], p[0], p[1], p[2])
    forward, up = np.asarray(camera['forward']), np.asarray(camera['up'])
    right = np.cross(forward, up)
    relative = np.asarray(points) - camera['position']
    z = relative @ forward
    safe_z = np.where(z > 1e-8, z, 1)
    pixels = np.column_stack([fx*(relative @ right)/safe_z+cx, -fy*(relative @ up)/safe_z+cy])
    centre = (box[:2]+box[2:])/2
    # Restrict to central quarter-width cone to reduce background contamination.
    half = np.maximum((box[2:]-box[:2])*.125, 2.0)
    inside = (z > 1e-8) & np.all(np.abs(pixels-centre) <= half, axis=1)
    candidates = np.flatnonzero(inside)
    if len(candidates) < 3:
        return unknown
    depths = z[candidates]
    nearest = float(np.quantile(depths, .10))
    depth_band = max(.03/scale, nearest*.015)
    indices = candidates[depths <= nearest+depth_band]
    if len(indices) < 3:
        return unknown
    support = np.asarray(points)[indices]
    position = np.median(support, axis=0)
    spread = float(np.percentile(np.linalg.norm(support-position, axis=1), 90))*scale
    footprint = nearest * max(half[0]/fx, half[1]/fy) * scale
    uncertainty = max(spread, footprint, .01) + alignment_error
    confidence = float(min(.65, .65*min(len(indices)/20, 1)/(1+uncertainty/.1)))
    return {'position': position.tolist(), 'status': 'ESTIMATED', 'coordinate_source': 'dense_ray_estimate',
            'coordinate_confidence': confidence, 'uncertainty_metres': uncertainty,
            'dense_support': len(indices), 'reason': 'Box-centre cone intersects nearest supported dense layer; background may be included'}


def propose_entities(observations, distance=.15):
    """Conservative complete-link groups; different same-image boxes never merge.

15 cm is smaller than typical separated hand-held props. All pair distances must
pass, avoiding transitive chains. Links remain ESTIMATED; originals are unchanged.
"""
    groups = []
    def eligible(item):
        position = item.get('position')
        confidence = item.get('coordinate_confidence')
        uncertainty = item.get('uncertainty_metres')
        return (item.get('coordinate_source') in ('reconstructed_3d', 'dense_ray_estimate')
                and position is not None and np.asarray(position).shape == (3,) and np.isfinite(position).all()
                and isinstance(confidence, (int, float)) and .25 <= confidence <= 1
                and isinstance(uncertainty, (int, float)) and 0 <= uncertainty <= distance)
    for item in sorted(observations, key=lambda e: e['id']):
        matching = []
        if eligible(item):
            for group in groups:
                if all(eligible(other)
                       and other['class'].casefold() == item['class'].casefold()
                       and other['image_id'] != item['image_id']
                       and np.linalg.norm(np.asarray(other['position'])-item['position']) <= distance for other in group):
                    matching.append(group)
        # Ambiguous proximity to two groups must not arbitrarily establish identity.
        if len(matching) == 1: matching[0].append(item)
        else: groups.append([item])
    return [{'id': 'proposed-'+hashlib.sha256('|'.join(o['id'] for o in group).encode()).hexdigest()[:16],
             'observation_ids': [o['id'] for o in group], 'status': 'ESTIMATED' if len(group)>1 else 'UNKNOWN',
             'confidence': min(o.get('coordinate_confidence', 0) for o in group) if len(group)>1 else 0,
             'class': group[0]['class'], 'position': np.median([o['position'] for o in group], axis=0).tolist() if all(o.get('position') is not None for o in group) else None}
            for group in groups]


def surface_metrics(points, surface_samples, thresholds=(.02, .05, .10)):
    """Two-way sample distances; completeness is over the supplied surface domain."""
    points, surface_samples = np.asarray(points, float), np.asarray(surface_samples, float)
    if not len(points) or not len(surface_samples): raise ValueError('Nonempty geometry required')
    def nearest(a, b):
        # Bounded chunks for small test/evaluation fixtures; production Blender uses KDTree.
        result = np.full(len(a), np.inf)
        for i in range(0, len(a), 256):
            for j in range(0, len(b), 2048):
                distances = np.linalg.norm(a[i:i+256,None]-b[None,j:j+2048], axis=2)
                result[i:i+256] = np.minimum(result[i:i+256], distances.min(axis=1))
        return result
    precision_dist = nearest(points, surface_samples)
    complete_dist = nearest(surface_samples, points)
    return {str(t): {'precision': float(np.mean(precision_dist <= t)),
                     'completeness': float(np.mean(complete_dist <= t))} for t in thresholds}


def read_cloud(path):
    types = {'float':'<f4', 'double':'<f8', 'uchar':'u1', 'float32':'<f4', 'uint8':'u1'}
    with open(path, 'rb') as stream:
        if stream.readline().strip() != b'ply': raise ValueError('Not PLY')
        fields, count, vertex, binary = [], 0, False, False
        for _ in range(1000):
            words = stream.readline().decode('ascii').split()
            if not words: raise ValueError('Truncated PLY')
            if words[:2] == ['format','binary_little_endian']: binary = True
            if words[0] == 'element':
                vertex = words[1] == 'vertex'
                if vertex: count = int(words[2])
            if words[0] == 'property' and vertex: fields.append((words[2],types[words[1]]))
            if words[0] == 'end_header': break
        if not binary: raise ValueError('Expected binary COLMAP PLY')
        records = np.fromfile(stream, dtype=np.dtype(fields), count=count)
    if len(records) != count: raise ValueError('Truncated vertices')
    return np.column_stack([records[axis] for axis in 'xyz']).astype(float)
