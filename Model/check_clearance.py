"""Check transforms and moving mesh clearance in the saved Blender scene."""
from math import degrees, isclose

import bpy
from mathutils.bvhtree import BVHTree

scene = bpy.context.scene


def mesh_bvh(obj):
    evaluated = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh = evaluated.data
    return BVHTree.FromPolygons(
        [evaluated.matrix_world @ vertex.co for vertex in mesh.vertices],
        [list(polygon.vertices) for polygon in mesh.polygons],
    )


hinge = scene.objects['HINGE  •  animate Z']
static = [(obj.name, mesh_bvh(obj)) for obj in scene.objects
          if obj.type == 'MESH' and obj.parent is None]
moving = [obj for obj in scene.objects if obj.type == 'MESH' and obj.parent == hinge]
assert static and moving and scene.camera
assert (scene.frame_start, scene.frame_end) == (1, 73)

hits = {}
for frame in range(scene.frame_start, scene.frame_end + 1):
    scene.frame_set(frame)
    expected = (frame - 1) * 1.5
    assert isclose(degrees(hinge.rotation_euler.z), expected, abs_tol=0.001), frame
    for obj in moving:
        mesh = mesh_bvh(obj)
        for name, stationary in static:
            if mesh.overlap(stationary):
                hits.setdefault((obj.name, name), []).append(frame)

print(f'Checked {len(static)} fixed meshes and {len(moving)} moving meshes in 73 poses.')
assert not hits, hits
print('Clearance OK. Door angles 0 to 108 degrees.')
