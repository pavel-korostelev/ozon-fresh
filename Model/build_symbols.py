"""Build the eight original reel emojis with Cycles. No system emoji font required."""
import argparse
import math
import random
import sys
from math import cos, pi, radians, sin, sqrt
from pathlib import Path

import bpy
import numpy as np
import OpenImageIO as oiio
from mathutils import Matrix, Vector

root = Path(__file__).resolve().parents[1]
output = root / '.work/symbols'
output.mkdir(exist_ok=True, parents=True)
parser = argparse.ArgumentParser()
parser.add_argument('--samples', type=int, default=48)
parser.add_argument('--only', nargs='+', default=[])
args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = 'CYCLES'
scene.cycles.max_bounces = 5
scene.cycles.use_denoising = True
scene.render.resolution_x = scene.render.resolution_y = 384
scene.render.resolution_percentage = 100
scene.render.film_transparent = True
scene.render.image_settings.file_format = 'PNG'
scene.render.image_settings.color_mode = 'RGBA'
scene.view_settings.view_transform = 'Khronos PBR Neutral'
scene.world = bpy.data.worlds.new('Studio')
scene.world.node_tree.nodes['Background'].inputs[0].default_value = (.55, .61, .75, 1)
scene.world.node_tree.nodes['Background'].inputs[1].default_value = .45
camera = bpy.data.objects.new('Emoji camera', bpy.data.cameras.new('Ortho'))
scene.collection.objects.link(camera)
camera.data.type = 'ORTHO'
camera.data.ortho_scale = 2.22
scene.camera = camera


def look(obj, pos):
    obj.location = pos
    obj.rotation_euler = (-Vector(pos)).to_track_quat('-Z', 'Y').to_euler()


for name, pos, power, size, tint in (
        ('Key', (-3, -4, 4), 430, 3.4, (1, .93, .78)),
        ('Fill', (3, -3, 1), 105, 4, (.76, .88, 1)),
        ('Rim', (2, 1.7, 3), 320, 2.5, (1, .86, .59)),
        ('Stripe', (-3.4, .8, 1), 110, 1.35, (1, 1, 1))):
    light = bpy.data.objects.new(name, bpy.data.lights.new(name, 'AREA'))
    light.data.energy, light.data.size, light.data.color = power, size, tint
    light.data.shape = 'DISK'
    scene.collection.objects.link(light)
    look(light, pos)


def paint(hex_color, gloss=.32, metal=0, wax=0):
    if hex_color in bpy.data.materials:
        return bpy.data.materials[hex_color]
    color = tuple((b / 255) ** 2.2 for b in bytes.fromhex(hex_color)) + (1,)
    mat = bpy.data.materials.new(hex_color)
    mat.diffuse_color = color
    shader = mat.node_tree.nodes['Principled BSDF']
    for name, value in [('Base Color', color), ('Roughness', gloss), ('Metallic', metal),
                        ('Coat Weight', .28), ('Coat Roughness', .19), ('Subsurface Weight', wax),
                        ('Subsurface Scale', .11)]:
        shader.inputs[name].default_value = value
    return mat


def finish(ob, material, smooth=True):
    ob.data.materials.append(material)
    if smooth:
        for face in ob.data.polygons:
            face.use_smooth = True
    return ob


def berry(pos, size, material, detail=32):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=detail, ring_count=detail // 2, location=pos)
    ob = bpy.context.object
    ob.scale = (size,) * 3 if isinstance(size, (float, int)) else size
    return finish(ob, material)


def fruit(name, rings, material):
    # Each cross-section is (height, radius, horizontal bend[, depth multiplier]).
    verts, faces = [], []
    n = 48
    for i, (z, r, x, *ys) in enumerate(rings):
        for j in range(n):
            t = j * 2 * pi / n
            verts.append((x + r * cos(t), r * sin(t) * (ys[0] if ys else 1), z))
            if i:
                a, b = (i - 1) * n + j, (i - 1) * n + (j + 1) % n
                faces.append((a, b, b + n, a + n))
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    ob = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(ob)
    ob.modifiers.new('Soft profile', 'SUBSURF').render_levels = 2
    return finish(ob, material)


def stem(points, radius, material, taper=.6):
    data = bpy.data.curves.new('Stem', type='CURVE')
    data.dimensions = '3D'
    data.bevel_depth, data.bevel_resolution = radius, 4
    data.use_fill_caps = True
    path = data.splines.new('BEZIER')
    path.bezier_points.add(len(points) - 1)
    for i, (p, co) in enumerate(zip(path.bezier_points, points)):
        p.co = co
        p.handle_left_type = p.handle_right_type = 'AUTO'
        p.radius = 1 - (1 - taper) * i / (len(points) - 1)
    ob = bpy.data.objects.new('Stem', data)
    scene.collection.objects.link(ob)
    return finish(ob, material, False)


