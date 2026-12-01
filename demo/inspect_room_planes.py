"""Find observed planar patches; does not generate or invent a room enclosure."""
import argparse
import json
from pathlib import Path
import numpy as np
import open3d as o3d


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cloud', required=True)
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    output = Path(args.output)
    if output.exists():
        raise ValueError('Use a new report path')
    cloud = o3d.io.read_point_cloud(args.cloud).voxel_down_sample(.03)
    records = []
    for index in range(12):
        plane, indices = cloud.segment_plane(distance_threshold=.02, ransac_n=3, num_iterations=1500)
        if len(indices) < 200:
            break
        points = np.asarray(cloud.points)[indices]
        center = points.mean(axis=0)
        _, _, basis = np.linalg.svd(points-center, full_matrices=False)
        coordinates = (points-center) @ basis[:2].T
        low, high = np.percentile(coordinates, [1, 99], axis=0)
        records.append({'plane': plane.tolist(), 'support': len(indices), 'center': center.tolist(),
                        'basis': basis[:2].tolist(), 'range': [low.tolist(), high.tolist()],
                        'rms': float(np.sqrt(np.mean(((points @ np.array(plane[:3]))+plane[3])**2))),
                        'extent': (high-low).tolist(), 'status': 'ESTIMATED',
                        'confidence': None, 'notice': 'Observed planar patch; class, complete bounds and probability unknown.'})
        cloud = cloud.select_by_index(indices, invert=True)
    output.write_text(json.dumps({'cloud': args.cloud, 'patches': records}, indent=2))
    print(json.dumps(records))


if __name__ == '__main__':
    main()
