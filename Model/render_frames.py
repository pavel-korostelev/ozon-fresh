"""Export the scene currently open in Blender. No geometry or keyframes are rebuilt."""
from pathlib import Path
import sys

import bpy

scene = bpy.context.scene
project = Path(__file__).resolve().parents[1]
args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
preview = bool(args)
frames = list(map(int, args)) if preview else range(1, 74)
assert scene.frame_start == 1 and scene.frame_end == 73 and scene.camera
assert all(1 <= n <= 73 for n in frames)
output = project / ('.work/renders' if preview else 'OzonFresh/Fridge')
output.mkdir(exist_ok=True, parents=True)

render = scene.render
render.resolution_x, render.resolution_y = 690, 468
render.resolution_percentage = 100
render.film_transparent = True
render.image_settings.file_format = 'PNG'
render.image_settings.color_mode = 'RGBA'
render.image_settings.color_depth = '8'
for frame in frames:
    scene.frame_set(frame)
    render.filepath = str(output / f'door{frame - 1:02d}.png')
    bpy.ops.render.render(write_still=True)
