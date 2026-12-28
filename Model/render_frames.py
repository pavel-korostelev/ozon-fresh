"""Export the camera move, unprinted drums and lever poses from FreshFridge.blend."""
import argparse
import json
from math import atan2, cos, radians, sin
from pathlib import Path
import sys

import bpy
import numpy as np
import OpenImageIO as oiio

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / 'Model'))
from jackpot import FOCUS_WIDTH
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

parser = argparse.ArgumentParser()
parser.add_argument('--part', choices=['camera', 'focus', 'lever', 'prize', 'portrait', 'all'], default='all')
parser.add_argument('--steps', type=int, nargs='+', default=range(45))
parser.add_argument('--metal', action='store_true')
parser.add_argument('--studio-camera', action='store_true',
                    help='Keep the cart enamel around the studio-lit interior of Ikorsk.mp4.')
parser.add_argument('--output', type=Path)
args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
output = args.output.resolve() if args.output else root / ('Preview' if args.part == 'portrait' else 'OzonFresh/Fridge')
output.mkdir(exist_ok=True, parents=True)
work = root / '.work/bake'
work.mkdir(exist_ok=True, parents=True)

if args.studio_camera and args.part != 'camera':
    parser.error('--studio-camera requires --part camera')
if args.studio_camera:
    bpy.ops.wm.open_mainfile(filepath=str(root / 'Model/FreshFridge.blend'), use_scripts=False)
scene = bpy.context.scene
assert scene.frame_end >= 304 and scene.camera
if args.metal:
    prefs = bpy.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type = 'METAL'
    for device in prefs.get_devices_for_type('METAL'):
        device.use = device.type == 'METAL'
    scene.cycles.device = 'GPU'

render = scene.render
render.resolution_percentage = 100
render.use_persistent_data = True
render.film_transparent = True
render.image_settings.file_format = 'PNG'
render.image_settings.color_mode = 'RGBA'
render.image_settings.color_depth = '8'
scene.camera.data.sensor_fit = 'HORIZONTAL'
paper = bpy.data.materials['Printed paper • fruit and caviar']
atlas = next(n for n in paper.node_tree.nodes if n.type == 'TEX_IMAGE')


def shoot(filename, samples):
    active = bpy.context.scene
    active.cycles.samples = samples
    active.render.filepath = str(filename)
    bpy.ops.render.render(write_still=True)


def rgb(image):
    # OIIO returns premultiplied PNG pixels. After the cart has faded, the
    # opaque panel replaces transparency and we can use smaller JPEGs.
    rgba = image.get_pixels(oiio.FLOAT)
    panel = np.array([29, 32, 36], dtype=np.float32) / 255
    pixels = rgba[:, :, :3] + (1 - rgba[:, :, 3:]) * panel
    return np.uint8(np.clip(pixels * 255 + .5, 0, 255))


def save_jpeg(filename, pixels, quality):
    buf = oiio.ImageBuf(np.ascontiguousarray(pixels))
    buf.specmod().attribute('CompressionQuality', quality)
    buf.specmod().attribute('jpeg:subsampling', '4:4:4')
    assert buf.write(str(filename)), buf.geterror()


def camera_pose(i):
    assert 0 <= i < 45
    camera_scene = bpy.context.scene
    camera_scene.frame_set(28 + i)
    render = camera_scene.render
    camera = camera_scene.camera.data
    t = i / 45
    # Keep the same physical height throughout. SwiftUI interpolates scale
    # and position between these poses, including on 120 Hz displays.
    start = 29.58 * 36 / 239
    width = min(start, FOCUS_WIDTH * (465 * 2.5 / 138) ** (1 - t))
    height = max(414, round(312 * (402 * 2.5 / 138) ** t))
    render.resolution_y = 3000 if args.studio_camera and i == 44 else min(height, 1760)
    render.resolution_x = round(render.resolution_y * width / (FOCUS_WIDTH * 2.5))
    camera.sensor_width = 36 * width / (start * (1.20 / start) ** t)
    if camera.dof.use_dof:
        # Track the product while pulling focus from the cart to the reels.
        distance = camera.lens * (start * (1.20 / start) ** t) / 36
        camera.dof.focus_distance = distance + .065


def camera_samples(i):
    if args.studio_camera and i == 44:
        return 32
    return 48 if i == 0 else 16 if i < 15 else 14


def exterior_weight(i):
    # As the door leaves the frame, ease the remaining rim into the reflection
    # in the movie. Keep the final close-up identical to the studio render.
    t = min(1, max(0, (i - 22) / 11))
    return 1 - t * t * (3 - 2 * t)


