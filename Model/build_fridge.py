"""Blender 5.x. Run in a separate background process, see README.md."""
import bpy
import math
import sys
from math import cos, sin, pi, radians
from mathutils import Vector
from pathlib import Path
import argparse

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / 'Model'))
import jackpot
import butter
import ikorsk

parser = argparse.ArgumentParser()
parser.add_argument('--frames', nargs='+', type=int, default=[])
parser.add_argument('--samples', type=int, default=32)
parser.add_argument('--save', action='store_true')
args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = 'CYCLES'
scene.render.film_transparent = True
scene.render.resolution_x, scene.render.resolution_y = 690, 468
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'
scene.render.image_settings.color_mode = 'RGBA'
scene.render.image_settings.color_depth = '8'
scene.render.image_settings.compression = 55
scene.render.use_stamp_filename = False
scene.render.fps = 60
scene.render.use_persistent_data = True
scene.cycles.samples = args.samples
scene.cycles.use_denoising = True
scene.cycles.max_bounces = 6
scene.cycles.diffuse_bounces = 3
scene.cycles.sample_clamp_indirect = 3.5
scene.view_settings.view_transform = 'Khronos PBR Neutral'
scene.view_settings.look = 'None'
scene.world = bpy.data.worlds.new('Blue fill')
sky = scene.world.node_tree.nodes.get('Background')
sky.inputs[0].default_value = (.67,.78,1,1)
sky.inputs[1].default_value = .44

def srgb(hexstr):
    def channel(c):
        c = int(c, 16)/255
        return ((c+.055)/1.055)**2.4 if c>.04045 else c/12.92
    return tuple(channel(hexstr[i:i+2]) for i in (0,2,4)) + (1,)

def surface(name, color, rough=.38, metal=0, coat=0, glow=0):
    m = bpy.data.materials.new(name)
    m.diffuse_color = srgb(color)
    bsdf = m.node_tree.nodes.get('Principled BSDF')
    for key, val in [('Base Color',srgb(color)), ('Metallic', metal), ('Roughness',rough),
                     ('Coat Weight',coat), ('Coat Roughness',.24),
                     ('Emission Color',srgb(color)), ('Emission Strength',glow)]:
        bsdf.inputs[key].default_value = val
    return m

mint = surface('Lagoon • enamel','0CC9C0',.46,.045,.013)
door_paint = surface('Lagoon • door lacquer','1CA3A1',.39,.09,.16)
feet = surface('Rubber • pads','398586')
grooves = surface('Vents • recess','247B7D')
rim = surface('Porcelain • seal','F9F9FD',.32)
liner = surface('Porcelain • cavity','B9CFDF',.36,glow=.023)
shelf = surface('Wire • white powder coat','E6F3FF',.27,.10,glow=.053)
steel = surface('Chrome • cool lilac','CBC8DB',.425,.53,.12)
dark = surface('Dark gasket','2F5261',.47,.02)
trim = surface('Brushed aluminium','B6B8C9',.28,.48)
drawer = surface('Frosted acrylic','ECEBE8',.43,glow=.14)
rose = surface('Fresh • raspberry','F8A5C6',.39,glow=.17)
lamp = surface('Lamp diffuser','FFF1E5',.25,glow=2.5)

for enamel in (mint,door_paint):
    enamel.node_tree.nodes.get('Principled BSDF').inputs['Specular IOR Level'].default_value=.135

def collection(name):
    c = bpy.data.collections.new(name)
    scene.collection.children.link(c)
    return c

body = collection('01   Cabinet')
inside = collection('02   Shelves and drawer')
moving = collection('03   Door assembly')
studio = collection('04   Studio')
def place(obj, group, material=None):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    group.objects.link(obj)
    if material is not None:
        obj.data.materials.append(material)
    return obj

def bevel(obj, radius, steps=5):
    m = obj.modifiers.new('Rounded edges','BEVEL')
    m.width = radius
    m.segments = steps
    m.harden_normals = True
    n = obj.modifiers.new('Face normals','WEIGHTED_NORMAL')
    n.keep_sharp = True
    return obj

def box(name, pos, size, radius, mat, group=inside):
    bpy.ops.mesh.primitive_cube_add(size=1,location=pos)
    ob = bpy.context.object
    ob.name = name
    ob.dimensions = size
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    place(ob,group,mat)
    return bevel(ob,radius,7)

def cylinder(name, pos, rad, length, mat, group=inside, rot=(0,0,0), rounding=.005):
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=rad, depth=length, location=pos, rotation=rot)
    ob = bpy.context.object
    ob.name = name
    place(ob,group,mat)
    return bevel(ob,rounding,3)

