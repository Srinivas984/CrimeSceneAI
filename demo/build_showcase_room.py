"""Author a separate synthetic room; NEVER use its truth as detector/reconstruction output.

Blender --background --python demo/build_showcase_room.py -- --output NEW_DIR --preview
Resume all photographs: Blender --background NEW_DIR/source-scene.blend --python
demo/build_showcase_room.py -- --output NEW_DIR --resume
"""
import argparse
import json
import math
import random
import sys
from pathlib import Path
import bpy
from mathutils import Vector, Matrix

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--output', required=True)
parser.add_argument('--preview', action='store_true')
parser.add_argument('--resume', action='store_true')
args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
root = Path(args.output).resolve()
random.seed(270926)


def configure():
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = 48
    scene.cycles.use_denoising = True
    prefs = bpy.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type = 'OPTIX'
    prefs.get_devices()
    for device in prefs.devices:
        device.use = device.type == 'OPTIX'
    scene.cycles.device = 'GPU'
    scene.render.resolution_x, scene.render.resolution_y = 1440, 1080
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.view_settings.view_transform = 'AgX'
    return scene


def material(name, color, rough=.6, metallic=0, grain=0):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1)
    mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    shader = nodes.get('Principled BSDF')
    shader.inputs['Base Color'].default_value = (*color, 1)
    shader.inputs['Roughness'].default_value = rough
    shader.inputs['Metallic'].default_value = metallic
    if grain:
        noise = nodes.new('ShaderNodeTexNoise')
        noise.inputs['Scale'].default_value = grain
        bump = nodes.new('ShaderNodeBump')
        bump.inputs['Strength'].default_value = .18
        bump.inputs['Distance'].default_value = .008
        links.new(noise.outputs['Fac'], bump.inputs['Height'])
        links.new(bump.outputs['Normal'], shader.inputs['Normal'])
    return mat


def box(name, pos, dims, mat, bevel=.012):
    bpy.ops.mesh.primitive_cube_add(size=1, location=pos)
    ob = bpy.context.object
    ob.name, ob.dimensions = name, dims
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    ob.data.materials.append(mat)
    if bevel:
        mod = ob.modifiers.new('Soft manufactured edges', 'BEVEL')
        mod.width, mod.segments = min(bevel, min(dims)*.45), 5
        ob.modifiers.new('Surface normals', 'WEIGHTED_NORMAL')
    return ob


def ellipsoid(name, pos, scale, mat):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=40, ring_count=24, location=pos)
    ob = bpy.context.object
    ob.name, ob.scale = name, scale
    ob.data.materials.append(mat)
    for poly in ob.data.polygons:
        poly.use_smooth = True
    return ob


def rod(name, a, b, radius, mat):
    delta = Vector(b)-Vector(a)
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=radius, depth=delta.length, location=(Vector(a)+Vector(b))/2)
    ob = bpy.context.object
    ob.name = name
    ob.rotation_euler = delta.to_track_quat('Z', 'Y').to_euler()
    ob.data.materials.append(mat)
    bevel = ob.modifiers.new('Edge rounding', 'BEVEL')
    bevel.width, bevel.segments = radius*.15, 3
    ob.modifiers.new('Normals', 'WEIGHTED_NORMAL')
    return ob


def prism(name, xy, z, thickness, mat):
    n = len(xy)
    vertices = [(x,y,z+h) for h in (0,thickness) for x,y in xy]
    faces = [tuple(reversed(range(n))),tuple(range(n,2*n))]
    faces += [(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vertices, [], faces); mesh.update()
    ob = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(ob)
    ob.data.materials.append(mat)
    mod = ob.modifiers.new('Edge highlights', 'BEVEL'); mod.width=.002; mod.segments=3
    ob.modifiers.new('Normals','WEIGHTED_NORMAL')
    return ob


def point(v):
    return [float(v[0]),float(v[2]),float(-v[1])]


def furniture(asset, position, rotation, width):
    before=set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(Path('demo/showcase-assets').resolve()/asset/f'{asset}.gltf'))
    meshes=[ob for ob in set(bpy.data.objects)-before if ob.type=='MESH']
    for ob in meshes:
        matrix=ob.matrix_world.copy();ob.parent=None;ob.matrix_world=matrix
    corners=[ob.matrix_world@Vector(c) for ob in meshes for c in ob.bound_box]
    low=Vector([min(c[i] for c in corners) for i in range(3)])
    high=Vector([max(c[i] for c in corners) for i in range(3)])
    center=Vector(((low.x+high.x)/2,(low.y+high.y)/2,low.z))
    transform=Matrix.Translation(Vector(position))@Matrix.Rotation(rotation,4,'Z')@Matrix.Scale(width/(high.x-low.x),4)@Matrix.Translation(-center)
    for ob in meshes: ob.matrix_world=transform@ob.matrix_world


