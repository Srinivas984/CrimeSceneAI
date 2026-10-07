"""Render prepared extra coverage into a new folder; never overwrite images."""
import argparse
import hashlib
import json
import sys
from pathlib import Path

import bpy


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True)
    parser.add_argument('--preview', action='store_true', help='Workbench geometry-only contact views, NOT reconstruction inputs')
    parser.add_argument('--limit', type=int, default=96)
    parser.add_argument('--resume', action='store_true')
    parser.add_argument('--device', choices=('CPU', 'CUDA', 'OPTIX'), default='CPU')
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    source = Path(bpy.data.filepath)
    capture = json.loads((source.parent/'capture.json').read_text())
    output = Path(args.output).resolve()
    if not 1 <= args.limit <= len(capture['cameras']):
        raise ValueError('Limit must select at least one available camera')
    source_hash = hashlib.sha256(source.read_bytes()).hexdigest()
    settings = {'preview': args.preview, 'limit': args.limit, 'device': args.device,
                'source_sha256': source_hash}
    if args.resume:
        report = json.loads((output/'render.json').read_text())
        if report.get('settings') != settings:
            raise ValueError('Resume settings/source do not match')
        for item in report['images']:
            if hashlib.sha256((output/item['file']).read_bytes()).hexdigest() != item['sha256']:
                raise ValueError('Existing rendered image changed')
    else:
        output.mkdir(parents=True, exist_ok=False)
        report = {'status': 'IN_PROGRESS', 'preview_only': args.preview, 'images': [],
                  'settings': settings, 'expected_images': args.limit,
                  'notice': 'Synthetic camera coverage extension; known renderer intrinsics, not recovered geometry.'}
    scene = bpy.context.scene
    if args.preview:
        scene.render.engine = 'BLENDER_WORKBENCH'
        scene.display.shading.light = 'STUDIO'
        scene.display.shading.color_type = 'MATERIAL'
        scene.render.resolution_percentage = 35
    else:
        scene.render.engine = 'CYCLES'
        scene.cycles.samples = 48
        scene.cycles.use_denoising = True
        scene.render.resolution_percentage = 100
        if args.device != 'CPU':
            preferences = bpy.context.preferences.addons['cycles'].preferences
            preferences.compute_device_type = args.device
            preferences.get_devices()
            available = [d for d in preferences.devices if d.type == args.device]
            if not available:
                raise ValueError(f'No {args.device} device available')
            for device in preferences.devices:
                device.use = device.type == args.device
            scene.cycles.device = 'GPU'
        else:
            scene.cycles.device = 'CPU'
    (output/'render.json').write_text(json.dumps(report, indent=2))
    completed = {item['file'] for item in report['images']}
    for view in capture['cameras'][:args.limit]:
        if view['file'] in completed:
            continue
        scene.camera = bpy.data.objects[view['camera']]
        target = output/view['file']
        if target.exists():
            raise ValueError(f'Untracked output exists; preserve and review it: {target}')
        scene.render.filepath = str(target)
        bpy.ops.render.render(write_still=True)
        camera = scene.camera
        width = round(scene.render.resolution_x * scene.render.resolution_percentage / 100)
        height = round(scene.render.resolution_y * scene.render.resolution_percentage / 100)
        if camera.data.sensor_fit != 'HORIZONTAL' or camera.data.shift_x or camera.data.shift_y or scene.render.pixel_aspect_x != scene.render.pixel_aspect_y:
            raise ValueError('Calibration export requires centered horizontal-fit square-pixel camera')
        focal = camera.data.lens / camera.data.sensor_width * width
        report['images'].append({'file': view['file'], 'sha256': hashlib.sha256(target.read_bytes()).hexdigest(),
                                 'camera_to_world_blender': [list(row) for row in camera.matrix_world],
                                 'intrinsics': {'model': 'PINHOLE', 'width': width, 'height': height,
                                                'fx': focal, 'fy': focal, 'cx': width/2, 'cy': height/2}})
        (output/'render.json').write_text(json.dumps(report, indent=2))
    if hashlib.sha256(source.read_bytes()).hexdigest() != source_hash:
        raise ValueError('Source scene changed during rendering')
    report['status'] = 'COMPLETE'
    (output/'render.json').write_text(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