def cart_exterior():
    """Keep the original softboxes, paint and reflections on the outside only."""
    paint = {'Lagoon • enamel', 'Lagoon • door lacquer', 'Chrome • cool lilac',
             'Dark gasket', 'Brushed aluminium', 'Vents • recess', 'Rubber • pads'}
    # Hold out the interior on camera rays only. It still casts shadows and
    # appears in reflections, even while the door turns edge-on.
    for mat in bpy.data.materials:
        tree = mat.node_tree
        if mat.name in paint or tree is None:
            continue
        node = tree.get_output_node('CYCLES')
        if not node or not node.inputs['Surface'].is_linked:
            continue
        surface = node.inputs['Surface']
        blend = tree.nodes.new('ShaderNodeMixShader')
        tree.links.new(tree.nodes.new('ShaderNodeLightPath').outputs['Is Camera Ray'], blend.inputs[0])
        tree.links.new(surface.links[0].from_socket, blend.inputs[1])
        tree.links.new(tree.nodes.new('ShaderNodeHoldout').outputs[0], blend.inputs[2])
        tree.links.new(blend.outputs[0], surface)
    for i in args.steps:
        if exterior_weight(i):
            camera_pose(i)
            shoot(work / f'enamel{i:02d}.png', camera_samples(i))


def with_exterior(image, i):
    weight = exterior_weight(i)
    if not weight:
        return image
    shell = oiio.ImageBuf(str(work / f'enamel{i:02d}.png')).get_pixels(oiio.FLOAT)
    base = image.get_pixels(oiio.FLOAT)
    # Both passes are premultiplied and share the same silhouette.
    coverage = shell[:, :, 3:] / np.maximum(base[:, :, 3:], 1 / 255)
    base += weight * (shell - base * coverage.clip(0, 1))
    image.set_pixels(image.roi, base.clip(0, 1))
    return image


def camera_move():
    if args.studio_camera:
        from types import SimpleNamespace
        import render_stills
        cart_exterior()
        config = SimpleNamespace(width=1200, samples=24, final=False, metal=args.metal)
        r = render_stills.setup('Idle', config, with_confetti=False).render
        r.use_border = r.use_crop_to_border = False
        r.use_persistent_data = r.film_transparent = True
        r.image_settings.color_mode = 'RGBA'
    for i in args.steps:
        camera_pose(i)
        name = f'camera{i:02d}'
        png = work / (name + '.png')
        shoot(png, camera_samples(i))
        image = with_exterior(oiio.ImageBuf(str(png)), i) if args.studio_camera else warm_bulbs(png)
        if i < 15:
            assert image.write(str(output / png.name)), image.geterror()
        else:
            save_jpeg(output / (name + '.jpg'), rgb(image), 93)


def focus():
    scene.frame_set(73)
    scene.camera.data.sensor_width = 36 * FOCUS_WIDTH / 1.20
    render.resolution_x, render.resolution_y = 1200, 3000
    (output / 'Reel.png').write_bytes(atlas.image.packed_file.data)
    white = bpy.data.images.new('Clean paper', width=4, height=4)
    white.generated_color = (1, 1, 1, 1)
    atlas.image = white


# Render all the plates through the same lens. Restrict primary camera rays
# only, so occlusion, bounced light and reflections stay in every pass.
geometry = {ob for ob in scene.objects if ob.type in ('MESH', 'FONT') and not ob.hide_render}
machine = {ob for group in scene.collection.children if group.name[:2] in ('05','06','07','08')
           for ob in group.objects if ob in geometry}
bulbs = sorted((ob for ob in machine if ob.name.startswith(('Bulb • amber', 'Bulb • pearl'))),
               key=lambda ob: ob.name)
handle = scene.objects['LEVER  •  animate X']
arm = set(handle.children)
roe = scene.objects['Prize • salmon roe']
prize = {roe, *roe.children_recursive}


def show(objects):
    for ob in geometry:
        ob.visible_camera = ob in objects


def crop(left, top, width, height):
    render.use_border = render.use_crop_to_border = True
    render.border_min_x, render.border_max_x = left / 1200, (left+width) / 1200
    render.border_min_y, render.border_max_y = (3000-top-height)/3000, (3000-top)/3000


def plates():
    from render_stills import liner_bounce

    for frame, name in [(73, 'focus'), (244, 'win')]:
        scene.frame_set(frame)
        liner_bounce(frame == 244)
        render.use_border = render.use_crop_to_border = False
        show(geometry - machine - prize)
        png = work / (name + '.png')
        shoot(png, 32)
        save_jpeg(output / (name + '.jpg'), rgb(oiio.ImageBuf(str(png))), 96)

        crop(0, 960, 1200, 1080)
        show(machine - arm)
        png = work / (name + '-machine.png')
        shoot(png, 40)
        image = warm_bulbs(png, top=960)
        assert image.write(str(output / png.name)), image.geterror()


def lever():
    # One independent arm throughout the lighting transitions, even on replay.
    crop(960, 1080, 240, 720)
    show(arm)
    handle.animation_data_clear()
    poses = []
    angles = [(73, 12 + 92 * i / 18) for i in range(19)]
    angles.extend((73, 12 + 4*i) for i in range(5))
    angles.append((244, 12))
    for i, (frame, angle) in enumerate(angles):
        scene.frame_set(frame)
        handle.rotation_euler.x = radians(angle)
        png = work / f'lever{i:02d}.png'
        shoot(png, 24)
        poses.append(oiio.ImageBuf(str(png)).get_pixels(oiio.UINT8))
    assert poses[0].shape == (720, 240, 4), poses[0].shape
    sheet = np.vstack([np.hstack(poses[i:i+5]) for i in range(0, 25, 5)])
    buf = oiio.ImageBuf(sheet)
    assert buf.write(str(output / 'lever.png')), buf.geterror()