def oval(name, pos, scale, mat, group=inside, roll=0):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=36, ring_count=20, radius=1,location=pos)
    ob = bpy.context.object
    ob.name = name
    ob.scale = scale
    ob.rotation_euler.y = roll
    for f in ob.data.polygons:
        f.use_smooth = True
    return place(ob,group,mat)

# The profiles follow the outside of the shell from back to front,
# then turn inward and run along the cream liner to the back wall.
def ring(x,z,r,depth):
    out = []
    for quadrant,(u,v) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
        for i in range(17):
            t = pi/2 * (quadrant + i/16)
            cx,sz = cos(t),sin(t)
            out.append((u*(x-r)+math.copysign(abs(cx)**.97,cx)*r,
                        depth, v*(z-r)+math.copysign(abs(sz)**.97,sz)*r))
    return out

def loft(name,profiles,mats,group,center=(0,0,1.12)):
    vertices,faces,colors = [],[],[]
    for i,(d,x,z,r,m) in enumerate(profiles):
        pts=ring(x,z,min(.91*x, r * (1.44 if group == moving else 1.06)),d)
        n=len(pts)
        vertices.extend(pts)
        if i==0:
            faces.append(tuple(reversed(range(n))))
            colors.append(m)
        else:
            for j in range(n):
                a=(i-1)*n+j
                b=(i-1)*n+(j+1)%n
                faces.append((a,b,b+n,a+n))
                colors.append(m)
    faces.append(tuple(range(len(vertices)-n,len(vertices))))
    colors.append(profiles[-1][-1])
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(vertices,[],faces)
    for mat in mats: mesh.materials.append(mat)
    for idx,f in enumerate(mesh.polygons):
        f.material_index=colors[idx]
        f.use_smooth=idx not in (0,len(faces)-1)
    mesh.update()
    ob=bpy.data.objects.new(name,mesh)
    ob.location=center
    group.objects.link(ob)
    return ob

shell = loft('Soft corner shell + recessed liner',[
    (.586,.487,.846,.185,0),(.575,.538,.895,.202,0),(.548,.590,.943,.230,0),
    (.494,.646,.995,.243,0),(.422,.688,1.030,.246,0),(.330,.699,1.044,.246,0),
    (.10,.703,1.048,.241,0),(-.275,.703,1.048,.241,0),(-.408,.701,1.046,.236,0),
    (-.478,.691,1.037,.219,0),(-.523,.674,1.022,.210,0),(-.548,.651,.998,.187,0),
    (-.563,.625,.969,.168,0),(-.567,.610,.951,.159,0),(-.566,.603,.945,.155,1),
    (-.578,.600,.941,.154,2),(-.586,.592,.933,.147,2),(-.588,.572,.911,.140,2),
    (-.585,.558,.897,.135,2),(-.576,.550,.889,.127,2),(-.562,.546,.886,.125,3),
    (-.508,.544,.884,.123,3),(.278,.544,.884,.123,3),(.330,.540,.877,.120,3),
    (.380,.514,.853,.112,3),(.407,.47,.810,.092,3),(.418,.407,.754,.083,3)
], [mint, dark, rim, liner],body)

# Height and remaining liner brightness under each rack, bottom to top.
shelf_levels = ((.711, .75), (1.022, .64))

def shade_liner():
    # Soft shadows on the walls seen through the wires. Keep them in cabinet
    # space so they follow the fridge and stay independent of the door angle.
    tree = liner.node_tree
    bsdf = tree.nodes.get('Principled BSDF')
    def node(kind, x):
        n = tree.nodes.new(kind)
        n.location = (bsdf.location.x + x, bsdf.location.y)
        return n

    coords = node('ShaderNodeTexCoord', -1030)
    coords.object = shell
    xyz = node('ShaderNodeSeparateXYZ', -820)
    height = node('ShaderNodeMapRange', -620)
    height.label = 'Cabinet height'
    span = 2.2
    height.inputs['From Min'].default_value = -shell.location.z
    height.inputs['From Max'].default_value = span - shell.location.z
    shade = node('ShaderNodeValToRGB', -370)
    shade.label = 'Soft shadows below the wire shelves'
    shade.width = 315
    ramp = shade.color_ramp
    ramp.interpolation = 'EASE'
    for stop in ramp.elements:
        stop.color = liner.diffuse_color
    for z, factor in shelf_levels:
        for offset, strength in ((-.235, 1), (-.116, factor), (-.034, factor), (.065, 1)):
            stop = ramp.elements.new((z + offset) / span)
            stop.color = tuple(c * strength for c in liner.diffuse_color[:3]) + (1,)
    tree.links.new(coords.outputs['Object'], xyz.inputs[0])
    tree.links.new(xyz.outputs['Z'], height.inputs['Value'])
    tree.links.new(height.outputs['Result'], shade.inputs['Fac'])
    for channel in ('Base Color', 'Emission Color'):
        tree.links.new(shade.outputs['Color'], bsdf.inputs[channel])

