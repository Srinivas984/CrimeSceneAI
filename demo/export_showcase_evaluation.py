"""Blender-only visible-silhouette labels for the frozen v4 evaluation scene.

No source blend/images, case database, or detector weights are modified. These
are synthetic authored labels, NOT predictions or reconstructed geometry.
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

import bpy
import numpy as np


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True)
    parser.add_argument('--limit', type=int, default=56)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    output = Path(args.output).resolve()
    output.mkdir(parents=True, exist_ok=False)
    source = Path(bpy.data.filepath)
    root = source.parent
    truth = json.loads((root / 'truth.json').read_text())
    groups = {
        'Handgun': lambda name: name.startswith('service_pistol_'),
        'Knife': lambda name: name.startswith('fish_knife_'),
        'Hammer': lambda name: name == 'cross_pein_hammer',
        'Blood': lambda name: name.startswith(('Simulated blood stain', 'Simulated stain drop')),
    }
    colors = {'Handgun': (1, 0, 0), 'Knife': (0, 1, 0),
              'Hammer': (0, 0, 1), 'Blood': (1, 1, 0)}
    membership = {name: [] for name in groups}
    for obj in bpy.data.objects:
        obj.color = (0, 0, 0, 1)
        if obj.type != 'MESH':
            continue
        for name, matches in groups.items():
            if matches(obj.name):
                obj.color = (*colors[name], 1)
                membership[name].append(obj.name)
    if any(not names for names in membership.values()):
        raise ValueError(f'Missing authored evidence parts: {membership}')
    scene = bpy.context.scene
    scene.render.engine = 'BLENDER_WORKBENCH'
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGB'
    scene.render.film_transparent = False
    scene.display.render_aa = 'OFF'
    shading = scene.display.shading
    shading.light = 'FLAT'
    shading.color_type = 'OBJECT'
    shading.background_type = 'WORLD'
    scene.world.color = (0, 0, 0)
    shading.show_shadows = False
    shading.show_cavity = False
    shading.show_specular_highlight = False
    shading.show_object_outline = False
    scene.view_settings.view_transform = 'Standard'
    scene.view_settings.look = 'None'
    scene.view_settings.exposure = 0
    scene.view_settings.gamma = 1
    scene.render.use_compositing = False
    report = {'provenance': 'synthetic_authored_visible_silhouette',
              'status': 'IN_PROGRESS', 'expected_images': len(truth['cameras'][:args.limit]),
              'split': 'evaluation_only_do_not_train', 'source_blend': str(source),
              'source_sha256': hashlib.sha256(source.read_bytes()).hexdigest(),
              'members': membership, 'images': [],
              'limitations': 'Opaque Workbench silhouettes, not photographic segmentation; visually review alignment. Stain group includes separate drops. No real-world generalization claim.'}
    for view in truth['cameras'][:args.limit]:
        scene.camera = bpy.data.objects[view['id']]
        mask_path = output / view['name']
        scene.render.filepath = str(mask_path)
        bpy.ops.render.render(write_still=True)
        image = bpy.data.images.load(str(mask_path), check_existing=False)
        width, height = image.size
        pixels = np.empty(width * height * 4, dtype=np.float32)
        image.pixels.foreach_get(pixels)
        pixels = pixels.reshape(height, width, 4)[::-1, :, :3]
        boxes = []
        for name, color in colors.items():
            visible = np.all(np.abs(pixels - color) < .05, axis=2)
            yy, xx = np.nonzero(visible)
            if len(xx):
                boxes.append({'class': name, 'bbox': [int(xx.min()), int(yy.min()), int(xx.max()) + 1, int(yy.max()) + 1],
                              'visible_pixels': int(len(xx))})
        bpy.data.images.remove(image)
        photo = root / 'photos' / view['name']
        report['images'].append({'name': view['name'], 'source_image': str(photo),
                                 'sha256': hashlib.sha256(photo.read_bytes()).hexdigest(),
                                 'width': width, 'height': height, 'boxes': boxes})
        (output / 'labels.json').write_text(json.dumps(report, indent=2))
        print('LABELED', view['name'], boxes, flush=True)
    if hashlib.sha256(source.read_bytes()).hexdigest() != report['source_sha256']:
        raise ValueError('Source blend changed during export')
    report['status'] = 'COMPLETE'
    (output / 'labels.json').write_text(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
