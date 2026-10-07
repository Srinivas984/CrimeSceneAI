"""Render one fixed synthetic laboratory scene with Blender (no downloaded assets).

blender --background --python demo/build_synthetic_scene.py -- --output demo/generated
The .glb and truth.json are ground truth, NEVER reconstructed output or YOLO results.
"""
import argparse
import json
import math
import random
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

parser = argparse.ArgumentParser()
parser.add_argument("--output", default="demo/generated")
parser.add_argument("--views", type=int, default=16)
parser.add_argument("--feature-textures", action="store_true", help="Use fixed image textures to provide repeatable multiview feature support")
args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
output = Path(args.output).resolve()
output.mkdir(parents=True, exist_ok=True)
(output / "photos").mkdir(exist_ok=True)
if (output / "truth.json").exists():
    raise RuntimeError("Demo already exists; use a new --output directory to preserve it")
random.seed(42)
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)
scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.samples = 16
scene.cycles.use_denoising = True
scene.render.resolution_x, scene.render.resolution_y = 960, 720
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.world.color = (0.5, 0.5, 0.5)
scene.view_settings.view_transform = "AgX"


def material(name, color, noise=False, metal=0):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1)
    bsdf.inputs["Roughness"].default_value = .8
    bsdf.inputs["Metallic"].default_value = metal
    if noise and args.feature_textures:
        rng=np.random.default_rng(42+len(bpy.data.materials))
        values=np.repeat(np.repeat(rng.uniform(.35,1,(64,64)),8,axis=0),8,axis=1)
        values=np.clip(values+rng.normal(0,.03,values.shape),0,1)
        pixels=np.ones((512,512,4),dtype=np.float32)
        for channel,c in enumerate(color):
            pixels[:,:,channel]=values*c
        image=bpy.data.images.new(f"{name} fixed feature texture",width=512,height=512)
        image.pixels.foreach_set(pixels.ravel());image.pack()
        tex=mat.node_tree.nodes.new("ShaderNodeTexImage");tex.image=image
        mat.node_tree.links.new(tex.outputs['Color'],bsdf.inputs['Base Color'])
    elif noise:
        tex = mat.node_tree.nodes.new("ShaderNodeTexNoise")
        tex.inputs["Scale"].default_value = 28
        ramp = mat.node_tree.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].color = (*(c*.45 for c in color), 1)
        ramp.color_ramp.elements[1].color = (*color, 1)
        mat.node_tree.links.new(tex.outputs["Fac"], ramp.inputs[0])
        mat.node_tree.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    return mat


wood = material("Warm walnut", (.28,.16,.075), True)
wall = material("Plaster", (.65,.7,.66), True)
floor = material("Textured oak", (.48,.34,.2), True)
metal = material("Tool steel", (.33,.36,.38), metal=.55)
black = material("Polymer", (.025,.032,.038))
blue = material("Blue fabric", (.075,.2,.3), True)
red = material("Synthetic red stain", (.22,.016,.01))
white = material("Ivory", (.75,.72,.63))
glass = material("Opaque training glass fragment", (.25,.56,.61), metal=.2)
objects = []


def box(name, position, size, mat, bevel=.025):
    bpy.ops.mesh.primitive_cube_add(size=1, location=position)
    ob = bpy.context.object
    ob.name = name
    ob.dimensions = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel:
        mod = ob.modifiers.new("Rounded edges", "BEVEL")
        mod.width, mod.segments = min(bevel, min(size)/4), 2
    ob.data.materials.append(mat)
    return ob


def sphere(name, pos, scale, mat):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=12, location=pos)
    ob = bpy.context.object
    ob.name, ob.scale = name, scale
    ob.data.materials.append(mat)
    return ob


def evidence(name, category, parts):
    objects.append({"id": f"truth-{len(objects)+1}", "class": name, "category": category, "parts": parts})