shade_liner()

for x in (-.43,.43):
    for y in (-.298,.298):
        cylinder('Anti-slip pad',(x,y,.079),.065,.123,feet,body,rounding=.023)
for j in range(3):
    z = .417+j*.091
    box('Air vent',(-.704,.017,z),(.010,.283,.011),.005,grooves,body)
    box('Rolled louver',(-.708,.017,z+.013),(.014,.291,.016),.012,mint,body)
for level,(z,_) in enumerate(shelf_levels,start=1):
    for x in [-.525,.525]:
        box('Shelf support',(x,-.032,z-.026),(.05,.813,.044),.019,liner)
    for j in range(-5,6):
        cylinder('Shelf %d • wire'%level,(j*.093,-.027,z),.011,.810,shelf,rot=(pi/2,0,0))
    for y in [-.430,.376]:
        box('Shelf %d • rail'%level,(0,y,z-.004),(1.065,.033,.031),.014,shelf)
box('Crisper bin',(0,-.007,.443),(.997,.730,.365),.062,drawer)
box('Crisper front',(0,-.398,.439),(1.025,.057,.398),.028,drawer)
for x in [-.339,.339]:
    box('Crisper lip',(x,-.402,.644),(.349,.060,.041),.020,rim)
box('Crisper pull',(0,-.416,.610),(.351,.024,.035),.012,rim)
fruit = oval('Fresh • fruit',(-.310,-.434,.410),(.174,.016,.136),rose,roll=.015)
for vertex in fruit.data.vertices:
    x,y,z = vertex.co
    if x < 0 and z < 0:
        vertex.co.x = -abs(x)**.69
        vertex.co.z = -abs(z)**.69
oval('Fresh • leaf',(-.283,-.433,.606),(.035,.014,.083),rose,roll=-.77)
box('LED strip',(0,-.189,1.989),(.63,.159,.024),.012,lamp)

# Rotation at the outer right corner keeps the door and the shelves clear.
pivot = bpy.data.objects.new('HINGE  •  animate Z',None)
moving.objects.link(pivot)
pivot.location=(.613,-.604,1.12)
pivot.empty_display_type='ARROWS'
pivot.empty_display_size=.23
bpy.context.view_layer.update()
loft('Door • seal, bright trim and domed turquoise front',[
    (-.589,.532,.874,.117,0),(-.593,.568,.918,.140,0),(-.597,.602,.952,.176,0),
    (-.608,.620,.975,.189,0),(-.627,.63,.984,.203,0),(-.657,.631,.985,.203,0),
    (-.669,.627,.98,.202,0),(-.674,.625,.979,.199,1),(-.688,.625,.979,.199,1),
    (-.695,.618,.972,.197,1),(-.700,.606,.964,.191,2),(-.704,.609,.967,.195,3),
    (-.713,.615,.973,.199,3),(-.730,.613,.97,.198,3),(-.757,.598,.960,.192,3),
    (-.781,.567,.931,.175,3),(-.802,.522,.893,.161,3),(-.819,.448,.805,.149,3),
    (-.833,.309,.638,.121,3),(-.838,.135,.417,.090,3)
],[rim,trim,dark,door_paint],moving,center=(0,0,1.117)).scale.z=1.011
for z in (.506,1.168,1.762):
    box('Door rack • base',(.03,-.535,z),(.823,.111,.042),.02,rim,moving)
    for x in (-.366,.427):
        box('Door rack • return',(x,-.536,z+.059),(.042,.110,.147),.02,rim,moving)
    box('Door rack • guard',(.031,-.475,z+.049),(.832,.040,.133),.019,drawer,moving)
box('Handle • mount',(-.268,-.840,1.509),(.314,.098,.120),.048,dark,moving)
box('Handle • chrome',(-.268,-.909,1.511),(.357,.131,.116),.058,steel,moving)
for obj in list(moving.objects):
    if obj != pivot:
        obj.parent = pivot
        obj.matrix_parent_inverse = pivot.matrix_world.inverted()

def point_at(obj, point):
    obj.rotation_euler = (Vector(point)-obj.location).to_track_quat('-Z','Y').to_euler()
def light(name,pos,target,power,diameter,color):
    data=bpy.data.lights.new(name,'AREA')
    data.energy, data.shape, data.size, data.color = power, 'DISK',diameter,color
    ob=bpy.data.objects.new(name,data)
    ob.location=pos
    point_at(ob,target)
    studio.objects.link(ob)
    return ob

