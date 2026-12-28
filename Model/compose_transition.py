"""Composite the 60 Hz Blender passes into silent H.264 rounds for the demo.

Run with Blender's Python (NumPy and OpenImageIO) after render_transition.py.
Requires ffmpeg on PATH. Pass --frames 73 135 304 for individual proof PNGs.
Use --replay to start on the winning row and the single bead on the butter.
"""
import argparse
import json
import math
from pathlib import Path
import subprocess

import numpy as np
import OpenImageIO as oiio


ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / '.work/motion'
PASSES = WORK / 'passes'
STUDIO = ROOT / 'Preview/Studio'
FPS = 60
WIDTH, HEIGHT = 1200, 1710
PULL, WIN, REST = 73, 217, 304
SETTLED = 356  # The lights have settled and the optional foil pass is over.
FIRST, END = 1, 391  # inclusive start and exclusive end
CASE_X, CASE_Y = 24, 288
ARM_X, ARM_Y = 948, 351
X0, Y0 = 145, 575
PRIZE_X, PRIZE_Y = 408, 1076


def read(name):
    image = oiio.ImageBuf(str(PASSES / (name + '.png')))
    if not image.read():
        raise RuntimeError(f'{name}: {image.geterror()}')
    return image.get_pixels(oiio.FLOAT)


def proof(path, pixels):
    image = oiio.ImageBuf(np.ascontiguousarray(pixels))
    assert image.write(str(path)), image.geterror()


def ease(t):
    t = min(1., max(0., t))
    return t * t * (3 - 2 * t)


def linear(c):
    return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)


def srgb(c):
    c = c.clip(0, 1)
    return np.where(c <= .0031308, 12.92 * c, 1.055 * c ** (1 / 2.4) - .055)


def over(dst, src, x=0, y=0):
    """Both inputs are premultiplied. Blender's alpha includes lens diffusion."""
    patch = dst[y:y + src.shape[0], x:x + src.shape[1]]
    patch *= 1 - src[:, :, 3:]
    patch += src[:, :, :dst.shape[2]]


def mix(a, b, t):
    if t >= 1:
        return b
    if t <= 0:
        return a
    return a * (1 - t) + b * t


class Drums:
    """Ray/cylinder intersection in Blender camera space, including shutter travel.

    Subtracting a black-stock pass from a white one isolates diffuse print lighting.
    The ray-traced glare and reflections stay fixed to the glass as the paper moves.
    """
    def __init__(self, rig, white, replay):
        self.phases = rig['phases']
        if replay:
            # Keep each drum's easing curve, shutter and landing time.
            # Run the printed strip from the tin at zero to the same final tin.
            start = np.asarray(self.phases[str(PULL)][1])
            end = np.asarray(self.phases[str(WIN)][1])
            self.phases = {f: (np.asarray(samples) - start) * end / (end - start)
                           for f, samples in self.phases.items()}
        strip = linear(read('strip'))
        h, w, _ = strip.shape
        self.height = h
        # Integrate the periodic texture along the shutter path, in linear light.
        repeated = np.tile(strip, (3, 1, 1))
        self.integral = np.concatenate((np.zeros_like(strip[:1]), repeated.cumsum(0, dtype=np.float64)))
        self.black = linear(read('black')[:, :, :3])
        self.window = np.s_[Y0-CASE_Y:Y0-CASE_Y+470, X0-CASE_X:X0-CASE_X+775, :3]
        self.diffuse = linear(white[self.window]) - self.black
        y, x = np.mgrid[Y0:Y0+470, X0:X0+775]
        f = rig['focal']
        dz = (810 - (y[:, 0] + .5)) / f
        self.reels = []
        for cx, cy, cz in rig['centers']:
            d, r = cy - rig['lens'][1], .253
            distance = (d - np.sqrt(r*r - (d*d-r*r)*dz*dz)) / (1 + dz*dz)
            # Convert from world position to the same UV seam as jackpot.drum.
            angle = np.arctan2(distance * dz, d - distance)
            pos = ((x + .5 - WIDTH/2) * distance[:, None] / f - cx) / .206 + .5
            v = (.5 / 8 - angle / math.tau) * h
            rows, cols = np.where((pos >= 0) & (pos < 1) & (abs(y-810) < 210)
                                  & (self.diffuse.max(axis=-1) > .018))
            u = (pos[rows, cols] * w - .5).clip(0, w - 1.01)
            ix = u.astype(np.int32)
            self.reels.append((rows, cols, ix, (u - ix).astype(np.float32)[:, None], v))

    def integral_at(self, y):
        i = y.astype(np.int32)
        t = (y - i)[:, None, None]
        return self.integral[i] * (1 - t) + self.integral[i + 1] * t

    def draw(self, cabinet, frame):
        window = cabinet[self.window]
        angles = np.asarray(self.phases[str(max(PULL, min(WIN, frame)))])
        for k, (row, col, ix, t, v) in enumerate(self.reels):
            a, mid, b = angles[:, k] * self.height / math.tau
            width = math.hypot(b - a, 1.98)
            y = (v - mid) % self.height + self.height
            paper = ((self.integral_at(y + width / 2) - self.integral_at(y - width / 2))
                     / width).astype(np.float32)
            ink = paper[row, ix] * (1 - t) + paper[row, ix+1] * t
            window[row, col] = srgb(self.black[row, col] + self.diffuse[row, col] * ink)


