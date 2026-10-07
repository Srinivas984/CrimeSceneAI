"""Blender CLI: simplify a recovered PLY, preserving vertex colours.
No authored room or ground-truth mesh is loaded.
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path
import bpy

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--input',required=True)
parser.add_argument('--output',required=True)
parser.add_argument('--faces',type=int,default=150000)
args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
source,destination=Path(args.input).resolve(),Path(args.output).resolve()
if destination.exists() or source==destination: raise ValueError('Output must be new')
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
bpy.ops.wm.ply_import(filepath=str(source))
obj=bpy.context.object
original_faces=len(obj.data.polygons)
modifier=obj.modifiers.new('Display simplification','DECIMATE')
modifier.ratio=min(1,args.faces/max(original_faces,1))
bpy.context.view_layer.objects.active=obj
bpy.ops.object.modifier_apply(modifier=modifier.name)
bpy.ops.wm.ply_export(filepath=str(destination),export_selected_objects=True,export_colors='SRGB',export_normals=True)
report={'source':str(source),'source_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),
        'output':str(destination),'output_sha256':hashlib.sha256(destination.read_bytes()).hexdigest(),
        'original_faces':original_faces,'display_faces':len(obj.data.polygons),'display_vertices':len(obj.data.vertices),
        'status':'ESTIMATED','notice':'Poisson interpolation from recovered points; simplification for display. No authored geometry added. Holes and interpolated surfaces do not establish observed walls or object identity.'}
destination.with_suffix('.json').write_text(json.dumps(report,indent=2))
print(json.dumps(report))
