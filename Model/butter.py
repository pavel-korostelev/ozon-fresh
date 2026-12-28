"""Porcelain saucer, a diagonal slice of bread and a swirl of butter for the lower rack."""
from math import copysign, cos, exp, pi, sin

import bpy


def _loft(group, name, center, materials, profiles, steps=144):
    """Sweep closed sections from the underside up to the face, preserving material seams."""
    verts, faces, slots = [], [], []
    for section, (material, point) in enumerate(profiles):
        start = len(verts)
        for i in range(steps):
            verts.append(point(2 * pi * i / steps))
        if section == 0:
            faces.append(tuple(reversed(range(steps))))
            slots.append(material)
        else:
            for i in range(steps):
                a, b = start + i, start + (i + 1) % steps
                faces.append((a - steps, b - steps, b, a))
                slots.append(material)
    faces.append(tuple(range(start, start + steps)))
    slots.append(material)
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    for material in materials:
        mesh.materials.append(material)
    for face, slot in zip(mesh.polygons, slots):
        face.material_index = slot
        face.use_smooth = True
    mesh.update()
    ob = bpy.data.objects.new(name, mesh)
    ob.location = center
    group.objects.link(ob)
    return ob


def _saucer(group, rack_top, surface):
    glaze = surface('Plate • white glaze', 'FFFBF7', .215, coat=.35)
    gilt = surface('Plate • gold pinstripe', 'FFBD54', .186, .81, .3)
    # A flat foot rests on the wires. Keep the well flat under the entire slice.
    profile = [
        (.110, .010), (.133, .010), (.137, .009), (.139, .002), (.141, 0), (.151, 0),
        (.153, .002), (.155, .009), (.16, .010), (.218, .011), (.247, .012),
        (.268, .015), (.287, .021), (.304, .028), (.328, .041), (.334, .045),
        (.337, .049), (.337, .052), (.335, .054), (.333, .055), (.330, .055),
        (.328, .054), (.323, .052), (.305, .042), (.287, .033), (.269, .026),
        (.251, .022), (.235, .021), (.2, .021),
    ]
    rings = [(int(.330 <= r <= .335 and z > .05),
              lambda t, r=r, z=z: (r * cos(t), r * sin(t), z)) for r, z in profile]
    _loft(group, 'Plate • porcelain and gilt', (0, -.088, rack_top), [glaze, gilt], rings)


def _grain(material, scale, colors, pore_size, scored=False):
    """Object-space grain and air pockets. No image maps to relink."""
    nodes, links = material.node_tree.nodes, material.node_tree.links
    bsdf = nodes['Principled BSDF']
    coords = nodes.new('ShaderNodeTexCoord')
    coords.location = (-1050, 100)
    noise = nodes.new('ShaderNodeTexNoise')
    noise.location = (-825, 320)
    noise.inputs['Scale'].default_value = scale
    noise.inputs['Detail'].default_value = 4
    noise.inputs['Roughness'].default_value = .68
    links.new(coords.outputs['Object'], noise.inputs['Vector'])
    ramp = nodes.new('ShaderNodeValToRGB')
    ramp.location = (-550, 320)
    ramp.color_ramp.elements.remove(ramp.color_ramp.elements[1])
    for i, (stop, color) in enumerate(colors):
        element = ramp.color_ramp.elements.new(stop) if i else ramp.color_ramp.elements[0]
        element.position = stop
        element.color = tuple((b / 255) ** 2.2 for b in bytes.fromhex(color)) + (1,)
    links.new(noise.outputs['Fac'], ramp.inputs['Fac'])
    if scored:
        # Two broken, lightly baked streaks on the crust of the loaf.
        score = nodes.new('ShaderNodeAttribute')
        score.location = (-1050, 545)
        score.attribute_name = 'Baker scores'
        add = nodes.new('ShaderNodeMath')
        add.location = (-765, 545)
        add.operation = 'ADD'
        links.new(score.outputs['Fac'], add.inputs[0])
        links.new(noise.outputs['Fac'], add.inputs[1])
        links.new(add.outputs['Value'], ramp.inputs['Fac'])
    links.new(ramp.outputs['Color'], bsdf.inputs['Base Color'])
    cells = nodes.new('ShaderNodeTexVoronoi')
    cells.location = (-825, -135)
    cells.inputs['Scale'].default_value = 1 / pore_size
    links.new(coords.outputs['Object'], cells.inputs['Vector'])
    pores = nodes.new('ShaderNodeMapRange')
    pores.location = (-575, -135)
    pores.inputs['From Max'].default_value = .47
    pores.interpolation_type = 'SMOOTHERSTEP'
    links.new(cells.outputs['Distance'], pores.inputs['Value'])
    bump = nodes.new('ShaderNodeBump')
    bump.location = (-300, -135)
    bump.inputs['Strength'].default_value = .68
    bump.inputs['Distance'].default_value = pore_size * .40
    links.new(pores.outputs['Result'], bump.inputs['Height'])
    links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])


