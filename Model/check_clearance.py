"""Check transforms and moving mesh clearance in the saved Blender scene."""
from math import degrees, isclose

import bpy
from mathutils.bvhtree import BVHTree

scene = bpy.context.scene


def mesh_bvh(obj):
    evaluated = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh = evaluated.to_mesh()
    tree = BVHTree.FromPolygons(
        [evaluated.matrix_world @ vertex.co for vertex in mesh.vertices],
        [list(polygon.vertices) for polygon in mesh.polygons],
    )
    evaluated.to_mesh_clear()
    return tree


scene.frame_set(28)
hinge = scene.objects['HINGE  •  animate Z']
lever = scene.objects['LEVER  •  animate X']
static = {obj.name: mesh_bvh(obj) for obj in scene.objects
          if obj.type in ('MESH', 'FONT') and not obj.hide_render and obj.parent != hinge}
moving = [obj for obj in scene.objects if obj.type == 'MESH' and obj.parent == hinge]
assert static and moving and scene.camera
assert (scene.frame_start, scene.frame_end) == (1, 245)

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


def group(number):
    return next(c for c in scene.collection.children if c.name.startswith(number))


cabinet = [ob for i in ['01', '02'] for ob in group(i).objects if ob.name in static]
machine = [ob for i in ['05', '06', '07', '08'] for ob in group(i).objects if ob.name in static]
drums = [ob for ob in machine if ob.name.startswith('Drum ') and ob.name[-1].isdigit()]
assert len(drums) == 3
assert bpy.data.images['Reel.png'].packed_file, 'The reel texture must travel with the model'
letters = [ob for ob in group('06').objects if ob.type == 'FONT']
assert letters and all(ob.data.font.packed_file for ob in letters), 'The marquee font must be packed'

for ob in machine:
    for fixed in cabinet:
        if ob.name.startswith('Foot') and fixed.name.startswith('Shelf 2 • wire'):
            continue  # Intentional contact with the rack.
        assert not static[ob.name].overlap(static[fixed.name]), (ob.name, fixed.name)
    if ob.name.startswith('Foot'):
        wire = scene.objects['Shelf 2 • wire']
        assert isclose(ob.location.z - ob.dimensions.z / 2, wire.location.z + .011, abs_tol=.00001)
    if ob in drums:
        for part in machine:
            if ob != part:
                assert not static[ob.name].overlap(static[part.name]), (ob.name, part.name)
print('Machine on middle rack, three drums clear of the case.')

for frame in range(73, 110):
    scene.frame_set(frame)
    for part in lever.children:
        mesh = mesh_bvh(part)
        for fixed in cabinet + machine + moving:
            if fixed.parent == lever or fixed.name.startswith('Lever • bearing'):
                continue
            target = mesh_bvh(fixed) if fixed in moving else static[fixed.name]
            assert not mesh.overlap(target), (frame, part.name, fixed.name)
for frame, angle in ((73, 12), (85, 104), (109, 12)):
    scene.frame_set(frame)
    assert isclose(degrees(lever.rotation_euler.x), angle, abs_tol=.001), frame

# The first symbol on the strip is caviar. From the initial produce row each
# drum must advance independently, reach a full turn and stay there.
for i, (symbol, stop) in enumerate(((3, 169), (1, 193), (2, 217)), start=1):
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
print('Full lever stroke clear. Fruit, three staggered caviar stops and hold OK.')
