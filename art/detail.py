"""Paint game/paint/detail.png, one tileable height map per channel.

.tools/Blender.app/Contents/MacOS/Blender -b --factory-startup --python-exit-code 1 -P art/detail.py
R wood grain along U, G trowelled plaster and stone, B linen weave, A combed fur and straw along U.
"""
from pathlib import Path

import bpy
import numpy as np

N = 512
rng = np.random.default_rng(8)
x, y = np.meshgrid(np.arange(N)/N, np.arange(N)/N)
fx, fy = np.meshgrid(np.fft.fftfreq(N, 1/N), np.fft.fftfreq(N, 1/N))


def clouds(low, high, stretch=1., power=1.):
    """Noise between two frequencies. Built in frequency space, so it tiles."""
    f = np.hypot(fx*stretch, fy)
    keep = np.exp(-(np.maximum(low-f, 0)/low)**2*4-(np.maximum(f-high, 0)/high)**2*4)/np.maximum(f, 1)**power
    keep[0, 0] = 0
    field = np.fft.ifft2(np.fft.fft2(rng.normal(size=(N, N)))*keep).real
    return field/field.std()


def level(field, spread=.17):
    field = field-field.mean()
    return np.clip(.5+field/field.std()*spread, 0, 1)


def wood():
    # Rings wander slowly along the board, fine pores run with them.
    bend = y+.035*clouds(1, 4, 3.)
    rings = np.abs(((bend*9) % 1)*2-1)**1.7
    return level(rings*1.5+.55*clouds(14, 90, 14.)+.35*clouds(3, 20, 7.))


def plaster():
    strokes = clouds(3, 26, 1., 1.2)
    pits = np.minimum(clouds(30, 70, 1., .4)+1.1, 0)
    return level(strokes+1.3*pits+.22*clouds(60, 180, 1., 0))


def weave():
    n = 32
    u, v = x*n*2*np.pi+.25*clouds(2, 12), y*n*2*np.pi+.25*clouds(2, 12)
    over = np.sin(u/2)*np.sin(v/2) > 0
    return level(np.where(over, np.abs(np.sin(u/2)), np.abs(np.sin(v/2)))+.3*clouds(4, 60))


def comb():
    return level(clouds(10, 80, 9., .5)+.45*clouds(3, 14, 3.))


pixels = np.stack([wood(), plaster(), weave(), comb()], 2).astype(np.float32)
image = bpy.data.images.new("detail", N, N, alpha=True)
image.alpha_mode = 'CHANNEL_PACKED'
image.colorspace_settings.name = 'Non-Color'
image.pixels.foreach_set(pixels.ravel())
image.filepath_raw = str(Path(__file__).resolve().parent.parent/"game/paint/detail.png")
image.file_format = 'PNG'
image.save()
