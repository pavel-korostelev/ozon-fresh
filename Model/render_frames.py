"""Export the camera move, unprinted drums and lever poses from FreshFridge.blend."""
import argparse
from math import radians
from pathlib import Path
import sys

import bpy
import numpy as np
import OpenImageIO as oiio

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / 'Model'))
from jackpot import FOCUS_WIDTH

parser = argparse.ArgumentParser()
parser.add_argument('--part', choices=['camera', 'focus', 'lever', 'all'], default='all')
parser.add_argument('--steps', type=int, nargs='+', default=range(45))
parser.add_argument('--metal', action='store_true')
parser.add_argument('--output', type=Path, default=root / 'OzonFresh/Fridge')
args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
output = args.output.resolve()
output.mkdir(exist_ok=True, parents=True)
work = root / '.work/bake'
work.mkdir(exist_ok=True, parents=True)

scene = bpy.context.scene
assert scene.frame_end >= 217 and scene.camera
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
    scene.cycles.samples = samples
    render.filepath = str(filename)
    bpy.ops.render.render(write_still=True)


def rgb(filename):
    # OIIO returns premultiplied PNG pixels. After the cart has faded, the
    # opaque panel replaces transparency and we can use smaller JPEGs.
    rgba = oiio.ImageBuf(str(filename)).get_pixels(oiio.FLOAT)
    panel = np.array([29, 32, 36], dtype=np.float32) / 255
    pixels = rgba[:, :, :3] + (1 - rgba[:, :, 3:]) * panel
    return np.uint8(np.clip(pixels * 255 + .5, 0, 255))


def save_jpeg(filename, pixels, quality):
    buf = oiio.ImageBuf(np.ascontiguousarray(pixels))
    buf.specmod().attribute('CompressionQuality', quality)
    buf.specmod().attribute('jpeg:subsampling', '4:4:4')
    assert buf.write(str(filename)), buf.geterror()


def camera_move():
    for i in args.steps:
        assert 0 <= i < 45
        scene.frame_set(28 + i)
        t = i / 45
        # Keep the same physical height throughout. SwiftUI interpolates scale
        # and position between these poses, including on 120 Hz displays.
        start = 29.58 * 36 / 239
        width = min(start, FOCUS_WIDTH * (465 * 2.5 / 138) ** (1 - t))
        height = max(414, round(312 * (402 * 2.5 / 138) ** t))
        render.resolution_y = min(height, 1760)
        render.resolution_x = round(render.resolution_y * width / (FOCUS_WIDTH * 2.5))
        scene.camera.data.sensor_width = 36 * width / (start * (1.20 / start) ** t)
        name = f'camera{i:02d}'
        if i < 15:
            shoot(output / (name + '.png'), 48 if i == 0 else 16)
        else:
            png = work / (name + '.png')
            shoot(png, 14)
            save_jpeg(output / (name + '.jpg'), rgb(png), 93)


def focus():
    scene.frame_set(73)
    scene.camera.data.sensor_width = 36 * FOCUS_WIDTH / 1.20
    render.resolution_x, render.resolution_y = 1200, 3000
    # Export the exact ink used in Blender, then render clean paper under the
    # same studio lighting. SwiftUI prints onto the paper at playback time.
    (output / 'Reel.png').write_bytes(atlas.image.packed_file.data)
    white = bpy.data.images.new('Clean paper', width=4, height=4)
    white.generated_color = (1, 1, 1, 1)
    atlas.image = white
    if args.part != 'lever':
        png = work / 'focus.png'
        shoot(png, 48)
        save_jpeg(output / 'focus.jpg', rgb(png), 97)


def lever():
    # Only the right fifth of the shot moves. The 5 x 4 contact sheet also
    # contains its moving reflections and cast shadow on the fridge wall.
    render.use_border = render.use_crop_to_border = True
    render.border_min_x, render.border_max_x = .8, 1
    render.border_min_y, render.border_max_y = .4, .6
    handle = scene.objects['LEVER  •  animate X']
    handle.animation_data_clear()
    poses = []
    for i in range(20):
        handle.rotation_euler.x = radians(12 + 92 * i / 19)
        png = work / f'lever{i:02d}.png'
        shoot(png, 30)
        poses.append(rgb(png))
    assert poses[0].shape == (600, 240, 3), poses[0].shape
    save_jpeg(output / 'lever.jpg', np.vstack([np.hstack(poses[i:i+5]) for i in range(0, 20, 5)]), 96)


if args.part in ('camera', 'all'):
    camera_move()
if args.part in ('focus', 'lever', 'all'):
    focus()
if args.part in ('lever', 'all'):
    lever()
