"""Render the tool and tower icons and the app icon from the models the game uses.

.tools/Blender.app/Contents/MacOS/Blender -b --factory-startup --python-exit-code 1 -P art/icons.py [-- name...]
"""
import sys
from math import radians
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector as V

sys.path.insert(0, str(Path(__file__).resolve().parent))
names = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
sys.argv = sys.argv[:1]
import poster
from forms import rgb

GAME = Path(__file__).resolve().parent.parent/"game"
REST = ("Sockel", "Dampf", "Feuer", "Nadel")
# model, turn, camera height in degrees, parts to leave out, or the only ones to show
ICONS = {
    "muehle": ("muehle", 38, 14, REST, None), "gelee": ("gelee", 32, 16, REST, None),
    "besen": ("besen", 34, 14, REST, None), "brause": ("brause", 40, 14, REST, None),
    "bienenstock": ("bienenstock", 30, 12, REST, None), "eis": ("eis", 36, 14, REST, None),
    "chili": ("chili", 40, 12, REST, None), "box": ("box", 36, 12, REST, None),
    "ventilator": ("ventilator", 34, 10, REST, None), "banane": ("banane", 38, 14, REST, None),
    "kirsche": ("ernte", 62, 12, (), ("Kirsche",)), "graben": ("ernte", 150, 20, (), ("Spaten",)),
    "kern": ("ernte", 62, 12, (), ("Kern",)),
    # Marks the spot where the thieves would break through.
    "dieb": ("laeufer", -14, -6, (), ("Kopf",)),
}


def shoot(size):
    """The scene, framed by its own outline: RGBA, top row last."""
    scene = bpy.context.scene
    eye = scene.camera
    bpy.context.view_layer.update()
    points = np.concatenate([np.array([o.matrix_world @ V(c) for c in o.bound_box]) for o in scene.objects if o.type == 'MESH'])
    side, up = (np.array(eye.matrix_world.to_3x3() @ V(a)) for a in ((1, 0, 0), (0, 1, 0)))
    u, v = points@side, points@up
    back = np.array(eye.matrix_world.to_3x3() @ V((0, 0, 1)))
    eye.location = V(side*(u.min()+u.max())/2+up*(v.min()+v.max())/2+back*20)
    eye.data.ortho_scale = max(np.ptp(u), np.ptp(v))*1.02
    scene.render.resolution_x = scene.render.resolution_y = size
    out = Path(bpy.app.tempdir)/"icon.png"
    scene.render.filepath = str(out)
    bpy.ops.render.render(write_still=True)
    image = bpy.data.images.load(str(out))
    pixels = np.empty(size*size*4, np.float32)
    image.pixels.foreach_get(pixels)
    bpy.data.images.remove(image)
    return pixels.reshape(size, size, 4)


def trimmed(pixels, size, room):
    """Crop to what is visible and centre it in a square with some room around."""
    seen = pixels[:, :, 3] > .05
    rows, cols = np.flatnonzero(seen.any(1)), np.flatnonzero(seen.any(0))
    part = pixels[rows[0]:rows[-1]+1, cols[0]:cols[-1]+1]
    side = int(max(part.shape[:2])*(1+2*room))
    square = np.zeros((side, side, 4), np.float32)
    y, x = (side-part.shape[0])//2, (side-part.shape[1])//2
    square[y:y+part.shape[0], x:x+part.shape[1]] = part
    return square


def outlined(pixels, width, tone):
    """A drawn contour keeps small pictures readable on any button."""
    alpha = pixels[:, :, 3]
    n = len(alpha)
    r = int(np.ceil(width*n))
    wide = np.zeros_like(alpha)
    for dy in range(-r, r+1):
        for dx in range(-r, r+1):
            fade = np.clip(width*n+.5-np.hypot(dx, dy), 0, 1)
            if fade > 0:
                a = alpha[max(0, -dy):n-max(0, dy), max(0, -dx):n-max(0, dx)]*fade
                view = wide[max(0, dy):n-max(0, -dy), max(0, dx):n-max(0, -dx)]
                np.maximum(view, a, out=view)
    a = alpha[:, :, None]
    color = pixels[:, :, :3]*a+np.array(tone, np.float32)*(1-a)
    return np.concatenate([color, wide[:, :, None]], 2)


def save(pixels, path, size):
    n = len(pixels)
    image = bpy.data.images.new(path.stem, n, n, alpha=True)
    image.pixels.foreach_set(np.clip(pixels, 0, 1).astype(np.float32).ravel())
    image.scale(size, size)
    image.filepath_raw, image.file_format = str(path), 'PNG'
    image.save()
    bpy.data.images.remove(image)