light('Softbox • left',(-4.1,-1.5,3.47),(0,0,1),237,4.48,(.93,1,1))
light('Softbox • top',(.22,.96,4.4),(0,0,.9),61,4.15,(.81,.95,1))
light('Bounce card',(.7,-4.8,2.35),(0,0,1),108,4,(1,.86,.90))
base = shelf_levels[1][0] + .011
jackpot.build(scene, base, collection, surface, place, bevel, box, cylinder, oval, light)
serving = collection('09   Buttered bread and prize')
contact = butter.build(serving, shelf_levels[0][0]+.011, surface)
ikorsk.payout(serving, base, contact, surface, oval)
ikorsk.lighting(light, sky, lamp, liner, base)
camera = bpy.data.objects.new('Product • telephoto',bpy.data.cameras.new('Fridge lens'))
studio.objects.link(camera)
camera.data.type='PERSP'
camera.data.lens=239.0
yaw, tilt = radians(25),radians(10.6)
center = Vector((.076*cos(yaw),-.076*sin(yaw),1.067))
camera.location=center + Vector((-sin(yaw)*cos(tilt),-cos(yaw)*cos(tilt),sin(tilt)))*29.58
point_at(camera,center)
scene.camera = camera
scene.frame_start,scene.frame_end = 1,340
for frame,angle in [(1,0),(28,40.5),(73,108)]:
    pivot.rotation_euler.z=radians(angle)
    pivot.keyframe_insert(data_path='rotation_euler',index=2,frame=frame)
    scene.timeline_markers.new({1:'Closed',28:'Cart reference',73:'Open'}[frame],frame=frame)
for layer in pivot.animation_data.action.layers:
    for strip in layer.strips:
        for bag in strip.channelbags:
            for curve in bag.fcurves:
                for key in curve.keyframe_points:
                    key.interpolation='LINEAR'

# Sweep from the original cart pose to the middle shelf while opening the door.
camera.data.sensor_fit = 'HORIZONTAL'
for i in range(46):
    t = i / 45
    # Ease the orbit to a stop one frame before the lens finishes its push.
    # This aligns the last camera plate with the live drum windows.
    u = max(0, min(1, (i - 35) / 9))
    travel = min(1, (i + u*u*(1 + 11*(1-u))) / 45)
    distance = 29.58 * (jackpot.FOCUS_DISTANCE / 29.58) ** travel
    framing = 29.58 * 36 / 239
    width = framing * (1.20 / framing) ** t
    target = center.lerp(Vector((0, jackpot.REEL_FRONT, base + jackpot.PAYLINE)), travel)
    a, b = yaw * (1-travel), tilt * (1-travel)
    camera.location = target + Vector((-sin(a)*cos(b), -cos(a)*cos(b), sin(b))) * distance
    point_at(camera, target)
    camera.data.lens = 36 * distance / width
    camera.keyframe_insert(data_path='location', frame=i+28)
    camera.keyframe_insert(data_path='rotation_euler', frame=i+28)
    camera.data.keyframe_insert(data_path='lens', frame=i+28)
for key, label in zip(jackpot.STOP_FRAMES, ['First tin', 'Second tin', 'Jackpot!']):
    scene.timeline_markers.new(label, frame=key)
scene.timeline_markers.new('Pull', frame=85)
scene.timeline_markers.new('Carrot pause', frame=181)
scene.timeline_markers.new('Payout', frame=247)
scene.timeline_markers.new('On the butter', frame=276)
scene.timeline_markers.new('Settled', frame=304)
scene.render.resolution_x, scene.render.resolution_y = 840, 1560
scene.frame_set(73)
bpy.ops.object.select_all(action='DESELECT')
machine = scene.objects['JACKPOT  •  move machine']
machine.select_set(True)
bpy.context.view_layer.objects.active = machine
for area in bpy.context.screen.areas:
    if area.type=='VIEW_3D':
        area.spaces.active.region_3d.view_perspective = 'CAMERA'
        area.spaces.active.overlay.show_overlays=False
        area.spaces.active.region_3d.view_camera_zoom = 14
        area.spaces.active.shading.color_type='TEXTURE'
bpy.context.preferences.filepaths.save_version=0
scene.render.filepath='//../.work/renders/fridge'
if args.save:
    bpy.ops.wm.save_as_mainfile(filepath=str(root/'Model/FreshFridge.blend'),compress=True)
output = root/'.work/renders'
output.mkdir(exist_ok=True,parents=True)
for frame in args.frames:
    scene.frame_set(frame)
    scene.render.filepath=str(output/f'preview{frame:03d}.png')
    bpy.ops.render.render(write_still=True)
