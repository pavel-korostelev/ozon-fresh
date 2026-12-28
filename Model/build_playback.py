"""Rebuild the playback copy with Blender -b --factory-startup --python-exit-code 1 --python Model/build_playback.py."""
from pathlib import Path

import bpy


if not bpy.app.background:
    raise RuntimeError("Run in background mode to keep your current Blender session open.")

source = Path(__file__).with_name('FreshFridge.blend').resolve()
output = source.with_name('FreshFridge-Playback.blend')
if output.exists() and output.samefile(source):
    raise RuntimeError("The playback copy must be separate from the editable source.")
bpy.ops.wm.open_mainfile(filepath=str(source))

scene = bpy.context.scene
cutter = scene.objects['Drum clearance • cutter']
parts = [ob for ob in scene.objects if any(
    m.type == 'BOOLEAN' and m.object == cutter for m in ob.modifiers)]
if not parts:
    raise RuntimeError("No drum clearance modifiers found.")

# The cutter and housing move together, so their relative positions never
# change. Evaluate in local space and keep the original objects and parents.
graph = bpy.context.evaluated_depsgraph_get()
meshes = []
for ob in parts:
    if ob.parent != cutter.parent or ob.animation_data or ob.constraints:
        raise RuntimeError(f"Check motion relative to the cutter before baking {ob.name}")
    mesh = bpy.data.meshes.new_from_object(
        ob.evaluated_get(graph), preserve_all_data_layers=True, depsgraph=graph)
    meshes.append((ob, mesh))

# Collect every result before modifying the dependency graph.
for ob, mesh in meshes:
    ob.modifiers.clear()
    ob.data = mesh
bpy.context.view_layer.update()
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(output), compress=True, copy=True)
print(f"Saved {output.name} with {len(parts)} precomputed modifier stacks.")