def shift(image, dx, dy):
    # Recoil is a translation of the cabinet as a unit, including its attached trim.
    x, y = math.floor(dx), math.floor(dy)
    if abs(dx - x) > .0001:
        image = mix(image, np.roll(image, 1, axis=1), dx - x)
    if abs(dy - y) > .0001:
        image = mix(image, np.roll(image, 1, axis=0), dy - y)
    return image, CASE_X+x, CASE_Y+y


def lamp_masks(rig):
    y, x = np.mgrid[336:336+685, 72:72+920]
    dist = np.full(y.shape, 1.e6)
    for u, v in rig['bulbs']:
        dist = np.minimum(dist, np.hypot(x + .5 - u, y + .5 - v))
    # Restrict the changing lens reflections to their immediate surrounds.
    mask = ((46 - dist) / 25).clip(0, 1) * ((1020 - y) / 8).clip(0, 1)
    return (mask*mask*(3 - 2*mask)).astype(np.float32)[:, :, None]


class Round:
    def __init__(self, replay=False):
        self.replay = replay
        self.rig = json.loads((PASSES / 'rig.json').read_text())
        states = ('Idle', 'Spin', 'Win')
        self.idle_room = read('Idle-room')[:, :, :3].copy()
        self.win_room = read('Win-room')[:, :, :3].copy()
        self.arms = [read(s + '-lever') for s in states]
        self.cases = [np.pad(read(s + '-case'), ((0, 0), (0, 30), (0, 0))) for s in states]
        self.drums = Drums(self.rig, self.cases[1], replay)
        self.banks = []
        mask = lamp_masks(self.rig)
        for bank in range(3):
            case = self.cases[1].copy()
            if bank != 1:
                area = case[336-CASE_Y:336-CASE_Y+685, 72-CASE_X:72-CASE_X+920]
                area += (read('lamps-%d' % bank) - area) * mask
            self.banks.append(case)
        self.reference = None
        y, x = np.mgrid[-48:49, -48:49]
        falloff = np.exp(-(x*x + y*y) / (2 * 18**2))
        self.glow = (falloff[:, :, None] * [1., .57, .17]).astype(np.float32)

    def pulse(self, cabinet, frame):
        if 21 < frame < 65:
            amount = .22 * math.sin(math.pi * (frame - 21) / 44)**2
        elif WIN < frame < 352:
            age = (frame - WIN) / FPS
            amount = .14 * (.5 + .5 * math.cos(15 * age - 1.8)) * ease((352-frame)/30)
        else:
            return
        for i, (x, y) in enumerate(self.rig['bulbs']):
            x, y = round(x) - CASE_X, round(y) - CASE_Y
            lens = cabinet[y-48:y+49, x-48:x+49, :3]
            scale = .12 if frame < PULL and i % 2 else 1.
            lens += self.glow * (amount * scale)

    def spinning(self, frame):
        step, sub = divmod(frame - PULL, 6)
        body = mix(self.banks[(step-1) % 3], self.banks[step % 3], ease((sub+1)/2)).copy()
        self.drums.draw(body, frame)
        return body

    def lever(self, frame):
        if 21 < frame < 65:
            return read('hint-%02d' % (22 - abs(43-frame)))
        if PULL < frame < 109:
            return read('pull-%03d' % frame)
        return self.arms[0] if frame <= PULL else mix(*self.arms[1:], ease((frame-WIN)/7.2))

    def payout(self, out, frame, opacity=1):
        if self.reference is None:
            self.reference = read('empty')[:, :, :3]
        prefix = 'drop' if frame < 272 else 'roe'
        current = read('%s-%03d' % (prefix, min(frame, REST)))[:, :, :3]
        patch = out[PRIZE_Y:PRIZE_Y+current.shape[0], PRIZE_X:PRIZE_X+current.shape[1]]
        # Preserve the static plate away from the bead, including the shelf rail.
        change = np.abs(current - self.reference).max(axis=-1, keepdims=True)
        weight = ((change - .024) / .062).clip(0, 1)
        patch += (current - patch) * (weight * opacity)

    def paint(self, frame, foil=True):
        if self.replay and frame <= PULL:
            frame = SETTLED
        previous_bead = 0
        if frame <= PULL:
            room, case = self.idle_room, self.cases[0]
        elif frame < WIN:
            t = ease((frame - PULL) / 11.4)
            origin = 2 if self.replay else 0
            # Reuse the exact same shelf and sandwich until the final stop.
            room = self.idle_room
            if self.replay:
                previous_bead = 1 - t
                room = mix(self.win_room, self.idle_room, t)
            case = mix(self.cases[origin], self.spinning(frame), t)
        elif frame <= WIN + 7:
            t = ease((frame - WIN) / 7.2)
            room = mix(self.idle_room, self.win_room, t)
            case = mix(self.spinning(WIN), self.cases[2], t)
        else:
            room, case = self.win_room, self.cases[2]
        out, cabinet = room.copy(), case.copy()
        arm = self.lever(frame)
        # Render the pivot and shaft together. Feather only the seam on the
        # stationary side of the chrome bearing, away from the chasing bulbs.
        joint = cabinet[ARM_Y-CASE_Y:ARM_Y-CASE_Y+arm.shape[0], ARM_X-CASE_X:]
        edge = ((np.arange(joint.shape[1], dtype=np.float32) - 25) / 18).clip(0, 1)
        joint += (arm[:, :joint.shape[1]] - joint) * edge[None, :, None]
        self.pulse(cabinet, frame)
        translation = self.rig['offsets'].get(str(frame), [0, 0])
        over(out, *shift(cabinet, *translation))
        if frame > 246:
            self.payout(out, frame)
        elif previous_bead:
            self.payout(out, REST, previous_bead)
        if foil and WIN < frame < SETTLED:
            foil_pass = oiio.ImageBuf(str(PASSES / ('burst-%03d.png' % frame)))
            if not foil_pass.read():
                raise RuntimeError(foil_pass.geterror())
            soft = oiio.ImageBufAlgo.resize(foil_pass, 'gaussian', 4.5,
                                            oiio.ROI(0, WIDTH, 0, HEIGHT, 0, 1, 0, 4), 4)
            foil = soft.get_pixels(oiio.FLOAT)
            # Recover the bright foil highlights after filtering the lens blur.
            foil[:, :, :3] *= 1.24
            over(out, foil)
        return (out * 255 + .5).clip(0, 255).astype(np.uint8)


