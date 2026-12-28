"""Check transforms and moving mesh clearance in the saved Blender scene."""
from math import degrees, isclose

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

scene = bpy.context.scene


def mesh_bvh(obj):
    evaluated = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh = evaluated.to_mesh()
    try:
        return BVHTree.FromPolygons(
            [evaluated.matrix_world @ vertex.co for vertex in mesh.vertices],
            [list(polygon.vertices) for polygon in mesh.polygons],
        )
    finally:
        evaluated.to_mesh_clear()


def group(number):
    return next(c for c in scene.collection.children if c.name.startswith(number))


def lowest_z(obj):
    return min((obj.matrix_world @ vertex.co).z for vertex in obj.data.vertices)


def rack_top(level):
    wire = scene.objects[f'Shelf {level} • wire']
    return max((wire.matrix_world @ vertex.co).z for vertex in wire.data.vertices)


scene.frame_set(28)
hinge = scene.objects['HINGE  •  animate Z']
lever = scene.objects['LEVER  •  animate X']
roe = scene.objects['Prize • salmon roe']
prize = {roe, *roe.children_recursive}
assert sum(ob.name.startswith('Prize • salmon roe') and ob.parent not in prize
           for ob in scene.objects) == 1, 'Expected one prize'
static = {obj.name: mesh_bvh(obj) for obj in scene.objects
          if obj.type in ('MESH', 'FONT') and not obj.hide_render
          and obj.parent != hinge and obj not in prize}
moving = [obj for obj in scene.objects if obj.type == 'MESH' and obj.parent == hinge]
assert static and moving and scene.camera
assert (scene.frame_start, scene.frame_end) == (1, 340)

hits = {}
for frame in range(1, 74):
    scene.frame_set(frame)
    expected = (frame - 1) * 1.5
    assert isclose(degrees(hinge.rotation_euler.z), expected, abs_tol=0.001), frame
    for obj in moving:
        mesh = mesh_bvh(obj)
        for name, stationary in static.items():
            if mesh.overlap(stationary):
                hits.setdefault((obj.name, name), []).append(frame)

print(f'Checked {len(static)} fixed meshes and {len(moving)} moving meshes in 73 poses.')
assert not hits, hits
print('Door angles 0 to 108 degrees OK.')

cabinet = [ob for i in ['01', '02'] for ob in group(i).objects if ob.name in static]
machine = [ob for i in ['05', '06', '07', '08'] for ob in group(i).objects if ob.name in static]
serving = [ob for ob in group('09').objects if ob.name in static]
plate = scene.objects['Plate • porcelain and gilt']
bread = scene.objects['Bread • sliced bâtard']
butter = scene.objects['Butter • knife swirls']
assert all(ob in serving for ob in (plate, bread, butter))
assert not any(ob.name.startswith('Shelf 3') for ob in scene.objects), 'Upper rack still present'
assert sum(ob.name.startswith('Shelf support') for ob in cabinet) == 4
for level in (1, 2):
    assert sum(ob.name.startswith(f'Shelf {level} • wire') for ob in cabinet) == 11, level
    assert sum(ob.name.startswith(f'Shelf {level} • rail') for ob in cabinet) == 2, level
assert isclose(lowest_z(plate), rack_top(1), abs_tol=.00001), 'Plate must sit on the lower rack'
for ob in serving:
    for fixed in cabinet:
        if ob == plate and fixed.name.startswith('Shelf 1 • wire'):
            continue  # Intentional contact with the rack.
        assert not static[ob.name].overlap(static[fixed.name]), (ob.name, fixed.name)
print('Only two racks. Plate and buttered bread clear of the cabinet and moving door.')

drums = [ob for ob in machine if ob.name.startswith('Drum ') and ob.name[-1].isdigit()]
assert len(drums) == 3
assert bpy.data.images['Reel.png'].packed_file, 'The reel texture must travel with the model'
letters = [ob for ob in group('06').objects if ob.type == 'FONT' and ob.name in static]
assert letters and all(ob.data.font.packed_file for ob in letters), 'The marquee font must be packed'
for material in {ob.active_material for ob in letters}:
    layer = sorted((ob for ob in letters if ob.active_material == material),
                   key=lambda ob: ob.matrix_world.translation.x)
    text = ''.join(ob.data.body for ob in layer)
    assert text == 'ИКОРСК', (material.name, text)