def leaf(start, end, half, color='52B80C', arch=.08):
    start, end = Vector(start), Vector(end)
    mid = (start + end) * .5
    length = (end - start).length
    ob = berry(mid, (half, half * .45, length * .52), paint(color))
    direction = math.atan2(end.x - start.x, end.z - start.z)
    ob.rotation_euler.y = direction
    for v in ob.data.vertices:
        v.co.x *= 1 - .7 * v.co.z ** 2
        v.co.y += abs(v.co.x) * .52
    front = Vector((0, -half * .45, arch))
    stem([start.lerp(end, .05), mid + front, end.lerp(start, .09)], half * .07, paint('ACC91F'), .06)


def tilt(degrees):
    turn = Matrix.Rotation(radians(degrees), 4, 'Y')
    bpy.context.view_layer.update()
    for ob in tuple(scene.objects):
        if ob.type in ('CURVE', 'MESH'):
            ob.matrix_world = turn @ ob.matrix_world


def cylinder(r, z, h, material, rounding=.018):
    bpy.ops.mesh.primitive_cylinder_add(vertices=96, radius=r, depth=h, location=(0, 0, z))
    ob = bpy.context.object
    bevel = ob.modifiers.new('Rolled edge', 'BEVEL')
    bevel.width, bevel.segments = rounding, 5
    ob.modifiers.new('Normals', 'WEIGHTED_NORMAL')
    return finish(ob, material)


def caviar():
    look(camera, (0, -10, 3.8))
    gold = paint('FFBD42', .23, .68)
    label = paint('00644B', .31, .15)
    cylinder(.913, -.17, .61, label, .06)
    for z in (-.465, .115):
        cylinder(.945, z, .083, gold, .032)
    for z in (-.373, .038):
        cylinder(.92, z, .016, gold, .006)
    # A short raised inscription follows the curve of the tin.
    cream = paint('FFEB94', .31, .12)
    font = bpy.data.fonts.load(str(root / 'OzonFresh/Fonts/Onest.ttf'))
    for i, char in enumerate('ИКРА'):
        text = bpy.data.curves.new(char, type='FONT')
        text.font, text.body = font, char
        text.align_x = text.align_y = 'CENTER'
        text.size, text.offset, text.extrude = .426, .013, .004
        ob = bpy.data.objects.new(char, text)
        scene.collection.objects.link(ob)
        theta = (i - 1.5) * .38
        ob.location = (.914 * sin(theta), -.914 * cos(theta), -.168)
        ob.rotation_euler = (pi / 2, 0, theta)
        finish(ob, cream, False)
    for theta in (-.93, .93):
        berry((.917 * sin(theta), -.917 * cos(theta), -.17), .058, gold)
    # Offset layers of salmon roe, with warm translucent edges and irregular highlights.
    rng = random.Random(31)
    palette = [paint(c, .16, .075, .21) for c in ['D92B02', 'FC4200', 'DB1700', 'F95600']]
    berry((0, 0, .12), (.88, .88, .35), paint('CE2600'))
    for j, (radius, count, z) in enumerate([(.782, 19, .211), (.616, 16, .366),
                                              (.422, 11, .479), (.237, 6, .56), (0, 1, .632)]):
        for i in range(count):
            t = i * 2 * pi / count + j * .22
            pos = (radius * cos(t), radius * sin(t), z + rng.uniform(-.03, .035))
            berry(pos, rng.uniform(.116, .144), rng.choice(palette), 24)


def cherries():
    for x, y, z in ((-.41, .11, -.22), (.358, -.1, -.405)):
        cherry = berry((x, y, z), (.524, .494, .493), paint('DC0026', .22, wax=.09))
        for v in cherry.data.vertices:
            if v.co.z > .65:
                v.co.z -= .23 * ((v.co.z - .65) / .35) ** 3
        stem([(x, y, z + .3), (x * .75 + .099, y, .448), (.145, -.055, .84)], .045, paint('608205'))
    leaf((.138, -.052, .823), (-.762, -.137, .554), .211)
    leaf((.13, -.053, .82), (.863, -.128, .548), .173, '78BC00')


def lemon():
    fruit('Lemon', [(-.91, 0, 0), (-.887, .123, 0), (-.788, .171, 0), (-.745, .3, 0),
                    (-.484, .535, 0), (-.124, .647, 0), (.258, .629, 0), (.571, .487, 0),
                    (.712, .263, 0), (.746, .106, 0), (.794, .08, 0), (.789, 0, 0)], paint('FFBD00', .36, wax=.11))
    leaf((.04, -.13, .776), (-.833, -.34, .335), .23)
    tilt(56)