def project(point):
    pos = world_to_camera_view(scene, scene.camera, point)
    return [round(render.resolution_x*pos.x, 3), round(render.resolution_y*(1-pos.y), 3)]


def warm_bulbs(png, top=0):
    """Bake a warm glass centre and a small gold halo into each Cycles plate."""
    image = oiio.ImageBuf(str(png))
    graph = bpy.context.evaluated_depsgraph_get()
    eye = scene.camera.matrix_world.translation
    for bulb in bulbs:
        center = bulb.matrix_world.translation
        if scene.ray_cast(graph, eye, center - eye)[4] != bulb:
            continue
        x, y = project(center)
        rim = center.copy()
        rim.z += bulb.dimensions.z / 2
        radius = y - project(rim)[1]
        y -= top
        # Scale the falloff with the projected glass, including in the thumbnail.
        reach = 3.75 * radius
        left, right = round(x - reach), round(x + reach)
        upper, lower = round(y - reach), round(y + reach)
        roi = oiio.ROI(left, right, upper, lower, 0, 1, 0, 4)
        patch = image.get_pixels(oiio.FLOAT, roi)
        v, u = np.ogrid[upper:lower, left:right]
        d2 = (((u + .5 - x)**2 + (v + .5 - y)**2) / radius**2)[:, :, None]
        # Keep the transparent outline of the cabinet premultiplied.
        color, alpha = patch[:, :, :3], patch[:, :, 3:]
        color += (alpha * (1, .73, .15) - color) * (.54 * np.exp(-.60 * d2))
        color += (alpha * (1, .94, .68) - color) * (.79 * np.exp(-1.6 * d2))
        color += (alpha - color) * (1, .58, .08) * (.38 * np.exp(-.45 * d2))
        image.set_pixels(roi, patch)
    return image


def portrait():
    """Render the whole fridge after the payout, outside the app's camera path."""
    scene.frame_set(310)
    camera = scene.camera
    camera.animation_data_clear()
    camera.data.animation_data_clear()
    yaw, pitch = radians(13.5), radians(7.75)
    target = Vector((.385, -.36, 1.029))
    camera.location = target + 14 * Vector((-sin(yaw)*cos(pitch), -cos(yaw)*cos(pitch), sin(pitch)))
    camera.rotation_euler = (target - camera.location).to_track_quat('-Z', 'Y').to_euler()
    camera.data.lens = camera.data.sensor_width * 14 / 2.89
    render.resolution_x = render.resolution_y = 1600
    render.film_transparent = False
    bpy.ops.mesh.primitive_plane_add(size=160, location=(0, 0, .01755))
    floor = bpy.data.materials.new('Seamless • studio blue')
    shader = floor.node_tree.nodes['Principled BSDF'].inputs
    shader['Base Color'].default_value = (.013, .024, .039, 1)
    shader['Roughness'].default_value = .69
    shader['Specular IOR Level'].default_value = .18
    bpy.context.object.data.materials.append(floor)
    raw = work / 'portrait.png'
    shoot(raw, 96)
    image = warm_bulbs(raw)
    assert image.write(str(output / 'Fridge.png')), image.geterror()


def motion():
    # Transfer the actual Blender trajectory, including both bounces and the
    # slight change of apparent size as the bead travels away from the viewer.
    render.use_border = render.use_crop_to_border = False
    scene.frame_set(73)
    def angle(ob):
        x, y = project(ob.matrix_world.translation)
        return atan2(y-1500, x-530)
    bulbs.sort(key=angle)
    lights = [project(ob.matrix_world.translation) for ob in bulbs]
    flight = []
    for frame in range(246, 305):
        scene.frame_set(frame)
        p = roe.matrix_world.translation
        factor = scene.camera.data.lens * 1200 / (scene.camera.data.sensor_width * (p.y-scene.camera.location.y))
        x, y = project(p)
        flight.append(dict(x=x, y=y, width=round(roe.dimensions.x*factor,3),
                           height=round(roe.dimensions.z*factor,3)))
    # Centre a transparent high resolution crop on the final resting position.
    show(prize)
    cx, cy = flight[-1]['x'], flight[-1]['y']
    crop(round(cx)-48, round(cy)-48, 96, 96)
    render.resolution_x, render.resolution_y = 3600, 9000
    shoot(output / 'roe.png', 48)
    data = dict(bulbs=lights, flight=flight)
    (output / 'motion.json').write_text(json.dumps(data, indent=1) + '\n')


if args.part in ('camera', 'all'):
    camera_move()
if args.part == 'portrait':
    portrait()
elif args.part != 'camera':
    focus()
    if args.part in ('focus', 'all'):
        plates()
    if args.part in ('lever', 'all'):
        lever()
    if args.part in ('prize', 'all'):
        motion()