def evidence_asset(asset, position, length, angle):
    before=set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(Path('demo/showcase-assets').resolve()/asset/f'{asset}.gltf'))
    meshes=[ob for ob in set(bpy.data.objects)-before if ob.type=='MESH']
    if asset=='service_pistol':
        # The asset ships two cosmetic variants and detached display accessories.
        # Retain one assembled visual variant only; no extra magazines or rounds.
        for ob in list(meshes):
            if not ob.name.endswith('_a'):
                meshes.remove(ob)
                bpy.data.objects.remove(ob,do_unlink=True)
    for ob in meshes:
        matrix=ob.matrix_world.copy();ob.parent=None;ob.matrix_world=matrix
    corners=[ob.matrix_world@Vector(c) for ob in meshes for c in ob.bound_box]
    extent=[max(c[i] for c in corners)-min(c[i] for c in corners) for i in range(3)]
    thin=extent.index(min(extent))
    orient=Matrix.Rotation(math.pi/2,4,'Y' if thin==0 else 'X') if thin!=2 else Matrix.Identity(4)
    rotated=[orient@c for c in corners]
    low=Vector([min(c[i] for c in rotated) for i in range(3)])
    high=Vector([max(c[i] for c in rotated) for i in range(3)])
    center=Vector(((low.x+high.x)/2,(low.y+high.y)/2,low.z))
    transform=Matrix.Translation(Vector(position))@Matrix.Rotation(angle,4,'Z')@Matrix.Scale(length/max(extent),4)@Matrix.Translation(-center)@orient
    for ob in meshes: ob.matrix_world=transform@ob.matrix_world
    return meshes