box("Floor", (0,0,-.08), (6,6,.16), floor)
box("Back wall", (0,3,1.5), (6,.15,3), wall)
box("Left wall", (-3,0,1.5), (.15,6,3), wall)
box("Right wall", (3,0,1.5), (.15,6,3), wall)
# Entrance remains open to make source views possible; no inferred fourth wall.
box("Door", (-1.8,2.90,1.05), (.9,.08,2.1), wood)
sphere("Door handle", (-1.47,2.82,1.05), (.035,.05,.035), metal)
box("Window frame", (2.89,.8,1.8), (.08,1.8,1.25), white)
box("Window opaque demo glass", (2.83,.8,1.8), (.04,1.6,1.08), blue)
box("Window crossbar", (2.78,.8,1.8), (.04,.035,1.08), white)
box("Bed frame", (-1.85,.1,.27), (1.45,2.2,.42), wood)
box("Mattress", (-1.85,.1,.56), (1.42,2.1,.22), white)
box("Bedspread", (-1.85,-.1,.70), (1.42,1.65,.08), blue)
box("Pillow", (-1.85,.85,.74), (.95,.4,.18), white)
box("Desk", (1.7,1.9,.85), (1.7,.9,.1), wood)
for x in (.98,2.42):
    for y in (1.54,2.25):
        box("Desk leg", (x,y,.42), (.08,.08,.84), black)
box("Chair seat", (1.6,.92,.47), (.48,.48,.09), wood)
box("Chair back", (1.6,.68,.84), (.48,.06,.65), wood)
for x in (1.42,1.78):
    for y in (.74,1.1):
        box("Chair leg", (x,y,.24), (.04,.04,.48), metal)
box("Cabinet", (-.15,2.7,.65), (1.3,.45,1.3), wood)
for z in (.4,.8,1.15):
    box("Drawer detail", (-.15,2.46,z), (1.13,.025,.2), white)
    box("Handle", (-.15,2.41,z), (.23,.045,.025), black)
# Distinct room texture landmarks, fixed across every view.
for i in range(40):
    x,y = random.uniform(-2.8,2.8),random.uniform(-2.8,2.8)
    ob = box(f"Floor grain {i}", (x,y,.004), (random.uniform(.04,.16),random.uniform(.01,.04),.006),
             material(f"grain{i}", (random.uniform(.15,.4),.12,.055)), 0)
    ob.rotation_euler.z = random.uniform(-3,3)
for i in range(9):
    box(f"Book {i}", (1.1+i*.14,1.95,.99), (.10,.26,.19+random.uniform(0,.1)),
        material(f"Book color {i}", (random.random()*.7,random.random()*.7,random.random()*.7)))
for i in range(4):
    box(f"Wall art {i}", (-.8+i*.65,2.90,2.15), (.42,.04,.52),
        material(f"Art {i}", (random.random()*.6,random.random()*.6,random.random()*.6)))

gun = [box("Handgun slide", (.3,-.65,.085), (.32,.08,.08), black),
       box("Handgun grip", (.19,-.75,.05), (.1,.18,.065), black),
       box("Handgun trigger guard", (.31,-.72,.045), (.095,.07,.035), metal)]
evidence("Handgun", "Weapons", gun)
knife = [box("Knife handle", (.9,-.65,.035), (.16,.047,.04), wood),
         box("Knife blade", (1.1,-.65,.025), (.25,.045,.009), metal)]
evidence("Knife", "Weapons", knife)
hammer = [box("Hammer handle", (.42,.1,.045), (.035,.35,.035), wood),
          box("Hammer head", (.42,.3,.06), (.16,.06,.065), metal)]
evidence("Hammer", "Weapons", hammer)
evidence("Phone", "Other objects", [box("Phone", (1.45,1.8,.92), (.17,.085,.018), black)])
evidence("Bullet casing", "Bullet evidence", [box("Inert cartridge", (.8,-.08,.018), (.04,.016,.016), material("Brass", (.5,.35,.07), metal=.5))])
evidence("Clothing", "Other objects", [sphere("Cloth", (.0,1.6,.07), (.35,.3,.06), blue)])
evidence("Broken Glass", "Other objects", [box("Glass shard", (1.4,-.1,.012), (.07,.1,.006), glass)])
evidence("Synthetic stain", "Blood evidence", [sphere("Artificial stain", (-.35,-.6,.01), (.22,.12,.009), red)])
dummy = [sphere("Training mannequin torso", (-.4,.65,.16), (.24,.45,.15), blue),
         sphere("Training mannequin head", (-.4,1.2,.16), (.13,.15,.13), white)]
