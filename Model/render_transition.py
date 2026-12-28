"""Render the animation passes for the standalone Икорск film in background Blender.

blender -b --factory-startup --disable-autoexec --python-exit-code 1 \
    --python Model/render_transition.py -- --metal
Run compose_transition.py with Blender's bundled Python to finish the MP4.
Completed passes are cached in .work/motion/passes. Use --force after a scene
change, optionally with --parts to rebuild just the affected passes.
"""
import argparse
import json
import math
from pathlib import Path
import sys
import types

import bpy
from bpy_extras.object_utils import world_to_camera_view

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'Model'))
import render_stills as studio

OUT = ROOT / '.work/motion/passes'
OUT.mkdir(exist_ok=True, parents=True)
WIDTH = 1200
# Top of the 40:57 crop in the original 1200 × 3000 projection.
TOP = 690
CASE = (24, 288, 1140, 1011)
PAPER = (145, 575, 775, 470)
ARM = (948, 351, 252, 831)
PRIZE = (408, 1076, 355, 460)


def setup(state):
    config = types.SimpleNamespace(width=WIDTH, samples=48, final=True, metal=args.metal)
    scene = studio.setup(state, config, with_confetti=False)
    scene.frame_set({'Idle': 73, 'Spin': 135, 'Win': 244}[state])
    render = scene.render
    render.use_persistent_data = True
    render.use_motion_blur = False
    render.image_settings.color_mode = 'RGBA'
    render.film_transparent = True
    scene.cycles.use_animated_seed = False
    scene.cycles.adaptive_threshold = .028
    scene.cycles.adaptive_min_samples = 12
    visible = {o for o in scene.objects if o.type in {'MESH', 'CURVE', 'FONT'}
               and not o.hide_render and o.visible_camera}
    cabinet = {o for group in scene.collection.children if group.name[:2] in ('05', '06', '07', '08')
               for o in group.objects if o in visible}
    cabinet.update(o for o in visible if o.name.startswith(
        ('Protective glass', 'Rolled socket', 'Hub inlay', 'Plinth piping', 'Brass fastener')))
    arm = set(scene.objects['LEVER  •  animate X'].children)
    room = visible - cabinet
    assert arm < cabinet and scene.objects['Prize • salmon roe'] in room
    return scene, visible, room, cabinet - arm, arm


def expose(visible, mask):
    for ob in visible:
        ob.visible_camera = ob in mask


def shoot(name, bounds, samples):
    path = OUT / (name + '.png')
    if path.exists() and not args.force:
        return
    sc = bpy.context.scene
    r = sc.render
    x, y, w, h = bounds
    # Keep a fractional margin against truncation by the float32 border settings.
    r.border_min_x, r.border_max_x = (x + .1) / WIDTH, min(1., (x + w + .1) / WIDTH)
    r.border_min_y = (3000 - TOP - y - h + .1) / 3000
    r.border_max_y = (3000 - TOP - y + .1) / 3000
    sc.cycles.samples = samples
    r.filepath = str(OUT / (name + '-writing.png'))
    print('Pass', name, bounds, samples, flush=True)
    bpy.ops.render.render(write_still=True)
    Path(r.filepath).replace(path)


def project(scene, pos):
    p = world_to_camera_view(scene, scene.camera, pos)
    return [p.x * 1200, (1 - p.y) * 3000 - TOP]


def lamps(scene):
    cx, _, cz = studio.CENTER
    return sorted((o for o in scene.objects if o.name.startswith(('Bulb • pearl', 'Bulb • amber'))),
                  key=lambda o: math.atan2(o.matrix_world.translation.z - cz,
                                           o.matrix_world.translation.x - cx))


def stock():
    """Two albedos let the compositor retain highlights on the stationary cover glass."""
    tree = bpy.data.materials['Printed paper • fruit and caviar'].node_tree
    atlas = next(n for n in tree.nodes if n.type == 'TEX_IMAGE')
    (OUT / 'strip.png').write_bytes(atlas.image.packed_file.data)
    link = atlas.outputs['Color'].links[0]
    color = tree.nodes.new('ShaderNodeRGB').outputs[0]
    color.default_value = (1, 1, 1, 1)
    tree.links.new(color, link.to_socket)
    return color


