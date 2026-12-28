"""Three independent Cycles stills of Икорск, with no writes to the source scene or app.

Run in background from the project root using Blender 5.2:
  blender -b --factory-startup --disable-autoexec --python-exit-code 1 \
    --python Model/render_stills.py -- --metal --final
Omit --final for quick proofs in .work/proofs.
"""
import argparse
import math
from pathlib import Path
import sys

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
MODEL = ROOT / 'Model' / 'FreshFridge-Playback.blend'
STATES = {'Idle': 73, 'Spin': 135, 'Win': 304}
CENTER = (-.062, -.38, 1.455)
PLATE = (-.01, -.12, .852)


def shader(mat):
    return mat.node_tree.nodes['Principled BSDF'].inputs


def paint(name, **values):
    mat = bpy.data.materials[name]
    mat.node_tree.animation_data_clear()
    sockets = shader(mat)
    for param, value in values.items():
        sockets[param.replace('_', ' ')].default_value = value
    return mat


def new_paint(name, rgb, roughness, metallic=0, **values):
    mat = bpy.data.materials.new(name)
    return paint(mat.name, Base_Color=(*rgb, 1), Roughness=roughness, Metallic=metallic, **values)


def detail(name, scale, distance, strength):
    """Add fine relief on top of any existing normal, in object space."""
    mat = bpy.data.materials[name]
    tree = mat.node_tree
    coord = tree.nodes.new('ShaderNodeTexCoord')
    noise = tree.nodes.new('ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value = scale
    noise.inputs['Detail'].default_value = 2.2
    noise.inputs['Roughness'].default_value = .6
    tree.links.new(coord.outputs['Object'], noise.inputs['Vector'])
    bump = tree.nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = strength
    bump.inputs['Distance'].default_value = distance
    tree.links.new(noise.outputs['Fac'], bump.inputs['Height'])
    normal = shader(mat)['Normal']
    if normal.is_linked:
        tree.links.new(normal.links[0].from_socket, bump.inputs['Normal'])
    tree.links.new(bump.outputs['Normal'], normal)


def ramp(tree, source, stops):
    node = tree.nodes.new('ShaderNodeValToRGB')
    ramp = node.color_ramp
    ramp.elements.remove(ramp.elements[1])
    for i, (pos, rgb) in enumerate(stops):
        p = ramp.elements.new(pos) if i else ramp.elements[0]
        p.position, p.color = pos, (*rgb, 1)
    tree.links.new(source, node.inputs['Fac'])
    return node.outputs[0]


def surface(name, verts, faces, material):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.materials.append(material)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def box(name, pos, size, radius, mat):
    x, y, z = (s / 2 for s in size)
    verts = [(a, b, c) for c in (-z, z) for a, b in [(-x, -y), (x, -y), (x, y), (-x, y)]]
    faces = [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    obj = surface(name, verts, faces, mat)
    obj.location = pos
    bevel = obj.modifiers.new('Soft edge', 'BEVEL')
    bevel.width, bevel.segments, bevel.harden_normals = radius, 6, True
    obj.modifiers.new('Normals', 'WEIGHTED_NORMAL').keep_sharp = True
    return obj


def rod(name, points, radius, mat, closed=False):
    data = bpy.data.curves.new(name, 'CURVE')
    data.dimensions = '3D'
    data.bevel_depth, data.bevel_resolution = radius, 3
    data.use_fill_caps = True
    path = data.splines.new('POLY')
    path.points.add(len(points) - 1)
    for pt, co in zip(path.points, points):
        pt.co = (*co, 1)
    path.use_cyclic_u = closed
    data.materials.append(mat)
    bpy.context.scene.collection.objects.link(bpy.data.objects.new(name, data))


def ring(name, center, radius, thickness, mat, axis='Y'):
    basis = {'Y': ((1, 0, 0), (0, 0, 1)), 'X': ((0, 1, 0), (0, 0, 1))}
    u, v = map(Vector, basis[axis])
    circle = [Vector(center) + radius * (math.cos(a) * u + math.sin(a) * v)
              for a in (i * math.tau / 64 for i in range(64))]
    rod(name, circle, thickness, mat, True)


def light(name, power, size=None, pos=None, target=CENTER, color=None):
    """Reposition an existing softbox or create a shaped studio light."""
    obj = bpy.context.scene.objects.get(name)
    if obj is None:
        obj = bpy.data.objects.new(name, bpy.data.lights.new(name, 'AREA'))
        bpy.context.scene.collection.objects.link(obj)
    data = obj.data
    data.animation_data_clear()
    data.energy = power
    if isinstance(size, tuple):
        data.shape, data.size, data.size_y = 'RECTANGLE', *size
    elif size is not None:
        data.size = size
    if pos:
        obj.location = pos
        obj.rotation_euler = (Vector(target) - obj.location).to_track_quat('-Z', 'Y').to_euler()
    if color:
        data.color = color
    return obj


def crumb(name, power):
    """Darken the cavities already present in the bread's bump map."""
    tree = bpy.data.materials[name].node_tree
    pores = next(n for n in tree.nodes if n.type == 'TEX_VORONOI')
    color = shader(bpy.data.materials[name])['Base Color']
    t = 1 - power
    tones = ramp(tree, pores.outputs['Distance'], [
        (0, (t, t * .76, t * .33)), (.11, (t, t * .9, t * .65)), (.23, (.93, .89, .82)),
        (.32, (1.04, 1.04, 1.04)), (.54, (1, 1, 1))
    ])
    dot = tree.nodes.new('ShaderNodeVectorMath')
    dot.operation = 'MULTIPLY'
    tree.links.new(color.links[0].from_socket, dot.inputs[0])
    tree.links.new(tones, dot.inputs[1])
    tree.links.new(dot.outputs[0], color)


def food(state):
    win = state == 'Win'
    bead = paint('Roe • salmon jelly', Emission_Strength=.074, Transmission_Weight=.52,
                 IOR=1.38, Coat_Weight=.38, Specular_IOR_Level=.29)
    colors = next(n for n in bead.node_tree.nodes if n.type == 'VALTORGB').color_ramp
    for p, rgb in zip(colors.elements, [(1, .26, .004), (.98, .033, .002), (.52, .006, .0006)]):
        p.color = (*rgb, 1)
    for child in bpy.context.scene.objects['Prize • salmon roe'].children:
        child.hide_render = True
    paint('Butter • sweet cream', Subsurface_Weight=.12, Subsurface_Scale=.006,
          Roughness=.33, Coat_Weight=.07, Base_Color=(1, .76, .31, 1))
    detail('Butter • sweet cream', 164, .00086, .38)
    detail('Bread • caramel', 175, .0036, .85)
    detail('Bread • crumb', 126, .0034, .72)
    crumb('Bread • crumb', .81)
    crumb('Bread • caramel', .58)
    # Keep the gold and silver edges on the plate separate from the machine's lighting.
    power = .68 if not win else 1
    light('Saucer • softbox', .155 * power, .24, (-.23, -.27, .99), PLATE, (1, .93, .84))
    light('Butter • rim', .92 * power, .17, (-.18, .065, .992), PLATE, (1, .88, .65))
    light('Soft front fill', .14 if not win else .085, (.42, .18), (.07, -.73, .936),
          PLATE, (.85, .96, 1) if not win else (.58, .76, 1))
    light('Pearl • glint', .064 if win else 0, .05, (-.135, -.24, .975), PLATE, (1, .97, .93))
    light('Winner • reward', .91 if win else .435, .23,
          (-.30, -.46, 1.08), PLATE, (1, .8, .53))
    for side in (-1, 1):
        light('Plate • rim %d' % side, .125 if win else 0)
    light('Crisper • fill', .26 if win else .22, .50, (.295, -.729, .906), PLATE,
          (.48, .72, 1))
    light('Soft silver edge', .30 if win else .19, (.175, .043), (.265, .028, .979), PLATE,
          (.74, .90, 1))
    if not win:
        # A soft strip under the front rail lifts the bread and shelf without lighting the reels.
        fill = light('Lower shelf • bounce', .26, (.94, .065), (0, -.434, .956),
                     (0, -.24, .717), (.69, .86, 1))
        fill.data.spread = math.radians(112)
    # Keep narrow catchlights from cutting bright stripes across the wire rack above.
    food_group = next(c for c in bpy.context.scene.collection.children if c.name.startswith('09 '))
    for name in ('Winner • reward', 'Butter • rim', 'Saucer • softbox', 'Pearl • glint',
                 'Soft silver edge'):
        bpy.context.scene.objects[name].light_linking.receiver_collection = food_group


def finishes():
    paint('Ruby • hard candy lacquer', Base_Color=(.60, .004, .022, 1), Metallic=.36,
          Roughness=.245, Coat_Weight=.65, Coat_Roughness=.105)
    cherry = bpy.data.materials['Ruby • hard candy lacquer'].copy()
    bpy.context.scene.objects['Lever • cherry'].active_material = cherry
    paint(cherry.name, Roughness=.174, Metallic=.21, Coat_Weight=.78,
          Base_Color=(.81, .004, .014, 1), Coat_Roughness=.072)
    paint('Honey • gold plate', Base_Color=(1, .54, .145, 1), Metallic=.91,
          Roughness=.205, Coat_Weight=.19, Coat_Roughness=.135)
    paint('Champagne • piping', Base_Color=(1, .785, .407, 1), Metallic=.87,
          Roughness=.165, Coat_Weight=.2)
    paint('Arcade • peacock blue', Base_Color=(.003, .097, .106, 1), Metallic=.39,
          Roughness=.34, Coat_Weight=.22, Coat_Roughness=.22)
    paint('Lever • chrome', Metallic=.94, Roughness=.157, Coat_Weight=.19)
    paint('Sign • ivory face', Base_Color=(1, .873, .505, 1), Emission_Strength=.29,
          Metallic=.23, Roughness=.185)
    paint('Porcelain • cavity', Roughness=.44, Coat_Weight=.06, Emission_Strength=.002)
    paint('Wire • white powder coat', Base_Color=(.62, .76, .87, 1), Roughness=.225,
          Metallic=.43, Coat_Weight=.19, Emission_Strength=.006)
    paint('Porcelain • seal', Roughness=.292, Coat_Weight=.22)
    paint('Lagoon • enamel', Roughness=.31, Metallic=.17, Coat_Weight=.24)
    detail('Honey • gold plate', 560, .000085, .20)
    detail('Porcelain • cavity', 365, .00011, .13)
    # Round off the facets on the cherry, hub and shaft at this close distance.
    for obj in bpy.context.scene.objects:
        if obj.name in ('Lever • cherry', 'Prize • salmon roe'):
            sub = obj.modifiers.new('Polish', 'SUBSURF')
            sub.render_levels = 2
        if obj.name.startswith(('Lever • shaft', 'Lever • bearing', 'Shelf 1 • wire', 'Shelf 2 • wire')):
            for polygon in obj.data.polygons:
                polygon.use_smooth = len(polygon.vertices) == 4


def liner_bounce(win):
    """Carry the diffuser's colour past the cabinet and through the wire shelf."""
    liner = bpy.data.collections.get('Diffuser • liner receivers')
    if liner is None:
        liner = bpy.data.collections.new('Diffuser • liner receivers')
        for obj in bpy.context.scene.objects:
            if obj.type == 'MESH' and 'Porcelain • cavity' in obj.data.materials:
                liner.objects.link(obj)
    tint = (1, .385, .074) if win else (.28, .65, 1)
    for side in (-1, 1):
        # A long diffuse reflection in the narrow gap on each side. Its ends
        # stay inside the rounded corners, so the light falls off before the rim.
        upper = light('Diffuser • side %d' % side, .92 if win else .575, (.76, .91),
                      (side * .473, -.075, 1.49), (side * .544, -.068, 1.49), tint)
        lower = light('Diffuser • under rack %d' % side, .88 if win else .24, (.60, .37),
                      (side * .282, -.141, .968), (side * .544, .102, .858), tint)
        for fill in (upper, lower):
            # The reels, prize and chrome have their own highlights.
            fill.light_linking.receiver_collection = liner
            fill.visible_glossy = False
            fill.data.cycles.max_bounces = 0


def light_room(state):
    win = state == 'Win'
    world = bpy.context.scene.world.node_tree
    world.animation_data_clear()
    sky = world.nodes['Background'].inputs
    sky[0].default_value = (.31, .50, .84, 1)
    sky[1].default_value = .19 if not win else .115
    light('Softbox • left', 92 if not win else 68)
    light('Softbox • top', 30 if not win else 22)
    light('Bounce card', 40 if not win else 37)
    light('Jackpot • key', 2.85 if not win else 3.05,
          (.43, .75), (-.70, -1.23, 1.98), CENTER, (1, .89, .73))
    light('Jackpot • strip', 1.38 if not win else 1.05,
          (.17, .79), (.82, -1.06, 1.63), CENTER, (.47, .82, 1) if not win else (1, .76, .54))
    light('Shelf • cool fill', .54 if not win else .07, .81,
          (0, -.84, 1.48), (0, .1, 1.42), (.24, .65, 1))
    light('Milk glass • top', .8 if not win else .05,
          (.50, .12), (0, -.17, 1.966), (0, .14, 1.65), (.37, .74, 1))
    light('Winner • amber', 2.3 if win else 0, (.46, .16), (0, -.28, 1.942), (0, .2, 1.8), (1, .43, .105))
    side_color = (.17, .61, 1)
    for side in (-1, 1):
        light('Ambient blue %d' % side, .58 if not win else .024,
              .28, (side * .23, -.35, 1.82), (side * .53, .15, 1.69), side_color)
        light('Wings • warm %d' % side, .54 if win else 0, (.115, .4),
              (side * .39, -.10, 1.46), (side * .54, .28, 1.49), (1, .335, .072))
        for i in range(2):
            light('Bulb bounce %d %d' % (side, i), .038 if not win else .16, .15,
                  (side * .382, -.374, 1.25 + i * .382), (side * .58, -.12, 1.32 + i * .32),
                  (1, .38, .065)).visible_glossy = False
        light('Wall wash %d' % side, .14 if not win else .31,
              (.085, .44), (side * .411, -.434, 1.48), (side * .56, .14, 1.5),
              (1, .45, .12) if win else (.32, .76, 1)).visible_glossy = False
    # Cooler sweep behind the machine and a reflected highlight on the upper trim.
    light('Backlight', .26 if not win else .34,
          (.55, .08), (0, .018, 1.922), (0, -.015, 2.13),
          (1, .48, .10) if win else (.32, .8, 1))
    light('Portrait strip', 1.05, (.11, .53), (-.18, -.97, 2.16),
          (.12, -.36, 1.65), (1, .95, .85))
    light('Knob catchlight', .31, (.069, .133), (.245, -.59, 1.88),
          (.41, -.28, 1.73), (1, .96, .8))
    light('Edge strip', .59 if not win else .91, (.06, .68), (.62, -.69, 1.48),
          (.40, -.22, 1.51), (1, .71, .3) if win else (.12, .8, 1))
    led = (1, .53, .22, 1) if win else (.52, .89, 1, 1)
    paint('Lamp diffuser', Emission_Color=led, Emission_Strength=2.75 if not win else 3.25)
    liner_bounce(win)


def glazing(state):
    """Thin protective pane over the drums. Transmit the print without a double refraction."""
    mat = bpy.data.materials.new('Low-iron cover')
    tree = mat.node_tree
    glass = tree.nodes.new('ShaderNodeBsdfAnisotropic')
    glass.inputs['Roughness'].default_value = .029
    transparent = tree.nodes.new('ShaderNodeBsdfTransparent')
    mix = tree.nodes.new('ShaderNodeMixShader')
    mix.inputs[0].default_value = .018
    tree.links.new(transparent.outputs[0], mix.inputs[1])
    tree.links.new(glass.outputs[0], mix.inputs[2])
    tree.links.new(mix.outputs[0], tree.nodes['Material Output'].inputs['Surface'])
    pane = surface('Protective glass', [(x, -.3905, z) for x, z in
                   [(-.375, 1.269), (.251, 1.269), (.251, 1.641), (-.375, 1.641)]], [(0, 1, 2, 3)], mat)
    pane.visible_shadow = False
    # Studio reflection cards. They show in the plating and cover but never light the room.
    def card(pos, width, height, tilt, luminance, rgb):
        mat = bpy.data.materials.new('Softbox reflection')
        tree = mat.node_tree
        emit = tree.nodes.new('ShaderNodeEmission')
        emit.inputs['Color'].default_value = (*rgb, 1)
        emit.inputs['Strength'].default_value = luminance
        tex = tree.nodes.new('ShaderNodeTexCoord')
        split = tree.nodes.new('ShaderNodeSeparateXYZ')
        tree.links.new(tex.outputs['Generated'], split.inputs[0])
        value = ramp(tree, split.outputs['Z'], [(0, (0, 0, 0)), (.51, tuple(c * .065 for c in rgb)),
                                                 (.74, rgb), (1, rgb)])
        tree.links.new(value, emit.inputs['Color'])
        tree.links.new(emit.outputs[0], tree.nodes['Material Output'].inputs[0])
        mat.cycles.emission_sampling = 'NONE'
        obj = surface('Photo strip', [(a * width / 2, 0, c * height / 2) for a, c in
                      [(-1, -1), (1, -1), (1, 1), (-1, 1)]], [(0, 1, 2, 3)], mat)
        obj.location, obj.rotation_euler.y = pos, math.radians(tilt)
        obj.visible_camera = obj.visible_shadow = obj.visible_diffuse = False
        obj.visible_transmission = obj.visible_volume_scatter = False
    color = (1, .94, .82) if state == 'Win' else (.75, .92, 1)
    card((-.490, -1.23, 1.397), .088, 1.09, 29, 5.9, color)
    card((-.405, -1.23, 1.397), .013, 1.09, 29, 4.3, color)
    card((.39, -1.33, 1.58), .134, 1.36, 24, 2.3, color)
    # Vertical illumination rolloff of a paper strip where it bends behind the face.
    paper = paint('Printed paper • fruit and caviar',
                  Emission_Strength=.485,
                  Roughness=.39, Specular_IOR_Level=.038)
    tree = paper.node_tree
    geo = tree.nodes.new('ShaderNodeNewGeometry')
    xyz = tree.nodes.new('ShaderNodeSeparateXYZ')
    tree.links.new(geo.outputs['Position'], xyz.inputs[0])
    offset = tree.nodes.new('ShaderNodeMath')
    offset.operation = 'SUBTRACT'
    offset.inputs[1].default_value = CENTER[2]
    tree.links.new(xyz.outputs['Z'], offset.inputs[0])
    mag = tree.nodes.new('ShaderNodeMath')
    mag.operation = 'ABSOLUTE'
    tree.links.new(offset.outputs[0], mag.inputs[0])
    shade = ramp(tree, mag.outputs[0], [(0, (1, 1, 1)), (.07, (1, 1, 1)), (.115, (.86, .86, .86)),
                                         (.17, (.26, .245, .21)), (.19, (.08, .08, .08))])
    atlas = next(n for n in tree.nodes if n.type == 'TEX_IMAGE')
    diffuse = next(n for n in tree.nodes if n.type == 'VECT_MATH')
    diffuse.inputs['Scale'].default_value = .46
    tint = tree.nodes.new('ShaderNodeVectorMath')
    tint.operation = 'MULTIPLY'
    tree.links.new(atlas.outputs['Color'], tint.inputs[0])
    tree.links.new(shade, tint.inputs[1])
    tree.links.new(tint.outputs[0], diffuse.inputs[0])
    tree.links.new(tint.outputs[0], shader(paper)['Emission Color'])


def practicals(state):
    """Individual glass lenses for the warm running lights."""
    lights = sorted((o for o in bpy.context.scene.objects
                     if o.name.startswith(('Bulb • pearl', 'Bulb • amber'))),
                    key=lambda o: math.atan2(o.matrix_world.translation.z - CENTER[2],
                                             o.matrix_world.translation.x - CENTER[0]))
    lip = bpy.data.materials['Champagne • piping']
    # Bounce a little extra light from the active lens just above the left pointer.
    active = [i for i in range(len(lights))
              if state == 'Win' or (i + (1 if state == 'Spin' else 0)) % 3 == 0]
    for i, lamp in enumerate(lights):
        loc = lamp.matrix_world.translation
        ring('Rolled socket', (loc.x, loc.y - .0005, loc.z), lamp.scale.x * 1.14, .00115, lip)
        mat = lamp.active_material.copy()
        lamp.active_material = mat
        mat.node_tree.animation_data_clear()
        shape = mat.node_tree.nodes.new('ShaderNodeLayerWeight')
        amber = lamp.name.startswith('Bulb • amber')
        tint = (1, .53, .085) if amber else (1, .80, .36)
        glow = ramp(mat.node_tree, shape.outputs['Facing'],
                    [(0, (1, .94, .65)), (.25, tint), (.58, (1, .34, .036)), (1, (.48, .085, .003))])
        bs = shader(mat)
        mat.node_tree.links.new(glow, bs['Emission Color'])
        bright = i in active
        bs['Emission Strength'].default_value = {
            'Idle': 6.45 if bright else .49, 'Spin': 13.5 if bright else .49, 'Win': 11.5
        }[state]
        bs['Base Color'].default_value = (.78, .29, .035, 1) if amber else (1, .63, .17, 1)
        if i == active[-1]:
            light('Lens spill', .007 if state == 'Idle' else .013, .036,
                  (loc.x, loc.y - .023, loc.z), loc, (1, .425, .079)).visible_glossy = False
        bs['Coat Weight'].default_value = .52
        bs['Coat Roughness'].default_value = .084
        bs['Roughness'].default_value = .13
        lamp.modifiers.new('Smooth glass', 'SUBSURF').render_levels = 1

    # Satin aluminium lip and linear prismatic ribs moulded into the lamp diffuser.
    metal = new_paint('Lamp bezel', (.46, .58, .64), .31, .75)
    box('Diffuser bezel', (0, -.189, 1.996), (.666, .196, .021), .01, metal)
    led = bpy.data.materials['Lamp diffuser']
    tree = led.node_tree
    coords = tree.nodes.new('ShaderNodeTexCoord')
    wave = tree.nodes.new('ShaderNodeTexWave')
    wave.inputs['Scale'].default_value = 22
    tree.links.new(coords.outputs['Generated'], wave.inputs['Vector'])
    value = ramp(tree, wave.outputs['Fac'], [(0, (.59, .61, .65)), (.56, (.96, .98, 1)), (1, (1, 1, 1))])
    tint = tree.nodes.new('ShaderNodeVectorMath')
    tint.operation = 'MULTIPLY'
    tree.links.new(value, tint.inputs[0])
    tint.inputs[1].default_value = shader(led)['Emission Color'].default_value[:3]
    tree.links.new(tint.outputs[0], shader(led)['Emission Color'])


def trim():
    gold = bpy.data.materials['Honey • gold plate']
    pale = bpy.data.materials['Champagne • piping']
    shadow = bpy.data.materials['Burgundy • sockets']
    for i in range(3):
        x = .377 + i * .018
        ring('Hub inlay', (x, -.209, 1.385), .052, .0022, gold if i != 1 else shadow, 'X')
    for side in (-1, 1):
        cx = CENTER[0] + side * .248
        # A fine pair of lines stamped across the lacquered plinth.
        for k in range(2):
            z = 1.1425 + k * .009
            x = .104 if not k else .084
            rod('Plinth piping', [(cx - x, -.388, z), (cx + x, -.388, z)], .00135, gold)
        for sign in (-1, 1):
            x = CENTER[0] + side * .295
            z = CENTER[2] + sign * .202
            ring('Brass fastener', (x, -.4, z), .0045, .00125, pale)
    # A narrow, polished rim against the enamel of the wire shelving.
    inox = new_paint('Shelf trim', (.59, .71, .76), .22, .78)
    for z in (.707, 1.018):
        rod('Shelf trim', [(-.52, -.446, z + .006), (.52, -.446, z + .006)], .00133, inox)


def confetti():
    """A few curved foil pieces near the periphery, with the readout and prize kept clear."""
    import random
    rng = random.Random(9843)
    palette = [
        ((1, .54, .052), .68), ((1, .80, .36), .66), ((.008, .62, .56), .48), ((.82, .017, .041), .45)
    ]
    foil = [new_paint('Foil', rgb, .21, metal, Emission_Color=(*rgb, 1), Emission_Strength=.26,
                      Coat_Weight=.22) for rgb, metal in palette]
    # Coordinates on the 1200-wide close-up, relative to the upper crop boundary.
    places = [
        (24, 123, .78), (174, 146, .49), (1136, 84, 1.08), (821, 109, .72), (645, 184, .46),
        (77, 233, .52), (328, 334, .68), (968, 288, .57), (1088, 358, 1.32), (859, 374, .62),
        (223, 366, 1.13), (457, 301, .51), (589, 326, .48), (794, 321, .71), (1121, 217, .76),
        (85, 428, .68), (1019, 404, .64), (29, 567, 1.44), (1162, 520, .69), (61, 678, .68),
        (56, 795, .56), (1111, 696, .86), (1170, 841, 1.35), (979, 867, .71), (1110, 779, .54),
        (118, 1053, .58), (40, 981, .79), (1136, 954, .65), (1134, 1092, .83), (1061, 1175, .48),
        (22, 1183, 1.16), (197, 1162, .74), (886, 1114, .54), (1006, 1293, .90), (1146, 1284, .55),
        (39, 1333, .68), (146, 1416, 1.06), (354, 1362, .46), (801, 1291, .68), (1084, 1478, .60),
        (66, 1556, .60), (985, 1437, .44), (181, 1656, .56), (1135, 1627, .95),
    ]
    for x, y, scale in places:
        distance = rng.uniform(1.05, 1.32) if scale > 1 else rng.uniform(1.73, 2.50)
        units = distance * 1.068 / (2.64 * 1200)
        length = rng.uniform(31, 49) * scale * units
        width = rng.uniform(.28, .50) * length
        arc, twist = rng.uniform(-1.18, 1.18), rng.uniform(-1.6, 1.6)
        vertices, faces = [], []
        for j in range(13):
            t = j / 12 - .5
            for sign in (-1, 1):
                u = width * sign * .5
                vertices.append((u * math.cos(twist * t),
                                 length * arc * t * t + u * math.sin(twist * t), t * length))
            if j:
                k = j * 2
                faces.append((k - 2, k - 1, k + 1, k))
        obj = surface('Curled foil', vertices, faces, foil[rng.choice([0, 0, 0, 1, 1, 2, 2, 3])])
        obj.location = ((x - 600) * units, -3.005 + distance, 1.455 + (810 - y) * units)
        obj.rotation_euler = (rng.uniform(-.72, .72), rng.uniform(-1.5, 1.5), rng.uniform(-.95, .95))
        for f in obj.data.polygons:
            f.use_smooth = True


def composite(scene):
    tree = bpy.data.node_groups.new('Optical diffusion', 'CompositorNodeTree')
    scene.compositing_node_group = tree
    tree.interface.new_socket(name='Image', in_out='OUTPUT', socket_type='NodeSocketColor')
    output = tree.nodes.new('NodeGroupOutput')
    layers = tree.nodes.new('CompositorNodeRLayers')
    glow = tree.nodes.new('CompositorNodeGlare')
    glow.inputs['Type'].default_value = 'Fog Glow'
    glow.inputs['Quality'].default_value = 'High'
    glow.inputs['Size'].default_value = .62
    glow.inputs['Threshold'].default_value = 1.38
    glow.inputs['Strength'].default_value = .67
    glow.inputs['Saturation'].default_value = 1.27
    tree.links.new(layers.outputs['Image'], glow.inputs['Image'])
    tree.links.new(glow.outputs['Image'], output.inputs[0])


def setup(state, args, *, with_confetti=True):
    bpy.ops.wm.open_mainfile(filepath=str(MODEL), use_scripts=False)
    scene = bpy.context.scene
    scene.frame_set(STATES[state])
    render = scene.render
    cycles = scene.cycles
    if args.metal:
        prefs = bpy.context.preferences.addons['cycles'].preferences
        prefs.compute_device_type = 'METAL'
        devices = prefs.get_devices_for_type('METAL')
        if not any(d.type == 'METAL' for d in devices):
            raise RuntimeError('No Metal GPU found. Run again without --metal.')
        for d in devices:
            d.use = d.type == 'METAL'
        cycles.device = 'GPU'
    else:
        cycles.device = 'CPU'
    # Same close-up projection as render_frames.focus. Crop only outside the two shelves.
    scene.camera.data.sensor_fit = 'HORIZONTAL'
    scene.camera.data.sensor_width = 36 * 1.068 / 1.20
    render.resolution_x = args.width
    render.resolution_y = args.width * 5 // 2
    render.resolution_percentage = 100
    render.use_border = render.use_crop_to_border = True
    render.border_min_y, render.border_max_y = .20, .77
    render.border_min_x, render.border_max_x = 0, 1
    render.image_settings.file_format = 'PNG'
    render.image_settings.color_mode = 'RGB'
    render.image_settings.color_depth = '8'
    render.use_stamp = False
    render.film_transparent = False
    render.use_motion_blur = state == 'Spin'
    render.motion_blur_shutter = .79
    cycles.samples = args.samples
    cycles.use_adaptive_sampling = True
    cycles.adaptive_threshold = .018 if args.final else .038
    cycles.adaptive_min_samples = min(args.samples, 24 if args.final else 8)
    cycles.max_bounces, cycles.diffuse_bounces = 10, 4
    cycles.glossy_bounces = 5
    cycles.transmission_bounces = 7
    cycles.use_denoising = True
    cycles.seed = 42
    render.use_stamp_filename = False
    render.use_stamp_date = False
    render.use_stamp_time = False
    render.use_stamp_render_time = False
    scene.view_settings.view_transform = 'Khronos PBR Neutral'
    scene.view_settings.exposure = .11
    scene.camera.data.dof.use_dof = True
    scene.camera.data.dof.focus_distance = 2.705
    scene.camera.data.dof.aperture_fstop = 7.1
    finishes()
    # Only the bulbs chase during the spin. The shelves and cabinet stay lit until the win.
    light_room(state)
    food(state)
    glazing(state)
    trim()
    practicals(state)
    if state == 'Win' and with_confetti:
        confetti()
    composite(scene)
    return scene


def shoot(state, args):
    scene = setup(state, args)
    render = scene.render
    render.filepath = str(args.folder / (state + '.png'))
    print('Rendering', state, scene.frame_current, render.filepath, flush=True)
    bpy.ops.render.render(write_still=True)


def main():
    if not bpy.app.background:
        raise RuntimeError('Use background Blender to protect the open scene.')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--metal', action='store_true')
    parser.add_argument('--final', action='store_true')
    parser.add_argument('--samples', type=int)
    parser.add_argument('--width', type=int, help='Full width in pixels before the vertical crop.')
    parser.add_argument('--states', nargs='+', choices=STATES, default=list(STATES))
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    if args.width is not None and (args.width <= 0 or args.width % 40):
        parser.error('--width must be a positive multiple of 40 for an exact 40:57 crop')
    if args.samples is not None and args.samples < 1:
        parser.error('--samples must be positive')
    args.width = args.width or (1600 if args.final else 560)
    args.samples = args.samples or (192 if args.final else 14)
    args.folder = ROOT / ('Preview/Studio' if args.final else '.work/proofs')
    args.folder.mkdir(parents=True, exist_ok=True)
    for state in args.states:
        shoot(state, args)


if __name__ == '__main__':
    main()