for x in (-.53,-.27):
    dummy.append(sphere("Mannequin leg", (x,-.04,.13), (.1,.35,.11), blue))
evidence("Training mannequin", "Body observations", dummy)
for i in range(5):
    # Geometry-based shoe tread impression, not a simulated inference.
    box("Shoe tread", (1.7,-1.3+i*.03,.006), (.075,.015,.005), black, 0)

for pos,power,size in (((0,0,2.8),550,4), ((0,-2.6,2.4),350,3)):
    bpy.ops.object.light_add(type="AREA", location=pos)
    bpy.context.object.data.energy = power
    bpy.context.object.data.shape = "DISK"
    bpy.context.object.data.size = size

def gltf_point(v):
    return [round(float(v[0]),6),round(float(v[2]),6),round(float(-v[1]),6)]

truth = {"provenance":"synthetic_ground_truth", "units":"metres (synthetic ground truth only)",
         "notice":"Procedurally authored laboratory fixture, not a photographic reconstruction or model prediction.",
         "objects":[], "cameras":[]}
for item in objects:
    corners = [part.matrix_world @ Vector(corner) for part in item["parts"] for corner in part.bound_box]
    center = sum(corners, Vector())/len(corners)
    truth["objects"].append({"id":item["id"], "class":item["class"], "category":item["category"],
                             "position":gltf_point(center), "source":"synthetic_ground_truth", "observations":[]})
bpy.ops.object.camera_add()
camera = bpy.context.object
camera.name = "Render camera"
camera.data.lens = 24
camera.data.sensor_width = 36
scene.camera = camera
for i in range(args.views):
    # Continuous inward-facing arc: consecutive frames differ by about 12 degrees.
    angle = math.radians(-165 + i*165/max(args.views-1,1))
    camera.location = (2.5*math.cos(angle),2.5*math.sin(angle),1.45+0.12*math.sin(i*.4))
    camera.rotation_euler = (Vector((0,.25,.35))-camera.location).to_track_quat("-Z","Y").to_euler()
    bpy.context.view_layer.update()
    filename = f"photo-{i+1:02}.png"
    scene.render.filepath = str(output/"photos"/filename)
    bpy.ops.render.render(write_still=True)
    forward = camera.matrix_world.to_quaternion() @ Vector((0,0,-1))
    up = camera.matrix_world.to_quaternion() @ Vector((0,1,0))
    truth["cameras"].append({"id":str(i+1), "name":filename,"position":gltf_point(camera.location),
                             "forward":gltf_point(forward),"up":gltf_point(up)})
    for item, record in zip(objects, truth["objects"]):
        points = [world_to_camera_view(scene,camera,p.matrix_world @ Vector(c)) for p in item["parts"] for c in p.bound_box]
        if all(p.z > 0 for p in points):
            bounds = [min(p.x for p in points)*960, (1-max(p.y for p in points))*720,
                      max(p.x for p in points)*960, (1-min(p.y for p in points))*720]
            if bounds[2]>0 and bounds[0]<960 and bounds[3]>0 and bounds[1]<720:
                record["observations"].append({"image":filename,"bbox":[round(max(0,min(v,960 if j%2==0 else 720)),2) for j,v in enumerate(bounds)],
                                                "visibility":"projected extent; occlusion not measured"})
scene.camera = None
bpy.data.objects.remove(camera, do_unlink=True)
# GLTF cannot represent Blender procedural material graphs. Preserve base colours
# in the interactive reference; source photos retain their rendered texture.
for mat in bpy.data.materials:
    if mat.use_nodes:
        bsdf=mat.node_tree.nodes.get("Principled BSDF")
        if bsdf and not args.feature_textures:
            for link in list(bsdf.inputs["Base Color"].links):
                mat.node_tree.links.remove(link)
            bsdf.inputs["Base Color"].default_value=mat.diffuse_color
bpy.ops.export_scene.gltf(filepath=str(output/"ground-truth.glb"), export_format="GLB", export_cameras=False, export_lights=False)
(output/"truth.json").write_text(json.dumps(truth,indent=2),encoding="utf-8")
bpy.ops.wm.save_as_mainfile(filepath=str(output/"source-scene.blend"))
print(f"Synthetic source scene and {args.views} views: {output}")