def plates(state):
    sc, visible, room, body, arm = setup(state)
    expose(visible, room)
    shoot(state + '-room', (0, 0, WIDTH, 1710), 52)
    expose(visible, body)
    if state == 'Spin':
        paper = stock()
    shoot(state + '-case', CASE, 64)
    expose(visible, body | arm)
    shoot(state + '-lever', ARM, 36)
    if state != 'Spin':
        return
    expose(visible, body)
    paper.default_value = (0, 0, 0, 1)
    shoot('black', PAPER, 40)
    paper.default_value = (1, 1, 1, 1)
    bulbs = lamps(sc)
    for bank in [0, 2]:
        for i, bulb in enumerate(bulbs):
            emission = studio.shader(bulb.active_material)['Emission Strength']
            emission.default_value = 13.5 if (i + bank) % 3 == 0 else .49
        shoot('lamps-%d' % bank, (72, 336, 920, 685), 28)


def motion():
    """Export the transforms and shutter samples from the real playback rig."""
    sc, *_ = setup('Idle')
    rig = sc.objects['JACKPOT  •  move machine']
    drums = [sc.objects[f'Drum {i}'] for i in range(1, 4)]
    assert sc.render.fps == 60 and sc.camera.data.sensor_fit == 'HORIZONTAL'
    focal = WIDTH * sc.camera.data.lens / sc.camera.data.sensor_width
    info = dict(focal=focal,
                bulbs=[project(sc, o.matrix_world.translation) for o in lamps(sc)],
                centers=[list(o.matrix_world.translation) for o in drums],
                lens=list(sc.camera.matrix_world.translation), phases={}, offsets={})
    assert len(info['bulbs']) == 25
    for frame in range(73, 242):
        sc.frame_set(frame)
        x, y = project(sc, rig.matrix_world.translation)
        if frame == 73:
            origin = x, y
        info['offsets'][frame] = [x - origin[0], y - origin[1]]
        if frame <= 217:
            values = []
            for t in (frame - .395, frame, frame + .395):
                sc.frame_set(int(t), subframe=t % 1)
                values.append([drum.rotation_euler.x for drum in drums])
            info['phases'][frame] = values
    (OUT / 'rig.json').write_text(json.dumps(info))


def arms():
    sc, visible, room, body, arm = setup('Idle')
    # The short invitation nudge in the demo precedes the pull.
    expose(visible, arm | body)
    handle = sc.objects['LEVER  •  animate X']
    handle.animation_data_clear()
    for i in range(1, 23):
        handle.rotation_euler.x = math.radians(12 + 16 * math.sin(math.pi * i / 44) ** 2)
        shoot('hint-%02d' % i, ARM, 24)
    idle = {o.name: (o.data.energy, tuple(o.data.color)) for o in sc.objects if o.type == 'LIGHT'}
    sc, visible, room, body, arm = setup('Spin')
    expose(visible, arm | body)
    sc.render.use_motion_blur = True
    anchor = sc.objects['JACKPOT  •  move machine']
    anchor.animation_data_clear()  # Cabinet recoil is applied to all passes at once.
    lamps = [(o.data, o.data.energy, tuple(o.data.color), *idle[o.name])
             for o in sc.objects if o.type == 'LIGHT']
    for frame in range(74, 109):
        sc.frame_set(frame)
        t = min(1., (frame - 73) / 11.4)
        t = t * t * (3 - 2 * t)
        for data, power, rgb, initial, tint in lamps:
            data.energy = initial + (power - initial) * t
            data.color = [a + (b - a) * t for a, b in zip(tint, rgb)]
        shoot('pull-%03d' % frame, ARM, 24)


def payout():
    """Trace the bead together with its transmission and moving contact shadow.

    The crop includes the chute and wire shelf. Matching reference frames let the
    compositor retain the full-resolution cabinet and bread outside the action.
    """
    sc, *_ = setup('Win')
    # In the app the drop is drawn over the front of the chute. Give it real
    # clearance in depth here so the brass doesn't hide the first half of the fall.
    bead = sc.objects['Prize • salmon roe']
    for frame in range(247, 271):
        sc.frame_set(frame)
        t = min(1., (frame - 246) / 9)
        forward = t * t * (3 - 2 * t)
        t = min(1., max(0., (frame - 262) / 9))
        inward = t * t * (3 - 2 * t)
        bead.location.y += (-.443 - bead.location.y) * forward * (1 - inward)
        bead.location.z += .012 * math.sin(math.pi * min((frame - 246) / 16, 1))**2
        bead.keyframe_insert(data_path='location', frame=frame)
        squeeze = math.exp(-((frame - 265.4) / 1.65)**2)
        bead.scale.y *= 1 - .25 * squeeze
        bead.scale.z *= 1 - .10 * squeeze
        bead.keyframe_insert(data_path='scale', frame=frame)
    sc.render.use_motion_blur = True
    sc.render.film_transparent = False
    sc.render.motion_blur_shutter = .54
    sc.frame_set(244)
    shoot('empty', PRIZE, 32)
    for frame in range(247, 272):
        sc.frame_set(frame)
        shoot('drop-%03d' % frame, PRIZE, 32)
    for frame in range(272, 305):
        sc.frame_set(frame)
        shoot('roe-%03d' % frame, PRIZE, 32 if frame != 304 else 64)


