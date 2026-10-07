"""Blender: inspect and pack an experimental textured mesh, never alter its source."""
import argparse
import math
import json
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--input', required=True)
    parser.add_argument('--output', required=True)
    parser.add_argument('--alignment', help='Optional camera-derived COLMAP to glTF similarity report')
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    output = Path(args.output).resolve()
    output.mkdir(parents=True, exist_ok=False)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(Path(args.input).resolve()))
    if args.alignment:
        transform = json.loads(Path(args.alignment).read_text())['transform']
        rotation, translation, scale = transform['rotation'], transform['translation'], transform['scale']
        similarity = Matrix([[scale * rotation[i][j] for j in range(3)] + [translation[i]]
                             for i in range(3)] + [[0, 0, 0, 1]])
        # glTF importer maps (x,y,z) to Blender (x,-z,y).
        basis = Matrix(((1,0,0,0),(0,0,-1,0),(0,1,0,0),(0,0,0,1)))
        converted = basis @ similarity @ basis.inverted()
        for obj in list(bpy.context.scene.objects):
            if obj.parent is None:
                obj.matrix_world = converted @ obj.matrix_world
        bpy.context.view_layer.update()
    meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
    if not meshes:
        raise ValueError('No imported mesh')
    # Embed external texture images so protected browser loading needs one file.
    bpy.ops.export_scene.gltf(filepath=str(output / 'textured-packed.glb'), export_format='GLB')
    points = [o.matrix_world @ Vector(p) for o in meshes for p in o.bound_box]
    center = sum(points, Vector()) / len(points)
    radius = max((p - center).length for p in points)
    # Unlit texture inspection avoids confounding the photos with new lighting.
    for material in bpy.data.materials:
        if not material.use_nodes:
            continue
        nodes = material.node_tree.nodes
        shader = next((n for n in nodes if n.type == 'BSDF_PRINCIPLED'), None)
        target = next((n for n in nodes if n.type == 'OUTPUT_MATERIAL'), None)
        if shader and target:
            emission = nodes.new('ShaderNodeEmission')
            color = shader.inputs['Base Color']
            if color.is_linked:
                material.node_tree.links.new(color.links[0].from_socket, emission.inputs['Color'])
            else:
                emission.inputs['Color'].default_value = color.default_value
            material.node_tree.links.new(emission.outputs[0], target.inputs['Surface'])
    scene = bpy.context.scene
    scene.render.engine = 'BLENDER_EEVEE'
    scene.render.resolution_x = 1000
    scene.render.resolution_y = 800
    scene.render.resolution_percentage = 100
    scene.view_settings.view_transform = 'Standard'
    bpy.ops.object.camera_add()
    camera = bpy.context.object
    scene.camera = camera
    camera.data.lens = 40
    camera.data.clip_end = radius * 100
    for i in range(4):
        angle = i * math.pi / 2
        direction = Vector((math.cos(angle), math.sin(angle), .65)).normalized()
        camera.location = center + direction * radius * 2.8
        camera.rotation_euler = (center - camera.location).to_track_quat('-Z', 'Y').to_euler()
        scene.render.filepath = str(output / f'overview-{i}.png')
        bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    main()