for ob in machine:
    for fixed in cabinet + serving:
        if ob.name.startswith('Foot') and fixed.name.startswith('Shelf 2 • wire'):
            continue  # Intentional contact with the rack.
        assert not static[ob.name].overlap(static[fixed.name]), (ob.name, fixed.name)
    if ob.name.startswith('Foot'):
        assert isclose(lowest_z(ob), rack_top(2), abs_tol=.00001)
    if ob in drums:
        for part in machine:
            if ob != part:
                assert not static[ob.name].overlap(static[part.name]), (ob.name, part.name)
print('ИКОРСК on middle rack, three drums clear of the case.')

# The door stays fully open while the player pulls the lever.
door_open = {ob.name: mesh_bvh(ob) for ob in moving}
for frame in range(73, 110):
    scene.frame_set(frame)
    assert isclose(degrees(hinge.rotation_euler.z), 108, abs_tol=.001), frame
    for part in lever.children:
        mesh = mesh_bvh(part)
        for fixed in cabinet + machine + serving + moving:
            if fixed.parent == lever or fixed.name.startswith('Lever • bearing'):
                continue
            target = door_open[fixed.name] if fixed in moving else static[fixed.name]
            assert not mesh.overlap(target), (frame, part.name, fixed.name)
for frame, angle in ((73, 12), (85, 104), (109, 12)):
    scene.frame_set(frame)
    assert isclose(degrees(lever.rotation_euler.x), angle, abs_tol=.001), frame

# The first symbol on the strip is caviar. From the initial produce row each
# drum must advance independently, reach a full turn and stay there.
for i, (symbol, stop) in enumerate(((3, 169), (1, 193), (7, 217)), start=1):
    drum = scene.objects[f'Drum {i}']
    final = 360 * (i + 1)
    for frame in (73, 80, stop - 2, stop, scene.frame_end):
        scene.frame_set(frame)
        angle = degrees(drum.rotation_euler.x)
        if frame < 81:
            assert isclose(angle, symbol * 45, abs_tol=.001), (i, frame, angle)
        elif frame < stop:
            assert symbol * 45 < angle < final - .001, (i, frame, angle)
        else:
            assert isclose(angle, final, abs_tol=.001), (i, frame, angle)
    # Check every key without recomputing the rest of the scene at each frame.
    action = drum.animation_data.action
    curve = next(c for c in action.layers[0].strips[0].channelbag(drum.animation_data.action_slot).fcurves
                 if c.data_path == 'rotation_euler' and c.array_index == 0)
    for frame in range(81, stop + 1):
        assert curve.evaluate(frame) > curve.evaluate(frame - 1), ('Drum stalled', i, frame)
print('Full lever stroke clear. Continuous spin, three staggered caviar stops and hold OK.')

# The only loose bead appears after the winning row. Trace its passage through
# the gap between the wires, including the open door and the lower rack.
for frame in (73, 217, 246):
    scene.frame_set(frame)
    assert max(roe.dimensions) < .00001, ('Prize appeared early', frame)
obstacles = {ob.name: static[ob.name] for ob in cabinet + [plate, bread]}
obstacles.update(door_open)
for frame in range(247, 305):
    scene.frame_set(frame)
    if frame == 247:
        assert roe.matrix_world.translation.z > rack_top(2), 'Prize must start in the machine'
    assert not roe.hide_render and min(roe.dimensions) > 0, ('Invisible prize', frame)
    mesh = mesh_bvh(roe)
    for name, fixed in obstacles.items():
        assert not mesh.overlap(fixed), ('Prize hit', name, frame)

# Measure the actual point of contact on the tilted, ridged butter surface.
landed = roe.matrix_world.translation.copy()
radius = roe.dimensions.z / 2
assert .02 < radius < .035, radius
surface, _, _, _ = static[butter.name].ray_cast(landed, Vector((0, 0, -1)))
assert surface is not None, 'Prize missed the butter'
depth = surface.z - (landed.z - radius)
assert -.001 <= depth <= .006, ('Prize above or buried in the butter', depth)
scene.frame_set(scene.frame_end)
assert (roe.matrix_world.translation - landed).length < .0001, 'Prize drifted after landing'
assert isclose(roe.dimensions.z / 2, radius, abs_tol=.0001), 'Prize disappeared'
print('One salmon roe bead clears the rack and rests on the butter through the last frame.')