def celebration():
    """Launch curved pieces through the lens field, then tumble under gravity.

    Drag is lower while a strip travels edge first. Near the apex it turns,
    exposes the broad side and drifts at a slower terminal velocity.
    """
    import random
    from mathutils import Vector

    sc, *_ = setup('Win')
    # Keep only the softboxes and light cards in the flying foil pass. The
    # ribbons are all in front of the glass, defocused by the original lens.
    for ob in sc.objects:
        if ob.type in ('MESH', 'CURVE', 'FONT') and not ob.name.startswith('Photo strip'):
            ob.hide_render = True
    sc.compositing_node_group = None
    sc.cycles.use_denoising = False
    sc.cycles.use_adaptive_sampling = False
    sc.render.resolution_x, sc.render.resolution_y = 800, 2000
    sc.render.image_settings.compression = 28
    studio.confetti()
    sc.render.use_motion_blur = True
    sc.render.motion_blur_shutter = .73
    sc.cycles.max_bounces = 5
    sc.cycles.diffuse_bounces = 2
    sc.cycles.glossy_bounces = 3
    rng = random.Random(217)
    focal = WIDTH * sc.camera.data.lens / sc.camera.data.sensor_width
    pieces = [o for o in sc.objects if o.name.startswith('Curled foil')]
    assert len(pieces) == 44
    for original in pieces[::2]:
        chip = original.copy()
        sc.collection.objects.link(chip)
        chip.scale *= .66
        pieces.append(chip)
    for i, chip in enumerate(pieces):
        distance = chip.location.y + 3.005
        target = chip.location.x * focal / distance if i < 44 else rng.uniform(-610, 610)
        side = 1 if target > 0 else -1
        if abs(target) < 198:
            target = side * rng.uniform(182, 316)
        final_x = target * distance / focal
        delay = rng.uniform(.002, .14)
        v = rng.uniform(3.35, 5.85) - .55 * abs(target) / 600
        g, k = 9.81, 3.3
        apex = math.log1p(v * k / g) / k
        peak = (v - g * apex) / k
        fall = rng.uniform(7.5, 12.2)
        drift = rng.uniform(3., 5.1)
        spin = Vector([rng.uniform(-13, 13) for _ in range(3)])
        phase = rng.uniform(0, math.tau)
        rotation = Vector(chip.rotation_euler)
        for f in range(216, 362, 2):
            t = (f - 217) / 60 - delay
            travel = max(t, 0)
            if travel < apex:
                height = (v + g/k) * (1 - math.exp(-k * travel)) / k - g * travel / k
            else:
                q = travel - apex
                height = peak - g / fall * (q - (1 - math.exp(-fall * q)) / fall)
            separation = 1 - math.exp(-drift * travel)
            flutter = .013 * math.sin(phase + 10 * travel) * separation
            x = -.062 + (final_x + .062) * separation + flutter
            depth = 2.49 + (distance - 2.49) * (1 - math.exp(-2.6 * travel))
            chip.location = (x, -3.005 + depth, 1.455 + height + flutter * .38)
            chip.rotation_euler = rotation + spin * (travel * .42 + separation * .16)
            chip.keyframe_insert(data_path='location', frame=f)
            chip.keyframe_insert(data_path='rotation_euler', frame=f)
        birth = 217 + delay * 60
        scale = chip.scale.copy()
        for frame, size in [(birth, 0), (birth + 2.8, 1)]:
            chip.scale = scale * size
            chip.keyframe_insert(data_path='scale', frame=frame)
    for frame in args.frames or range(218, 356):
        sc.frame_set(frame)
        shoot('burst-%03d' % frame, (0, 0, WIDTH, 1710), 16)


def run():
    if 'rig' in args.parts:
        motion()
    for state in ['Spin', 'Win', 'Idle']:
        if state in args.parts:
            plates(state)
    if 'arm' in args.parts:
        arms()
    if 'prize' in args.parts:
        payout()
    if 'foil' in args.parts:
        celebration()


if __name__ == '__main__':
    if not bpy.app.background:
        raise RuntimeError('Run in background mode.')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--metal', action='store_true')
    parser.add_argument('--force', action='store_true')
    parts = ['Idle', 'Spin', 'Win', 'rig', 'arm', 'prize', 'foil']
    parser.add_argument('--parts', nargs='+', choices=parts, default=parts)
    parser.add_argument('--frames', type=int, nargs='+', help='Optional subset of foil frames.')
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    run()