def clear():
    for o in list(bpy.data.objects):
        if o.type == 'MESH':
            bpy.data.objects.remove(o)


def studio():
    scene = bpy.context.scene
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    world = scene.world = bpy.data.worlds.new("Studio")
    world.node_tree.nodes['Background'].inputs['Color'].default_value = (.8, .88, 1, 1)
    world.node_tree.nodes['Background'].inputs['Strength'].default_value = 1.
    for direction, energy, tone in (((.5, .7, -.75), 4.4, (1, .9, .75)), ((-.7, -.6, -.2), 3., (.75, .85, 1))):
        bpy.ops.object.light_add(type='SUN')
        sun = bpy.context.object
        sun.rotation_euler = V(direction).to_track_quat('-Z', 'Y').to_euler()
        sun.data.energy, sun.data.color, sun.data.angle = energy, tone, .2
    bpy.ops.object.camera_add()
    scene.camera = bpy.context.object
    scene.camera.data.type = 'ORTHO'
    scene.render.engine = 'CYCLES'
    prefs = bpy.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type = 'METAL'
    prefs.get_devices()
    for d in prefs.devices:
        d.use = d.type == 'METAL'
    scene.cycles.device, scene.cycles.samples, scene.cycles.use_denoising = 'GPU', 64, True
    scene.render.film_transparent = True
    scene.view_settings.view_transform = 'Khronos PBR Neutral'
    scene.view_settings.exposure = .1


def plate(size):
    """Rounded square with an evening glow behind the head."""
    y, x = np.mgrid[0:size, 0:size]/(size-1)*2-1
    d = np.hypot(*(np.maximum(np.abs(a)-.915+.46, 0) for a in (x, y)))-.46
    inside = np.clip(-d*size/2+.5, 0, 1)
    glow = np.exp(-((x/.95)**2+((y+.1)/.85)**2)*1.1)[:, :, None]
    color = np.array([.70, .10, .17])*(1-glow)+np.array([1, .80, .36])*glow
    rays = .5+.5*np.sin(np.arctan2(y+.15, x)*14)
    color = color*(1+.07*np.clip(np.sign(rays-.5)*4, -1, 1)*np.clip(np.hypot(x, y)*1.5-.3, 0, 1))[:, :, None]
    rim = np.clip(1-np.abs(d+.022)*size/2/(.012*size), 0, 1)[:, :, None]
    color = color*(1-rim)+np.array([1, .93, .74])*rim
    return np.concatenate([color, inside[:, :, None]], 2).astype(np.float32)


def portrait():
    """The app icon: Knödel, who only wants his cherries."""
    clear()
    poster.act("knoedel", (0, 0, 0), -14, 1, skip=("Hund", "Schale", "Decke", "ArmL", "ArmR", "PfoteL", "PfoteR"))
    poster.put("knoedel", (-1.8, -1.1, -.2), 0, 1, only=("Schale",))
    aim(4)
    n = 1024
    head = outlined(trimmed(shoot(n), 0, .04), .012, (.08, .18, .22))
    base = plate(n)
    # Larger than the plate: its lower edge cuts the bowl.
    k = int(n*1.26)
    image = bpy.data.images.new("Kopf", len(head), len(head), alpha=True, float_buffer=True)
    image.pixels.foreach_set(head.ravel())
    image.scale(k, k)
    head = np.empty(k*k*4, np.float32)
    image.pixels.foreach_get(head)
    drop, side = int(n*.3), (k-n)//2
    head = np.pad(head.reshape(k, k, 4)[drop:drop+n, side:side+n], ((0, max(0, n-k+drop)), (0, 0), (0, 0)))
    a = np.clip(head[:, :, 3:], 0, 1)
    base[:, :, :3] = base[:, :, :3]*(1-a)+head[:, :, :3]*a
    save(base, GAME/"icon.png", 512)


def aim(height, turn=0.):
    bpy.context.scene.camera.rotation_euler = (radians(90-height), 0, radians(turn))


if __name__ == "__main__":
    studio()
    ink = tuple(rgb("142d38"))
    ink = [12.92*c if c <= .0031308 else 1.055*c**(1/2.4)-.055 for c in ink]
    for name, (kind, turn, height, skip, only) in ICONS.items():
        if names and name not in names:
            continue
        clear()
        poster.put(kind, (0, 0, 0), turn, 1, skip=skip, only=only)
        aim(height)
        save(outlined(trimmed(shoot(512), 512, .05), .022, ink), GAME/f"icons/{name}.png", 128)
        print("ICON", name)
    if not names or "icon" in names:
        portrait()
