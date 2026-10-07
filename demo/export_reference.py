"""Refresh GLTF reference materials from the existing .blend without changing photos."""
from pathlib import Path
import bpy

directory=Path(bpy.data.filepath).parent
for mat in bpy.data.materials:
    if mat.use_nodes:
        bsdf=mat.node_tree.nodes.get("Principled BSDF")
        if bsdf:
            for link in list(bsdf.inputs["Base Color"].links):
                mat.node_tree.links.remove(link)
            bsdf.inputs["Base Color"].default_value=mat.diffuse_color
bpy.ops.export_scene.gltf(filepath=str(directory/"ground-truth.glb"),export_format="GLB",export_cameras=False,export_lights=False)
