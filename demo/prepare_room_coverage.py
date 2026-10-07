"""Blender: prepare additional wall-facing cameras without changing the source.

Only a NEW blend/manifest is saved. No authored geometry is used as recovered
geometry. Rendering is explicit and can be resumed camera by camera.
"""
import argparse
import hashlib
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    root = Path(args.output).resolve()
    if root.exists():
        raise ValueError('Use a new output directory')
    source = Path(bpy.data.filepath)
    digest = hashlib.sha256(source.read_bytes()).hexdigest()
    root.mkdir(parents=True)
    scene = bpy.context.scene
    records = []
    # Multiple positions provide parallax; yaw sweeps cover walls rather than
    # repeating the original cameras aimed at the central floor only.
    positions = [(-.85, -1.8), (.85, -1.8), (-.85, -.2), (.85, -.2)]
    for z in (1.15, 1.8):
        for x, y in positions:
            for yaw in range(0, 360, 30):
                angle = math.radians(yaw)
                target = Vector((x+math.cos(angle)*3, y+math.sin(angle)*3, z+.05))
                bpy.ops.object.camera_add(location=(x, y, z))
                camera = bpy.context.object
                camera.name = f'coverage-{len(records)+1:03}'
                camera.data.lens = 28
                camera.data.sensor_width = 36
                camera.data.sensor_fit = 'HORIZONTAL'
                camera.data.clip_start = .01
                camera.rotation_euler = (target-camera.location).to_track_quat('-Z', 'Y').to_euler()
                records.append({'camera': camera.name, 'file': camera.name+'.png', 'position': list(camera.location)})
    scene.camera = bpy.data.objects[records[0]['camera']]
    bpy.ops.wm.save_as_mainfile(filepath=str(root/'capture-scene.blend'))
    manifest = {'source': str(source), 'source_sha256': digest, 'status': 'PREPARED_NOT_RENDERED',
                'cameras': records, 'notice': 'Synthetic capture extension. Camera clearance and image quality require review before reconstruction; known renderer intrinsics. No reconstruction result claimed.'}
    (root/'capture.json').write_text(json.dumps(manifest, indent=2))
    if hashlib.sha256(source.read_bytes()).hexdigest() != digest:
        raise ValueError('Source changed')
    print('Prepared', len(records), 'additional views; source unchanged')


if __name__ == '__main__':
    main()
