"""The miniature slot machine. Z is up, negative Y faces the customer."""
from math import cos, pi, radians, sin, sqrt
from pathlib import Path

import bpy


STOP_FRAMES = (169, 193, 217)
INITIAL = (3, 1, 7)  # cherries, lemon, carrot. Zero is the tin.
SYMBOLS = 8
CENTER_X = -.062
PAYLINE = .422
REEL_FRONT = -.365
FOCUS_WIDTH = 1.068
FOCUS_DISTANCE = 2.64


def mesh_object(group, name, vertices, faces, material):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vertices, [], faces)
    mesh.materials.append(material)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    group.objects.link(obj)
    return obj


def rounded(width, height, radius):
    for i, (sx, sz) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
        for j in range(13):
            t = pi / 2 * (i + j / 12)
            yield sx * (width / 2 - radius) + radius * cos(t), sz * (height / 2 - radius) + radius * sin(t)


def drum(group, pos, material, column):
    """UV-wrap a continuous strip on a cylinder with a horizontal axle."""
    name = 'Drum %d' % (column + 1)
    n = 256
    r = .253
    verts, faces, coords = [], [], []
    for i in range(n):
        phi = 2 * pi * i / n
        verts.extend([(x, -r * cos(phi), r * sin(phi)) for x in (-.103, .103)])
        a, b = i * 2, (i + 1) % n * 2
        faces.append((a, a + 1, b + 1, b))
        # The top row of the source strip is index zero. Increasing X rotation
        # moves the print down, exposing the next symbol from above.
        v = 1 - .5 / SYMBOLS + i / n
        coords.extend([(0, v), (1, v), (1, v + 1 / n), (0, v + 1 / n)])
    ob = mesh_object(group, name, verts, faces, material)
    ob.location = pos
    uv = ob.data.uv_layers.new(name='Paper strip')
    for loop, co in zip(uv.data, coords):
        loop.uv = co
    for f in ob.data.polygons:
        f.use_smooth = True
    start, end = INITIAL[column], STOP_FRAMES[column]
    for frame in range(80, end + 1):
        # A false stop on the carrot gives the last tin its own beat.
        finish = SYMBOLS * (2 + column)
        if column == 2:
            phase = start + (finish - 1 - start) * spin_progress(min(1, (frame - 80) / 101))
            u = max(0, (frame - 202) / 15)
            phase += u * u * (3 - 2 * u)
        else:
            phase = start + (finish - start) * spin_progress((frame - 80) / (end - 80))
        ob.rotation_euler.x = phase * 2 * pi / SYMBOLS
        ob.keyframe_insert(data_path='rotation_euler', index=0, frame=frame)
    return ob


def spin_progress(t):
    up, down = .12, .34
    area = 1 - (up + down) * .5
    if t < up:
        return .5 * t * t / up / area
    if t < 1 - down:
        return (t - up / 2) / area
    return 1 - .5 * (1 - t) ** 2 / down / area


