"""Blender-only, read-only evaluation against the authored synthetic surface.

blender --background source-scene.blend --python demo/compare_dense_surfaces.py --
  --alignment camera-benchmark.json --cloud cloud.ply --output comparison.json
This uses ground truth for evaluation, never to add or correct reconstructed points.
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree


def read_points(path):
    types = {'float': '<f4', 'float32': '<f4', 'double': '<f8', 'float64': '<f8',
             'uchar': 'u1', 'uint8': 'u1', 'int': '<i4', 'uint': '<u4'}
    with Path(path).open('rb') as stream:
        if stream.readline().strip() != b'ply':
            raise ValueError('Not a PLY file')
        fields, count, vertex, binary = [], None, False, False
        for _ in range(1000):
            line = stream.readline().decode('ascii').strip()
            if not line:
                raise ValueError('Truncated PLY header')
            words = line.split()
            if words[:2] == ['format', 'binary_little_endian']:
                binary = True
            if words[0] == 'element':
                vertex = words[1] == 'vertex'
                if vertex:
                    count = int(words[2])
            if words[0] == 'property' and vertex:
                fields.append((words[2], types[words[1]]))
            if line == 'end_header':
                break
        if not binary or count is None or count < 1:
            raise ValueError('Expected nonempty binary little-endian COLMAP PLY')
        records = np.fromfile(stream, dtype=np.dtype(fields), count=count)
        if len(records) != count:
            raise ValueError('Truncated PLY vertices')
    points = np.column_stack([records[axis] for axis in 'xyz']).astype(float)
    if not np.isfinite(points).all():
        raise ValueError('Nonfinite PLY coordinates')
    return points


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--alignment', required=True)
    parser.add_argument('--cloud', action='append', required=True)
    parser.add_argument('--output', required=True)
    parser.add_argument('--surface-samples', type=int, default=50000)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    payload = json.loads(Path(args.alignment).read_text())
    if 'camera_alignment' in payload:
        alignment = payload['camera_alignment']
        scale = alignment['scale_for_evaluation_only']
        rotation = np.array(alignment['rotation_for_evaluation_only'])
        translation = np.array(alignment['translation_for_evaluation_only'])
    else:
        # Coverage camera reports use the same glTF frame and explicit fit split.
        if 'fit_original_cameras' not in payload or 'held_out_original' not in payload:
            raise ValueError('Expected a camera-evaluation alignment report')
        alignment = payload['transform']
        scale = alignment['scale']
        rotation = np.array(alignment['rotation'])
        translation = np.array(alignment['translation'])
    vertices, faces, face_objects = [], [], []
    depsgraph = bpy.context.evaluated_depsgraph_get()
    for obj in bpy.context.scene.objects:
        if obj.type != 'MESH' or obj.hide_render:
            continue
        evaluated = obj.evaluated_get(depsgraph)
        mesh = evaluated.to_mesh()
        try:
            mesh.calc_loop_triangles()
            offset = len(vertices)
            vertices.extend(evaluated.matrix_world @ v.co for v in mesh.vertices)
            faces.extend(tuple(offset + i for i in t.vertices) for t in mesh.loop_triangles)
            face_objects.extend([obj.name] * len(mesh.loop_triangles))
        finally:
            evaluated.to_mesh_clear()
    if not faces:
        raise ValueError('No authored reference surfaces')
    tree = BVHTree.FromPolygons(vertices, faces, all_triangles=True)
    # Area-weighted deterministic sampling covers ALL authored surfaces, including
    # surfaces hidden from input cameras; this is a conservative completeness domain.
    triangles = np.array([[vertices[i] for i in face] for face in faces], dtype=float)
    areas = np.linalg.norm(np.cross(triangles[:,1]-triangles[:,0], triangles[:,2]-triangles[:,0]),axis=1)/2
    rng = np.random.default_rng(20260920)
    chosen_indices = rng.choice(len(triangles), args.surface_samples, p=areas/areas.sum())
    chosen = triangles[chosen_indices]
    sample_objects = np.array(face_objects)[chosen_indices]
    u = np.sqrt(rng.random((args.surface_samples,1))); v = rng.random((args.surface_samples,1))
    samples = (1-u)*chosen[:,0] + u*(1-v)*chosen[:,1] + u*v*chosen[:,2]
    results = []
    for cloud in args.cloud:
        path = Path(cloud).resolve()
        points = read_points(path)
        aligned = scale * (points @ rotation.T) + translation
        # Reference JSON uses glTF (x,z,-y), but the .blend surface is Blender XYZ.
        blender_points = np.column_stack([aligned[:, 0], -aligned[:, 2], aligned[:, 1]])
        distances = np.array([tree.find_nearest(Vector(p))[3] for p in blender_points])
        cloud_tree = KDTree(len(blender_points))
        for index, point in enumerate(blender_points): cloud_tree.insert(Vector(point), index)
        cloud_tree.balance()
        reverse = np.array([cloud_tree.find(Vector(p))[2] for p in samples])
        results.append({'path': str(path), 'sha256': hashlib.sha256(path.read_bytes()).hexdigest(),
                        'point_count': len(points), 'median_metres': float(np.median(distances)),
                        'mean_metres': float(distances.mean()), 'p95_metres': float(np.percentile(distances, 95)),
                        'fraction_within_2cm': float(np.mean(distances <= .02)),
                        'fraction_within_5cm': float(np.mean(distances <= .05)),
                        'fraction_within_10cm': float(np.mean(distances <= .1)),
                        'two_way': {str(t): {'precision':float(np.mean(distances<=t)), 'completeness':float(np.mean(reverse<=t))} for t in (.02,.05,.10)},
                        'surface_sample_count':len(samples), 'surface_sample_seed':20260920,
                        'per_object_completeness_5cm': {name: {
                            'samples': int(np.sum(sample_objects == name)),
                            'fraction': float(np.mean(reverse[sample_objects == name] <= .05))}
                            for name in sorted(set(sample_objects))},
                        'completeness_domain':'Area-weighted full authored surfaces, including unobserved/occluded surfaces'})
    report = {'reference_blend': bpy.data.filepath, 'alignment_report': str(Path(args.alignment).resolve()),
              'clouds': results, 'limitations': [
                  'Precision uses exact mesh distance; completeness uses deterministic area-weighted surface samples. Neither establishes object identity.',
                  'A wrong point near any reference surface can have a small residual.',
                  'Synthetic camera alignment uncertainty is included in these residuals.',
                  'Used for parameter development on this fixture, not an independent accuracy benchmark.',
                  'No geometry, detections or production configuration is modified.']}
    with Path(args.output).open('x', encoding='utf-8') as stream:
        json.dump(report, stream, indent=2)
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
