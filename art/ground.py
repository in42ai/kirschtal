"""Paint game/terrain/ground.png, one tileable height map per channel.

.tools/Blender.app/Contents/MacOS/Blender -b --factory-startup --python-exit-code 1 -P art/ground.py
R combed turf, G chiselled rock, B cobblestones (joints are black), A crumbly earth with pebbles.
"""
from pathlib import Path

import bpy
import numpy as np

N = 1024
rng = np.random.default_rng(27)
x, y = np.meshgrid(np.arange(N)/N, np.arange(N)/N)
fx, fy = np.meshgrid(np.fft.fftfreq(N, 1/N), np.fft.fftfreq(N, 1/N))


def clouds(low, high, power=1.):
    """Noise between two frequencies. Built in frequency space, so it tiles."""
    f = np.hypot(fx, fy)
    keep = np.exp(-(np.maximum(low-f, 0)/low)**2*4-(np.maximum(f-high, 0)/high)**2*4)/np.maximum(f, 1)**power
    keep[0, 0] = 0
    field = np.fft.ifft2(np.fft.fft2(rng.normal(size=(N, N)))*keep).real
    return field/field.std()


def level(field, spread=.17):
    field = field-field.mean()
    return np.clip(.5+field/field.std()*spread, 0, 1)


def around(cx, cy, bx=0., by=0.):
    """Offsets to a centre on the torus, optionally from a bent grid."""
    return (x+bx-cx+.5) % 1-.5, (y+by-cy+.5) % 1-.5


def turf():
    """Overlapping brush strokes, later ones on top, each lit towards its tip."""
    out = np.zeros((N, N))
    for _ in range(5200):
        length, width = rng.integers(26, 62), rng.uniform(2.2, 5.)
        a = np.pi/2+rng.normal()*.75
        bend = rng.normal()*.012
        cx, cy = rng.integers(N, size=2)
        r = length//2+8
        v, u = np.mgrid[-r:r, -r:r]
        s, t = u*np.cos(a)+v*np.sin(a), -u*np.sin(a)+v*np.cos(a)
        t = t+bend*s*s
        k = np.clip(s/length+.5, 0, 1)
        body = (np.abs(s) < length/2) & (np.abs(t) < width*np.sqrt(np.clip(1-k*k, 0, 1)))
        tone = rng.uniform(.0, .35)+.62*k-.1*np.abs(t)/width
        iy, ix = (v+cy) % N, (u+cx) % N
        out[iy, ix] = np.where(body, tone, out[iy, ix])
    return level(out+.05*clouds(2, 7))


def facets(count, tilt, crease, bx, by):
    """Tilted planes in Voronoi cells, darkened where two of them meet."""
    near, second, plane = np.full((N, N), 9.), np.full((N, N), 9.), np.zeros((N, N))
    size = count**-.5
    for _ in range(count):
        dx, dy = around(*rng.random(2), bx, by)
        dx, dy = (dx+.25*dy)/size, dy*.66/size
        d = np.hypot(dx, dy)*rng.uniform(.86, 1.16)
        closer = d < near
        second = np.where(closer, near, np.minimum(second, d))
        a, k = rng.uniform(0, 2*np.pi), tilt*rng.uniform(.3, 1.)
        plane = np.where(closer, rng.normal()*.55+k*(dx*np.cos(a)+dy*np.sin(a)), plane)
        near = np.where(closer, d, near)
    return plane-crease*np.exp(-(second-near)/.05)


def rock():
    """Blunt facets that meet in creases, as if cut with a loop tool."""
    bx, by = .01*clouds(2, 9), .01*clouds(2, 9)
    return level(facets(46, 1.3, 1.5, bx, by)+.42*facets(330, 1.3, .8, bx, by)+.1*clouds(30, 200, .3))


def cobbles():
    rows, cols = 9, 8
    near, second, tone = np.full((N, N), 9.), np.full((N, N), 9.), np.zeros((N, N))
    bx, by = .006*clouds(3, 14), .006*clouds(3, 14)
    for j in range(rows):
        for i in range(cols):
            c = ((i+.5*(j % 2)+rng.uniform(-.2, .2))/cols, (j+rng.uniform(-.16, .16))/rows)
            dx, dy = around(*c, bx, by)
            d = (np.abs(dx*cols)**2.4+np.abs(dy*rows*1.02)**2.4)**(1/2.4)*rng.uniform(.93, 1.08)
            closer = d < near
            second = np.where(closer, near, np.minimum(second, d))
            tone = np.where(closer, rng.uniform(.62, 1.), tone)
            near = np.where(closer, d, near)
    gap = np.clip((second-near)/.42, 0, 1)
    dome = 1-(1-gap)**2.6
    return np.clip(dome*tone*(1-.16*near)+.03*clouds(20, 120, .4)*dome, 0, 1)


def earth():
    out = .5*clouds(3, 40, 1.)+.4*clouds(40, 200, .3)
    for _ in range(420):
        r = rng.uniform(.004, .017)*rng.uniform(.6, 1.)
        dx, dy = around(*rng.random(2))
        a = rng.uniform(0, np.pi)
        u, v = dx*np.cos(a)+dy*np.sin(a), (dy*np.cos(a)-dx*np.sin(a))*1.45
        d = np.hypot(u, v)/r
        out = np.where(d < 1, 1.1+1.5*np.sqrt(np.clip(1-d*d, 0, 1)), np.where(d < 1.35, out-1.3*(1.35-d)/.35, out))
    return level(out)


pixels = np.stack([turf(), rock(), cobbles(), earth()], 2).astype(np.float32)
image = bpy.data.images.new("ground", N, N, alpha=True)
image.alpha_mode = 'CHANNEL_PACKED'
image.colorspace_settings.name = 'Non-Color'
image.pixels.foreach_set(pixels.ravel())
image.filepath_raw = str(Path(__file__).resolve().parent.parent/"game/terrain/ground.png")
image.file_format = 'PNG'
image.save()