if not args.resume:
    if root.exists():
        raise RuntimeError('Use a new output directory; existing artifacts are never overwritten')
    (root/'photos').mkdir(parents=True)
    bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
    scene = configure()
    plaster = material('Warm fine plaster',(.64,.60,.53),grain=100)
    cream = material('Painted ivory trim',(.76,.73,.66),.55)
    fabric = material('Woven warm grey linen',(.30,.28,.25),grain=230)
    charcoal = material('Charcoal cushion linen',(.10,.11,.105),grain=220)
    walnut = material('Oiled walnut',(.17,.085,.035),.42,grain=55)
    steel = material('Worn steel',(.34,.37,.39),.32,.85,grain=180)
    dark = material('Matte gunmetal',(.028,.033,.037),.36,.65)
    rubber = material('Black textured grip',(.012,.014,.016),.75,grain=190)
    blue = material('Blue knife handle',(.018,.075,.30),.32)
    blood = material('SIMULATED blood stain',(.075,.004,.003),.36)
    floor = material('Photographed oak floor CC0 Poly Haven',(.36,.25,.15),.6)
    nodes, links = floor.node_tree.nodes, floor.node_tree.links
    shader = nodes.get('Principled BSDF')
    for channel, socket in [('Diffuse','Base Color'),('Rough','Roughness'),('nor_gl',None)]:
        image = bpy.data.images.load(str(Path('demo/showcase-assets').resolve()/f'wood_floor_{channel}.jpg'))
        image.pack()
        tex = nodes.new('ShaderNodeTexImage'); tex.image=image
        if channel!='Diffuse': image.colorspace_settings.name='Non-Color'
        if socket: links.new(tex.outputs['Color'],shader.inputs[socket])
        else:
            normal=nodes.new('ShaderNodeNormalMap');normal.inputs['Strength'].default_value=.35
            links.new(tex.outputs['Color'],normal.inputs['Color']);links.new(normal.outputs['Normal'],shader.inputs['Normal'])
    floor_object=box('Floor', (0,0,-.08),(6,6,.16),floor,0)
    for loop in floor_object.data.loops:
        co=floor_object.data.vertices[loop.vertex_index].co
        floor_object.data.uv_layers.active.data[loop.index].uv=(co.x/3+.5,co.y/3+.5)
    # A complete enclosure, with a real window aperture and doorway opening.
    box('West wall',(-3,0,1.5),(.12,6,3),plaster)
    box('East wall',(3,0,1.5),(.12,6,3),plaster)
    box('South wall left',(-2, -3,1.5),(2,.12,3),plaster)
    box('South wall right',(1.55,-3,1.5),(2.9,.12,3),plaster)
    box('Door lintel',(-.45,-3,2.6),(1.1,.12,.8),plaster)
    box('North wall below window',(0,3,.55),(6,.12,1.1),plaster)
    box('North wall above window',(0,3,2.8),(6,.12,.4),plaster)
    for x in (-2.1,2.1): box('Window side wall',(x,3,1.85),(1.8,.12,1.5),plaster)
    box('Ceiling',(0,0,3.06),(6,6,.12),cream)
    for x in (-2.92,2.92): box('Skirting',(x,0,.08),(.05,6,.16),cream)
    box('North skirting',(0,2.92,.08),(6,.05,.16),cream)
    for x in (-1.22,0,1.22): box('Window mullion',(x,2.94,1.85),(.055,.08,1.55),cream)
    for z in (1.08,1.85,2.62): box('Window rail',(0,2.94,z),(2.5,.08,.055),cream)
    box('Window sill',(0,2.83,1.06),(2.65,.32,.065),walnut)
    # Sofa: rounded upholstered components, piping seams and softened cushions.
    box('Sofa plinth',(-2.18,.25,.23),(1.22,2.65,.30),walnut,.08)
    box('Sofa back',(-2.65,.25,.83),(.32,2.65,1.02),fabric,.14)
    for y in (-1.03,1.53): box('Sofa arm',(-2.12,y,.68),(1.3,.28,.63),fabric,.12)
    for y in (-.56,.25,1.06):
        box('Seat cushion',(-2.04,y,.49),(1.02,.77,.22),fabric,.095)
        cushion=box('Back cushion',(-2.43,y,.90),(.25,.76,.68),fabric,.10)
        cushion.rotation_euler.y=-.14
        for side in (-.365,.365): rod('Cushion piping',(-2.5,y+side,.58),(-1.56,y+side,.58),.0035,cream)
    pillow=box('Soft scatter cushion',(-2.22,1.02,.83),(.25,.48,.48),charcoal,.10)
    pillow.rotation_euler=(.15,.15,.12)
    # Cabinet and coffee table, kept away from central evidence area.
    box('Sideboard', (2.55,1.15,.47),(.66,1.7,.88),walnut,.022)
    for y in (.65,1.2,1.75):
        box('Cabinet panel',(2.205,y,.47),(.025,.51,.74),walnut)
        rod('Brass handle',(2.17,y-.09,.66),(2.17,y+.09,.66),.008,steel)
    box('Coffee table top',(-.25,1.1,.49),(1.15,.8,.055),walnut,.02)
    for x in (-.72,.22):
        for y in (.80,1.4): box('Table leg',(x,y,.25),(.065,.065,.48),walnut)
    rug=material('Natural rug',(.29,.245,.18),grain=300)
    box('Woven rug',(-.25,1.10,.012),(1.8,1.5,.024),rug,.009)
    for i in range(65): rod('Rug weave',(-1.14,.37+i*.022,.027),(.64,.37+i*.022,.027),.0015,cream)
    # Books and framed wall prints are fixed natural-looking feature landmarks.
    for i in range(7):
        cover=material(f'Book {i}',(.12+random.random()*.25,.09+random.random()*.20,.07+random.random()*.15))
        box(f'Book {i}',(2.52,.58+i*.11,1.02),(.25,.075,.25+random.random()*.07),cover)
    for x in (-2.91,):
        for y in (-1.9,1.95):
            box('Picture frame',(x,y,1.92),(.06,.6,.72),walnut)
            box('Print paper',(x+.037,y,1.92),(.01,.51,.63),cream,0)
            for i in range(18):
                ob=box('Abstract print brushstroke',(x+.045,y+random.uniform(-.21,.21),1.92+random.uniform(-.26,.26)),(.006,random.uniform(.02,.09),random.uniform(.02,.16)),charcoal,0)
    # Replace only this new scene's placeholder furniture with textured CC0 assets.
    for ob in list(bpy.data.objects):
        if ob.name.startswith(('Sofa','Seat cushion','Back cushion','Cushion piping','Soft scatter','Sideboard','Cabinet panel','Brass handle','Coffee table','Table leg','Book ')):
            bpy.data.objects.remove(ob,do_unlink=True)
    furniture('sofa_02',(-2.2,.3,0),math.pi/2,2.5)
    furniture('industrial_coffee_table',(-.25,1.1,.025),0,1.15)
    furniture('painted_wooden_cabinet',(2.55,1.1,0),-math.pi/2,1.6)
    # Static nonfunctional handgun prop: silhouette only, no mechanical internals.
    gx,gy=-.48,-1.0
    parts=[]
    parts.append(box('Handgun slide',(gx,gy,.065),(.24,.039,.041),dark,.005))
    outline=[(gx-.105,gy-.022),(gx+.10,gy-.022),(gx+.10,gy+.012),(gx-.014,gy+.02),(gx-.043,gy+.123),(gx-.098,gy+.112),(gx-.067,gy+.023)]
    parts.append(prism('Handgun frame and grip',outline,.016,.027,rubber))
    bpy.ops.mesh.primitive_torus_add(major_segments=48,minor_segments=10,location=(gx+.005,gy+.045,.03),major_radius=.025,minor_radius=.003)
    guard=bpy.context.object;guard.name='Prop trigger guard';guard.scale=(1.2,1,1);guard.data.materials.append(dark);parts.append(guard)
    for i in range(7): parts.append(box('Slide serration',(gx-.084+i*.006,gy-.021,.065),(.002,.0015,.025),steel,0))
    objects=[{'id':'truth-handgun','class':'Handgun','category':'Weapons','parts':parts}]
    # Knife has a tapered blade instead of the old rectangular block.
    kx,ky=.48,-.93
    handle=box('Blue kitchen knife handle',(kx-.10,ky,.023),(.125,.032,.025),blue,.012)
    blade=prism('Tapered kitchen blade',[(kx-.04,ky-.017),(kx+.155,ky-.012),(kx+.193,ky+.001),(kx+.09,ky+.027),(kx-.04,ky+.025)],.013,.0025,steel)
    parts=[handle,blade]
    for x in (kx-.135,kx-.085): parts.append(rod('Handle rivet',(x,ky,.035),(x,ky,.037),.003,steel))
    objects.append({'id':'truth-knife','class':'Knife','category':'Weapons','parts':parts})
    hx,hy=.02,-.25
    parts=[rod('Hammer wooden handle',(hx,hy-.20,.022),(hx,hy+.13,.027),.017,walnut),
           rod('Hammer striking head',(hx-.065,hy+.14,.04),(hx+.012,hy+.14,.04),.023,steel)]
    for offset in (-.012,.012):
        parts.append(prism('Hammer curved claw',[(hx+.005,hy+.14+offset),(hx+.08,hy+.17+offset),(hx+.087,hy+.159+offset),(hx+.015,hy+.13+offset)],.027,.012,steel))
    objects.append({'id':'truth-hammer','class':'Hammer','category':'Weapons','parts':parts})
    sx,sy=.88,-1.2
    shape=[]
    for i in range(48):
        angle=i*math.tau/48; radius=random.uniform(.065,.10)
        shape.append((sx+math.cos(angle)*radius,sy+math.sin(angle)*radius*.70))
    parts=[prism('Simulated blood stain',shape,.0007,.0004,blood)]
    for i in range(19):
        parts.append(ellipsoid('Simulated stain drop',(sx+random.uniform(-.17,.17),sy+random.uniform(-.13,.13),.001),(.002+random.random()*.004,.003+random.random()*.003,.0006),blood))
    objects.append({'id':'truth-stain','class':'Synthetic stain','category':'Blood evidence','parts':parts})
    for item,asset,pos,length,angle in zip(objects[:3],('service_pistol','fish_knife','cross_pein_hammer'),((gx,gy,.002),(kx,ky,.002),(hx,hy,.002)),(.24,.31,.36),(.4,-.3,.5)):
        for ob in item['parts']: bpy.data.objects.remove(ob,do_unlink=True)
        item['parts']=evidence_asset(asset,pos,length,angle)
    scene.world.use_nodes=True
    scene.world.node_tree.nodes['Background'].inputs['Color'].default_value=(.72,.80,1,1)
    scene.world.node_tree.nodes['Background'].inputs['Strength'].default_value=.35
    for pos,energy,size,target in [((0,3.5,2.0),650,3,(0,0,.3)),((0,-2.4,2.65),420,4,(0,0,0))]:
        bpy.ops.object.light_add(type='AREA',location=pos)
        light=bpy.context.object;light.data.energy=energy;light.data.shape='DISK';light.data.size=size
        light.rotation_euler=(Vector(target)-light.location).to_track_quat('-Z','Y').to_euler()
    bpy.context.view_layer.update()
    truth={'provenance':'synthetic_ground_truth','notice':'Authored synthetic recreation inspired by an AI concept. Not a real room, detector result or recovered geometry.',
           'intrinsics':{'model':'PINHOLE','width':1440,'height':1080,'fx':1120,'fy':1120,'cx':720,'cy':540},'objects':[],'cameras':[]}
    for item in objects:
        corners=[ob.matrix_world@Vector(c) for ob in item.pop('parts') for c in ob.bound_box]
        item.update(position=point(sum(corners,Vector())/len(corners)),source='synthetic_ground_truth')
        truth['objects'].append(item)
    # Two closed loops: 32 room views plus 24 closer evidence views, all static.
    for ring,count,radius,height,target in [(0,32,2.6,1.65,(0,-.30,.15)),(1,24,1.65,1.40,(0,-.65,.04))]:
        for i in range(count):
            a=-math.pi/2+i*math.tau/count
            pos=(min(radius,1.35)*math.cos(a),radius*math.sin(a),height)
            bpy.ops.object.camera_add(location=pos)
            cam=bpy.context.object;cam.name=f'photo-{len(truth["cameras"])+1:03}'
            cam.data.lens=28;cam.data.sensor_width=36;cam.data.sensor_fit='HORIZONTAL';cam.data.clip_start=.01
            cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler()
            bpy.context.view_layer.update()
            quat=cam.matrix_world.to_quaternion()
            truth['cameras'].append({'id':cam.name,'name':cam.name+'.png','position':point(cam.location),'forward':point(quat@Vector((0,0,-1))),'up':point(quat@Vector((0,1,0)))})
    scene.camera=bpy.data.objects['photo-001']
    (root/'truth.json').write_text(json.dumps(truth,indent=2))
    bpy.ops.wm.save_as_mainfile(filepath=str(root/'source-scene.blend'))
    bpy.ops.export_scene.gltf(filepath=str(root/'authored-reference.glb'),export_format='GLB',export_cameras=False,export_lights=False)
else:
    if not (root/'truth.json').is_file(): raise RuntimeError('Missing authored scene manifest')
    scene=configure()
    truth=json.loads((root/'truth.json').read_text())

views=truth['cameras'][:1] if args.preview else truth['cameras']
for view in views:
    path=root/'photos'/view['name']
    if path.exists(): continue
    scene.camera=bpy.data.objects[view['id']]
    scene.render.filepath=str(path)
    bpy.ops.render.render(write_still=True)
    print('RENDERED',view['name'],flush=True)
print('Synthetic room complete; rendered',len(list((root/'photos').glob('*.png'))),'of',len(truth['cameras']),flush=True)