def _signed(x, power):
    return copysign(abs(x) ** power, x)


def _bread_point(t, radius, height, slope):
    # A split crust, gently flattened on one side, with a bias cut towards the viewer.
    c, s = cos(t), sin(t)
    radius *= 1 + .014 * sin(5*t) + .008 * sin(11*t) + .005 * cos(23*t) + .005 * sin(39*t)
    x = .232 * _signed(c, .77) * radius
    y = .143 * _signed(s, .88 if s > 0 else .60) * radius
    return x, y, height + slope * (.092*x + .139*y + .0019 * sin(18*t) * radius)


def _spread_point(t, r, lift):
    # Curl the two ends of the stroke around the broad, shallow hollow left by the blade.
    u = _signed(cos(t), .78) * r
    v = _signed(sin(t), .88) * r
    x = .192 * u
    y = .108 * v + .011 * sin(3*u) - .008 * u*u
    edge = exp(-((r - .835) / .095) ** 2)
    height = .123 + .092*x + .139*y - .009 * r**4
    height += edge * (.010 + .003 * sin(7*t) + .002 * sin(11*t))
    height += .013 * exp(-((u-.56)**2 + (v-.54)**2)/.049)
    # A nested pair of shallow arcs with fine knife lines on the return stroke.
    arc = v + .13 * sin(3*u) + .46 * v*u*u - .29 * u*u*u
    height += (.005 * exp(-((arc-.55)/.12)**2) + .003 * exp(-((arc+.63)/.145)**2)
               + (.00068 * sin(38*arc) + .00041 * sin(55*arc))*r) * (1-r**3)
    ripple = 1 + .025 * sin(6*t) + .014 * sin(13*t) + .011 * cos(20*t)
    return x*ripple, y*ripple, height + lift


def build(group, rack_top, surface):
    """Create the three editable parts and return the world-space landing point for the roe."""
    _saucer(group, rack_top, surface)
    crust = surface('Bread • caramel', 'C9782A', .59)
    crumb = surface('Bread • crumb', 'FFDE9F', .77)
    _grain(crust, 44, [(.27, '88360B'), (.47, 'AB5415'), (.65, 'D17D28'), (.82, 'FED390')], .008, True)
    _grain(crumb, 84, [(.31, 'D99C54'), (.49, 'FFD594'), (.68, 'FFF0C7')], .014)
    cuts = [
        (.855, .021, 0, 0), (.929, .021, 0, 0), (.978, .024, .04, 0), (.998, .031, .14, 0),
        (1, .045, .30, 0), (.998, .084, .78, 0), (.99, .096, .94, 0),
        (.977, .102, 1, 0), (.955, .104, 1, 0), (.945, .104, 1, 0),
        (.928, .104, 1, 1), (.90, .104, 1, 1), (.71, .104, 1, 1), (.03, .104, 1, 1),
    ]
    pos = (-.01, -.117, rack_top)
    rings = [(m, lambda t, r=r, h=h, s=s: _bread_point(t, r, h, s)) for r, h, s, m in cuts]
    bread = _loft(group, 'Bread • sliced bâtard', pos, [crust, crumb], rings)
    scores = bread.data.attributes.new('Baker scores', 'FLOAT', 'POINT')
    for v in bread.data.vertices:
        x, y, z = v.co
        x -= .23 * z
        value = exp(-((x+.116)/.023)**2) + .82 * exp(-((x-.133)/.018)**2)
        scores.data[v.index].value = .27 * value
        v.co.y *= 1 - .044 * value
    cream = surface('Butter • sweet cream', 'FFE282', .26, coat=.16)
    edge = [(.97, -.023), (1, -.011), (1.002, -.007), (.997, -.003), (.98, 0)]
    rings = [(0, lambda t, r=r, z=z: _spread_point(t, r, z)) for r, z in edge]
    rings.extend((0, lambda t, i=i: _spread_point(t, .98*i/60, 0)) for i in range(59, 0, -1))
    butter = _loft(group, 'Butter • knife swirls', pos, [cream], rings)
    butter.rotation_euler.z = bread.rotation_euler.z = .253
    return pos[0], pos[1], rack_top + _spread_point(0, 0, 0)[2]