def encode(scene):
    work = WORK / ('Ikorsk-Replay.mp4' if scene.replay else 'Ikorsk.mp4')
    command = ['ffmpeg', '-nostdin', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24',
               '-s', f'{WIDTH}x{HEIGHT}', '-r', str(FPS), '-i', 'pipe:0', '-an',
               '-vf', 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p',
               '-c:v', 'libx264', '-threads', '5', '-preset', 'fast', '-crf', '15',
               '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709',
               '-movflags', '+faststart', str(work)]
    with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
        previous = None
        for frame in range(PULL if scene.replay else FIRST, END):
            key = 1 if frame <= 21 or 65 <= frame <= PULL else min(frame, SETTLED)
            if previous != key:
                # SwiftUI launches confetti with the promo, after the payout.
                pixels = scene.paint(frame, foil=False)
                previous = key
            encoder.stdin.write(pixels)
            if frame % 30 == 0:
                print(frame, '/', END - FIRST, flush=True)
        encoder.stdin.close()
        if encoder.wait() != 0:
            raise RuntimeError('Encoding failed')
    target = STUDIO / work.name
    work.replace(target)
    print(target)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--frames', type=int, nargs='+')
    parser.add_argument('--replay', action='store_true')
    parser.add_argument('--no-foil', action='store_true', help='Omit confetti on individual proof frames.')
    args = parser.parse_args()
    scene = Round(args.replay)
    if args.frames:
        for i in args.frames:
            proof(WORK / ('frame-%03d.png' % i), scene.paint(i, not args.no_foil))
    else:
        encode(scene)