def build(scene, base, collection, surface, place, bevel, box, cylinder, oval, light):
    shell = collection('05   Jackpot   •   case and trim')
    sign = collection('06   Jackpot   •   marquee')
    reels = collection('07   Jackpot   •   drums')
    lever = collection('08   Jackpot   •   lever')
    ruby = surface('Ruby • hard candy lacquer', 'CF0628', .213, .35, .55)
    wine = surface('Burgundy • sockets', '730B24', .31, .32, .39)
    brass = surface('Honey • gold plate', 'FFB438', .188, .83, .28)
    pale = surface('Champagne • piping', 'FFDC85', .155, .74, .25)
    chrome = surface('Lever • chrome', 'DFE7FA', .21, .84, .17)
    black = surface('Well • velvet', '291927', .37, .3)
    teal = surface('Arcade • peacock blue', '006568', .32, .24, .12)
    teal.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value = .18
    pearl = surface('Bulbs • vanilla', 'FFF2AA', .18, .12, .3, 2.5)
    amber = surface('Bulbs • amber', 'FF920E', .21, .23, .28, 1.5)
    white = surface('Sign • ivory face', 'FFF2BA', .27, .14, .27, .32)

    def xyz(x, y, z):
        return CENTER_X + x, y, base + z

    # A hidden cutter leaves room to turn even at the back of the casting.
    bpy.ops.mesh.primitive_cylinder_add(vertices=96, radius=.258, depth=.63,
                                       location=xyz(0, REEL_FRONT + .253, PAYLINE),
                                       rotation=(0, pi / 2, 0))
    bore = place(bpy.context.object, shell)
    bore.name = 'Drum clearance • cutter'
    bore.display_type = 'WIRE'
    bore.hide_render = True
    bore.hide_set(True)

    def hollow(ob):
        mod = ob.modifiers.new('Drum clearance', 'BOOLEAN')
        mod.operation, mod.object = 'DIFFERENCE', bore
        return ob

    def block(name, pos, size, r, paint):
        ob = box(name, xyz(*pos), size, r, paint, shell)
        if pos[1] + size[1]/2 > REEL_FRONT - .005 and pos[2] + size[2]/2 > PAYLINE - .258:
            hollow(ob)
        return ob

    def relief(name, contour, y, depth, material, fillet=.003, group=shell):
        n = len(contour)
        vs = [xyz(x, d, z) for d in [y, y + depth] for x, z in contour]
        fs = [tuple(range(n)), tuple(reversed(range(n, 2 * n)))]
        for i in range(n):
            j = (i + 1) % n
            fs.append((j, i, i + n, j + n))
        ob = mesh_object(group, name, vs, fs, material)
        if fillet:
            bevel(ob, fillet)
        return ob

    def bezel(name, outer, inner, y, depth, paint, radius):
        outside, inside = list(rounded(*outer)), list(rounded(*inner))
        n = len(outside)
        vs = [xyz(x, d, PAYLINE + z) for d in (y, y + depth)
              for ring in (outside, inside) for x, z in ring]
        fs = []
        for a, b in [(0, n), (n, 3*n), (3*n, 2*n), (2*n, 0)]:
            for i in range(n):
                j = (i + 1) % n
                fs.append((a+i, a+j, b+j, b+i))
        return hollow(bevel(mesh_object(shell, name, vs, fs, paint), radius))

    def star(x, y, z, size, group=sign):
        profile = []
        for i in range(10):
            t = pi / 2 + i * pi / 5
            r = size * (1 if i % 2 == 0 else .508)
            profile.append((x + r * cos(t), z + r * sin(t)))
        relief('Star • cushion cut', profile, y, .013, brass, size * .115, group)

    def bulb(x, y, z, size, warm=False):
        cylinder('Bulb • ferrule', xyz(x, y, z), size * 1.33, .009, brass, sign, (pi/2, 0, 0), .003)
        oval('Bulb • amber' if warm else 'Bulb • pearl', xyz(x, y - .005, z),
             (size, size * .72, size), amber if warm else pearl, sign)

    # Feet rest on the middle rack. The body leaves a slot behind the front
    # casting for the three independent paper-wrapped drums.
    for x in (-.248, .248):
        block('Foot • rubber', (x, -.077, .014), (.146, .493, .028), .013, black)
    block('Case • rear', (0, -.006, .364), (.756, .569, .676), .071, ruby)
    block('Plinth • shadow line', (0, -.067, .04), (.784, .631, .038), .017, wine)
    block('Plinth • bottom rail', (0, -.071, .064), (.808, .661, .04), .018, brass)
    block('Plinth • bullnose', (0, -.019, .137), (.801, .585, .137), .036, ruby)
    block('Top • curved shoulders', (0, -.065, .645), (.784, .622, .114), .053, ruby)
    bezel('Case • front casting', (.790, .558, .070), (.605, .352, .028), -.376, .175, ruby, .024)
    bezel('Case • gold line', (.771, .521, .058), (.759, .509, .052), -.382, .011, brass, .0028)
    bezel('Window • brass outer lip', (.688, .427, .049), (.625, .377, .025), -.396, .096, brass, .012)
    bezel('Window • champagne highlight', (.665, .406, .037), (.645, .386, .029), -.401, .017, pale, .004)
    bezel('Window • inside gasket', (.641, .389, .033), (.615, .362, .022), -.389, .105, black, .005)
    for x in (-.1035, .1035):
        block('Window • divider', (x, -.342, PAYLINE), (.014, .087, .38), .006, brass)
        block('Window • rim', (x, -.385, PAYLINE), (.006, .008, .375), .0029, pale)
    for side in (-1, 1):
        for i in (-3, -2, -1, 1, 2, 3):
            bulb(side * .362, -.381, PAYLINE + i * .054, .0125, abs(i) == 2)
        triangle = [(side * x, PAYLINE + z) for x, z in ((.369, -.023), (.369, .023), (.332, 0))]
        relief('Payline • pointer', triangle[::side], -.406, .026, pale, .004)

    # An arched, pinstriped marquee. The gold extrusion and inset letter faces
    # follow the same crown, with shallow slopes so the lettering stays legible.
    def crown(x):
        return sqrt(.855 ** 2 - x * x) - .855

    def arch(width, top, bottom):
        return [(width, bottom)] + [(x, top + crown(x)) for x in
                [width * (1 - i / 40) for i in range(81)]] + [(-width, bottom)]

    hollow(relief('Marquee • rolled shell', arch(.371, .836, .630), -.379, .421, ruby, .022, sign))
    relief('Marquee • brass border', arch(.359, .822, .631), -.390, .044, brass, .011, sign)
    relief('Marquee • enamel inlay', arch(.347, .811, .643), -.397, .022, teal, .008, sign)
    font = bpy.data.fonts.load(str(Path(__file__).resolve().parents[1] / 'OzonFresh/Fonts/Onest.ttf'))
    font.pack()
    for i, ch in enumerate('ИКОРСК'):
        x = (i - 2.5) * .083
        for depth, color, y, dz, weight in ((.006, wine, -.4, -.005, .005),
                                           (.003, brass, -.41, 0, .0039),
                                           (.002, white, -.415, .002, .002)):
            data = bpy.data.curves.new('Marquee • ' + ch, 'FONT')
            data.body, data.font = ch, font
            data.align_x, data.align_y = 'CENTER', 'CENTER'
            data.size, data.extrude, data.offset = .112, depth, weight
            data.bevel_depth, data.bevel_resolution = .00125, 3
            ob = bpy.data.objects.new(data.name, data)
            ob.location = xyz(x, y, .713 + crown(x) * .52 + dz)
            ob.rotation_euler = (pi/2, x * .61, 0)
            ob.scale.x = .84
            place(ob, sign, color)
    for i in range(-6, 7):
        x = i * .050
        bulb(x, -.401, .786 + crown(x), .0108, i % 2)
    for side in (-1, 1):
        star(.299 * side, -.416, .682, .036)
        for i in range(2):
            block('Apron • wing', (side * .226, -.388, .201 - i * .022),
                  (.19 - i * .066, .018, .009), .0042, brass)
    block('Apron • surround', (0, -.388, .191), (.245, .037, .076), .021, brass)
    block('Apron • enamel', (0, -.407, .191), (.232, .015, .062), .015, teal)
    for i in (-1, 0, 1):
        star(.065 * i, -.422, .191, .023 if i else .027, shell)

    # Flared metal payout chute with a recessed, dark interior.
    def throat(width, height, radius, depth):
        return [xyz(x * (1 - 2.05*z), depth, .103+z)
                for x, z in rounded(width, height, radius)]
    rings = [throat(.212, .100, .017, -.379), throat(.212, .100, .017, -.408),
             throat(.189, .080, .012, -.411), throat(.172, .066, .01, -.337)]
    n = len(rings[0])
    faces = [(a+i, a+(i+1)%n, a+n+(i+1)%n, a+n+i)
             for a in range(0, n*3, n) for i in range(n)]
    bevel(mesh_object(shell, 'Payout • rolled brass', sum(rings, []), faces, brass), .003)
    mesh_object(shell, 'Payout • recess', rings[-1], [tuple(range(n))], black)
    block('Payout • floor', (0, -.381, .065), (.196, .081, .009), .004, pale)
    for side in (-1, 1):
        block('Plinth • lacquer', (side * .244, -.335, .125), (.307, .106, .129), .026, ruby)

    texture = bpy.data.images.load(str(Path(__file__).resolve().parents[1] / '.work/symbols/Reel.png'))
    texture.pack()
    paper = surface('Printed paper • fruit and caviar', 'FFFEF5', .45)
    nodes = paper.node_tree.nodes
    atlas = nodes.new('ShaderNodeTexImage')
    atlas.image, atlas.location = texture, (-480, 280)
    shader = nodes['Principled BSDF']
    matte = nodes.new('ShaderNodeVectorMath')
    matte.operation = 'SCALE'
    matte.inputs['Scale'].default_value = .36
    matte.location = (-240, 280)
    paper.node_tree.links.new(atlas.outputs['Color'], matte.inputs[0])
    paper.node_tree.links.new(matte.outputs[0], shader.inputs['Base Color'])
    paper.node_tree.links.new(atlas.outputs['Color'], shader.inputs['Emission Color'])
    shader.inputs['Emission Strength'].default_value = .52
    shader.inputs['Specular IOR Level'].default_value = .072
    nodes.active = atlas
    cylinder('Drum axle', xyz(0, REEL_FRONT + .253, PAYLINE), .015, .669, chrome, reels, (0, pi/2, 0))
    for i in range(3):
        drum(reels, xyz((i - 1) * .207, REEL_FRONT + .253, PAYLINE), paper, i)

    # A separate shaft, pivot and ball. Positive X rotation pulls the handle
    # toward the player, foreshortening the rod on its way down.
    hinge = bpy.data.objects.new('LEVER  •  animate X', None)
    lever.objects.link(hinge)
    hinge.empty_display_size = .055
    hinge.location = xyz(.472, -.209, .352)
    for x, r, length, mat in ((.395, .092, .047, wine), (.42, .075, .046, brass),
                               (.463, .052, .082, chrome), (.499, .043, .023, brass)):
        cylinder('Lever • bearing', xyz(x, -.209, .352), r, length, mat, lever, (0, pi/2, 0), .009)
    for z, r, length, mat in ((.187, .0175, .280, chrome), (.063, .026, .044, brass),
                               (.295, .024, .035, brass)):
        rod = cylinder('Lever • shaft', (0, 0, z), r, length, mat, lever, rounding=.005)
        rod.parent = hinge
    ball = oval('Lever • cherry', (0, 0, .353), (.066,) * 3, ruby, lever)
    ball.parent = hinge
    for frame, angle in ((73, 12), (85, 104), (88, 104), (104, 8), (109, 12)):
        hinge.rotation_euler.x = radians(angle)
        hinge.keyframe_insert(data_path='rotation_euler', index=0, frame=frame)

    # Move or scale the assembled toy from one origin without disturbing
    # either the drum keyframes or the local pivot of the lever.
    anchor = bpy.data.objects.new('JACKPOT  •  move machine', None)
    anchor.empty_display_type = 'CUBE'
    anchor.empty_display_size = .06
    anchor.location = xyz(0, REEL_FRONT + .253, 0)
    shell.objects.link(anchor)
    bpy.context.view_layer.update()
    for group in (shell, sign, reels, lever):
        for part in group.objects:
            if part != anchor and not part.parent:
                part.parent = anchor
                part.matrix_parent_inverse = anchor.matrix_world.inverted()

    # Brief recoil on the pull, then two diminishing hops on payout.
    rest = anchor.location.copy()
    for frame, x in ((73,0), (80,-.003), (83,.002), (87,-.001), (91,0)):
        anchor.location.x = rest.x + x
        anchor.keyframe_insert(data_path='location',index=0,frame=frame)
    for i in range(25):
        u = i/16 if i <= 16 else (i-16)/8
        anchor.location.z = rest.z + 4*u*(1-u)*(.019 if i <= 16 else .0035)
        anchor.keyframe_insert(data_path='location',index=2,frame=217+i)

    light('Jackpot • key', (-.69, -1.28, 1.89), xyz(0, -.38, .3), 2.45, .44, (1, .89, .77))
    light('Jackpot • strip', (.61, -1.23, 1.69), xyz(0, -.38, .3), 1.1, .32, (.78, .94, 1))
