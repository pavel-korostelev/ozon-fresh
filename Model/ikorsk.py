"""Lighting cues and the one-bead payout in the 60 fps fridge scene."""
from mathutils import Vector
import bpy


def change(socket, prop, idle, spin, prize):
    for frame, value in ((73, idle), (85, spin), (213, spin), (217, prize)):
        setattr(socket, prop, value)
        socket.keyframe_insert(data_path=prop, frame=frame)


def lighting(light, sky, lamp, liner, base):
    """Use the same lit states for the Blender timeline and the exported SwiftUI plates."""
    def cue(name, position, target, tint, diameter, powers):
        ob = light(name, position, target, powers[0], diameter, tint)
        change(ob.data, 'energy', *powers)
        return ob

    change(sky.inputs[1], 'default_value', .33, .09, .28)
    change(sky.inputs[0], 'default_value', (.41,.62,1,1), (.15,.36,1,1), (1,.74,.5,1))
    change(liner.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'],
           'default_value', .023, .004, .024)
    led = lamp.node_tree.nodes['Principled BSDF'].inputs
    change(led['Emission Color'], 'default_value', (.46,.92,1,1), (.09,.67,1,1), (1,.62,.22,1))
    change(led['Emission Strength'], 'default_value', 4, 3, 5)
    for name in ('Bulbs • vanilla', 'Bulbs • amber'):
        change(bpy.data.materials[name].node_tree.nodes['Principled BSDF'].inputs['Emission Strength'],
               'default_value', 1.65, 3.9, 8)
    for name in ('Bounce card', 'Softbox • left', 'Softbox • top'):
        data = bpy.data.objects[name].data
        e = data.energy
        change(data, 'energy', e*.76, e*.22, e*.63)
    for name in ('Jackpot • key', 'Jackpot • strip'):
        data = bpy.data.objects[name].data
        e = data.energy
        change(data, 'energy', e, e*.86, e*1.12)
    cue('Milk glass • top', (0,-.165,1.966), (0,.16,1.7), (.34,.69,1), .53, (1.22, .37, .045))
    cue('Shelf • cool fill', (0,-.84,1.48), (0,.1,1.42), (.26,.58,1), .81, (1.4, .58, .08))
    cue('Saucer • softbox', (-.12,-.22,base-.074), (-.01,-.13,.834), (1,.91,.72), .31, (.40,.32,.49))
    cue('Butter • rim', (-.11,.09,.968), (-.01,-.12,.845), (1,.96,.78), .265, (.68,.51,.84))
    cue('Pearl • glint', (.095,-.32,.985), (-.01,-.12,.875), (1,.9,.72), .064, (0,0,.32))
    cue('Crisper • fill', (.1,-.60,.986), (0,-.06,.782), (.48,.69,1), .38, (.59,.24,.14))
    cue('Winner • amber', (0,-.41,1.931), (0,.28,1.88), (1,.57,.17), .56, (.0,.0,3.8))
    cue('Winner • reward', (0,-.53,1.064), (0,-.145,.83), (1,.64,.26), .28, (0,0,.76))
    for side in (-1,1):
        cue('Plate • rim %d' % side, (side*.33,-.25,.931), (side*.53,.22,.85),
            (1,.57,.26), .22, (0,0,.37))
        for i,z in enumerate((base+.25, base+.62)):
            cue('Bulb bounce %d %d' % (side,i), (side*.39,-.382,z),
                (side*.54,-.22,z+.03), (1,.40,.04), .118, (.056,.19,.52))
        cue('Wings • warm %d' % side, (side*.4,-.14,1.46), (side*.54,.2,1.49),
            (1,.46,.12), .40, (0,0,.88))
        cue('Ambient blue %d' % side, (side*.25,-.46,1.84), (side*.54,.14,1.71),
            (.08,.47,1), .23, (.35,.28,0))


def payout(group, base, contact, surface, oval):
    """The pearl slides off the chute, drops between two wires, then bounces on butter."""
    jelly = surface('Roe • salmon jelly', 'FF4602', .083, .10, .96, .29)
    inputs = jelly.node_tree.nodes['Principled BSDF'].inputs
    inputs['Coat Roughness'].default_value = .055
    inputs['Transmission Weight'].default_value = .12
    inputs['Coat Weight'].default_value = .38
    nodes, links = jelly.node_tree.nodes, jelly.node_tree.links
    coords = nodes.new('ShaderNodeTexCoord')
    coords.location = (-860, -280)
    xyz = nodes.new('ShaderNodeSeparateXYZ')
    xyz.location = (-625,-280)
    ramp = nodes.new('ShaderNodeValToRGB')
    ramp.location = (-410, -280)
    ramp.color_ramp.elements[0].color = (1,.38,.008,1)
    ramp.color_ramp.elements[1].color = (.68,.012,.001,1)
    ramp.color_ramp.elements.new(.44).color = (1,.026,.004,1)
    links.new(coords.outputs['Generated'], xyz.inputs[0])
    links.new(xyz.outputs['Z'], ramp.inputs['Fac'])
    links.new(ramp.outputs[0], inputs['Emission Color'])
    links.new(ramp.outputs[0], inputs['Base Color'])
    bead = oval('Prize • salmon roe', (0, 0, 0), (0, 0, 0), jelly, group)
    highlight = surface('Roe • softbox glint', 'FFF9E6', .13, glow=2.5)
    for pos, size in (((-.38, -.77, .496), (.162, .064, .116)), ((-.055, -.826, .556), (.061,)*3)):
        glint = oval('Roe • catchlight', pos, size, highlight, group, -.32)
        glint.parent = bead
    start = Vector((-.051,-.368,base+.106))
    release = Vector((-.047,-.374,base+.081))
    landing = Vector(contact) + Vector((0,0,.024))
    first = landing + Vector((-.012, -.041, -.007))
    second = landing + Vector((-.003, -.012, -.002))
    for frame in range(246, 305):
        age = frame - 246
        size = min(1, age/5)
        squash = 0
        if age <= 9:
            t = age/9
            pos = start.lerp(release, t*t)
        elif age <= 30:
            t = (age-9)/21
            pos = release.lerp(first, t*t)
            # Stay centered over the slot until the bead has cleared the rack.
            pos.x = release.x + (first.x - release.x)*t**4
        elif age <= 46:
            t = (age-30)/16
            pos = first.lerp(second, t)
            pos.z += .046*4*t*(1-t)
        else:
            t = (age-46)/12
            pos = second.lerp(landing, t)
            pos.z += .010*4*t*(1-t)
        for hit, amplitude in ((30,.235),(46,.12)):
            squash += amplitude * max(0,1-abs(age-hit)/2.8)
        pos.z -= .022*squash
        bead.location = pos
        bead.scale = Vector((1+squash*.56,1+squash*.56,1-squash))*(size*.026)
        bead.keyframe_insert(data_path='location', frame=frame)
        bead.keyframe_insert(data_path='scale', frame=frame)
    return bead