def carrot():
    fruit('Carrot', [(-1.13, .004, 0), (-1.1, .067, 0), (-.67, .186, -.055), (-.126, .336, -.041),
                     (.28, .393, 0), (.488, .279, 0), (.507, 0, 0)], paint('FF6403', .34, wax=.12))
    for i, (z, r) in enumerate([(.264, .36), (.038, .343), (-.263, .298), (-.536, .21)]):
        side = (-1) ** i
        stem([(-.04 + r * side * sin(a), -r * cos(a), z - a * .044) for a in (.16, .52, .99)],
             .016, paint('B93D02'))
    for x in (-.367, 0, .39):
        leaf((0, -.01, .364), (x, -.07, 1.087 - abs(x) * .55), .143, '48B413' if x else '86CE08')
    tilt(44)


def eggplant():
    fruit('Aubergine', [(-.928, 0, .08), (-.907, .23, .08), (-.733, .429, .074),
                        (-.442, .508, .024), (-.188, .47, -.089), (.137, .331, -.142),
                        (.387, .271, -.102), (.658, .244, 0), (.692, 0, 0)], paint('6923A6', .21))
    berry((0, 0, .632), (.278, .269, .139), paint('509514'))
    for x in (-.235, .074, .276):
        leaf((.018, -.13, .717), (x, -.292, .369 + abs(x) * .55), .111, '6BA811', 0)
    stem([(0, 0, .69), (.081, 0, .847), (.211, 0, .938)], .102, paint('539705'))
    tilt(39)


def pear():
    fruit('Pear', [(-.881, 0, 0), (-.89, .36, 0), (-.68, .625, 0), (-.355, .703, 0),
                   (-.066, .65, 0), (.277, .433, .052), (.61, .319, .06),
                   (.736, .216, .082), (.74, 0, .08)], paint('A3D10F', .34, wax=.14))
    stem([(.08, 0, .68), (.14, 0, .914), (.251, 0, 1.007)], .052, paint('59300C'))
    leaf((.095, -.054, .817), (-.609, -.159, .603), .172, '297D0D')
    tilt(12)


def strawberry():
    red, yellow = paint('ED0B24', .26, wax=.106), paint('FFF092')
    ob = berry((0, 0, -.117), (.766, .698, .85), red, 64)
    for v in ob.data.vertices:
        v.co.x *= 1 + .42 * v.co.z
        v.co.y *= 1 + .42 * v.co.z
    for i in range(6):
        h = .604 - i * .257
        r = sqrt(1 - h * h) * (1 + .42 * h)
        for j in range(6):
            a = (j - 2.75 + i % 2 * .5) * .468
            berry((r * .762 * sin(a), -r * .7 * cos(a), h * .85 - .117), (.031, .024, .05), yellow, 16)
    for x in (-.74, -.32, .08, .448, .731):
        leaf((0, -.195, .791), (x, -.547, .383 + abs(x) * .35), .154, '48A710', 0)
    stem([(0, -.19, .686), (-.05, -.17, .811), (.04, -.18, .975)], .068, paint('517D00'))
    tilt(22)


def avocado():
    for y, scale, color in [(0, 1, '316D13'), (-.055, .916, '9BD92A'), (-.092, .812, 'F8E875')]:
        ob = berry((0, y, .014), (.654 * scale, .135, .99 * scale), paint(color))
        for v in ob.data.vertices:
            v.co.x *= 1 - .367 * v.co.z
    berry((0, -.205, -.224), (.371, .263, .37), paint('9A4311', .32))
    tilt(27)


# The carrot immediately precedes the winning tin on the final reel.
symbols = [caviar, lemon, avocado, cherries, eggplant, pear, strawberry, carrot]
for build in symbols:
    if args.only and build.__name__ not in args.only:
        continue
    for item in list(scene.objects):
        if item.type not in ('LIGHT', 'CAMERA'):
            bpy.data.objects.remove(item, do_unlink=True)
    look(camera, (0, -10, 1.4))
    build()
    # Extra samples resolve the tiny glossy beads and gold lettering.
    scene.cycles.samples = args.samples * (2 if build == caviar else 1)
    scene.render.filepath = str(output / (build.__name__ + '.png'))
    bpy.ops.render.render(write_still=True)

# Winding order starts with caviar at the front of each drum. Store on ivory paper.
if all((output / (f.__name__ + '.png')).exists() for f in symbols):
    strip = []
    for f in symbols:
        rgba = oiio.ImageBuf(str(output / (f.__name__ + '.png'))).get_pixels(oiio.FLOAT)
        paper = np.array([1, .985, .95]) * (1 - rgba[:, :, 3:])
        strip.append(np.clip(rgba[:, :, :3] + paper, 0, 1))
    # Positive rotation on X reveals rows from bottom to top.
    atlas = oiio.ImageBuf(np.uint8(np.vstack(strip[:1] + strip[:0:-1]) * 255))
    assert atlas.write(str(output / 'Reel.png')), atlas.geterror()
