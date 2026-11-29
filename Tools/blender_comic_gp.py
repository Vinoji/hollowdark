"""Blender (5.2) motion comic with Grease Pencil effects: the opening pictures (Saved/IntroFinal/panel_NN.png) on planes in
front of an orthographic camera, animated zoom / pan / snap zooms, and hand-drawn Grease Pencil layers on top: rain, snow,
speed lines, impact bursts with a sound word, white flashes, ink-splash transitions; camera shake; subtitles in the
Hollowlight font (Permanent Marker), speaker name in red. Renders an MP4.

  blender -b --factory-startup -P Tools/blender_comic_gp.py -- [preview|full]

Screen space: the camera sees x -8..8, z -4.5..4.5 (16:9). Pictures sit at y 0, effects at y -2, text at y -3."""
import math
import os
import random
import sys

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.dirname(HERE)
PANELS = os.path.join(PROJ, "Saved", "IntroFinal")
FONT = os.path.join(PROJ, "Saved", "fonts_dl", "PermanentMarker-Regular.ttf")
OUT = os.path.join(PROJ, "Saved", "IntroGP")
MODE = (sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv and len(sys.argv) > sys.argv.index("--") + 1 else "preview")
FPS = 24
W, H = 8.0, 4.5
rnd = random.Random(7)

# ------------------------------------------------------------------------------------------------ the shots
# t = seconds.  zoom/focus: (start, end); focus = picture point (0-1) at the screen centre.
# fx: rain / snow.  events: (time, kind, args): snap (zoom, focus) | speed (dur, (x, y) screen centre) |
#     impact (word, (x, y)) | flash | shake (dur, strength)
# lines: (time, "NAME|text" or "narration")
PREVIEW = [
    dict(img=3, secs=5.5, zoom=(1.0, 1.12), focus=((0.5, 0.5), (0.45, 0.55)), fx="rain",
         lines=[(0.4, "They came for us in the rain.")],
         events=[(2.6, "snap", (1.75, (0.37, 0.53))), (2.6, "speed", (1.6, (0.0, 0.0))), (2.6, "flash", ()),
                 (2.6, "shake", (0.6, 0.25))],
         lines2=[(2.7, "BROTHER|Sister!")]),
    dict(img=5, secs=6.5, zoom=(1.55, 1.72), focus=((0.47, 0.6), (0.5, 0.62)), fx="snow",
         lines=[(0.5, "SISTER|Don't be scared."), (3.0, "SISTER|As long as you have this, I'm always with you.")]),
    dict(img=6, secs=5.5, zoom=(1.25, 1.35), focus=((0.6, 0.55), (0.65, 0.55)), fx=None,
         lines=[(0.4, "SISTER|Don't let go of the scarf!")],
         events=[(2.4, "snap", (1.8, (0.27, 0.58))), (2.4, "impact", ("SLAM!", (-4.6, 2.3))), (2.4, "flash", ()),
                 (2.4, "shake", (0.9, 0.4)), (2.4, "speed", (1.2, (0.0, 0.0)))],
         lines2=[(2.6, "BROTHER|SISTER!")]),
]
SHOTS = PREVIEW
WIPE = 6          # frames the ink splash takes to cover / uncover


# ------------------------------------------------------------------------------------------------ scene
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_EEVEE"
    sc.render.fps = FPS
    sc.render.resolution_x, sc.render.resolution_y = (1280, 720) if MODE == "preview" else (1920, 1080)
    sc.render.resolution_percentage = 100
    sc.view_settings.view_transform = "Standard"
    sc.render.film_transparent = False
    w = bpy.data.worlds.new("W")
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0, 0, 0, 1)
    sc.world = w
    cam = bpy.data.cameras.new("Cam")
    cam.type = "ORTHO"
    cam.ortho_scale = 2 * W
    co = bpy.data.objects.new("Cam", cam)
    co.location = (0, -20, 0)
    co.rotation_euler = (math.pi / 2, 0, 0)
    sc.collection.objects.link(co)
    sc.camera = co
    return sc, co


def emit_mat(name, color=(1, 1, 1, 1), image=None, alpha=1.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = color
    if image:
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = bpy.data.images.load(image)
        tex.interpolation = "Cubic"
        nt.links.new(tex.outputs["Color"], em.inputs["Color"])
    if alpha < 1.0:
        tr = nt.nodes.new("ShaderNodeBsdfTransparent")
        mix = nt.nodes.new("ShaderNodeMixShader")
        mix.inputs[0].default_value = alpha
        nt.links.new(tr.outputs[0], mix.inputs[1])
        nt.links.new(em.outputs[0], mix.inputs[2])
        nt.links.new(mix.outputs[0], out.inputs["Surface"])
        m.surface_render_method = "BLENDED"
    else:
        nt.links.new(em.outputs[0], out.inputs["Surface"])
    return m


def plane(name, mat, y):
    me = bpy.data.meshes.new(name)
    me.from_pydata([(-1, 0, -1), (1, 0, -1), (1, 0, 1), (-1, 0, 1)], [], [(0, 1, 2, 3)])
    me.uv_layers.new().data.foreach_set("uv", [0, 0, 1, 0, 1, 1, 0, 1])
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    ob.location.y = y
    bpy.context.scene.collection.objects.link(ob)
    return ob


def visible(ob, f0, f1):
    """Rendered only from frame f0 to f1 (inclusive)."""
    for f, hide in ((0, True), (f0, False), (f1 + 1, True)):
        ob.hide_render = hide
        ob.keyframe_insert("hide_render", frame=f)
        ob.hide_viewport = hide
        ob.keyframe_insert("hide_viewport", frame=f)


def place(ob, zoom, focus, f, interp="BEZIER"):
    lx = max(-(zoom - 1) * W, min((zoom - 1) * W, -(focus[0] - 0.5) * 2 * W * zoom))
    lz = max(-(zoom - 1) * H, min((zoom - 1) * H, (focus[1] - 0.5) * 2 * H * zoom))
    ob.location.x, ob.location.z = lx, lz
    ob.scale = (W * zoom, 1, H * zoom)
    ob.keyframe_insert("location", frame=f)
    ob.keyframe_insert("scale", frame=f)


# ------------------------------------------------------------------------------------------------ grease pencil
def gp_mat(name, stroke=None, fill=None):
    m = bpy.data.materials.new(name)
    bpy.data.materials.create_gpencil_data(m)
    g = m.grease_pencil
    g.show_stroke = stroke is not None
    if stroke:
        g.color = stroke
    g.show_fill = fill is not None
    if fill:
        g.fill_color = fill
    return m


class GP:
    """One Grease Pencil object; layers hold a drawing per animated frame (drawn 'on twos' like hand animation)."""
    def __init__(self, sc):
        self.data = bpy.data.grease_pencils.new("FX")
        self.ob = bpy.data.objects.new("FX", self.data)
        self.ob.location.y = -2
        sc.collection.objects.link(self.ob)
        self.mats = {}
        for name, st, fi in (("rain", (0.75, 0.85, 1.0, 0.55), None), ("snow", (1, 1, 1, 0.9), None),
                             ("speed", (1, 1, 1, 0.9), None), ("ink", (0, 0, 0, 1), (0, 0, 0, 1)),
                             ("white", (0, 0, 0, 1), (1, 1, 1, 1)), ("red", None, (0.86, 0.06, 0.04, 1)),
                             ("flash", None, (1, 0.98, 0.94, 1)), ("bar", None, (0, 0, 0, 0.6))):
            self.mats[name] = len(self.data.materials)
            self.data.materials.append(gp_mat("GP_" + name, st, fi))
        self.layers = {}

    def frame(self, layer, f):
        L = self.layers.get(layer)
        if L is None:
            L = self.layers[layer] = self.data.layers.new(layer)
            L.use_lights = False
        for fr in L.frames:
            if fr.frame_number == f:
                return fr.drawing
        return L.frames.new(f).drawing

    def clear(self, layer, f):
        self.frame(layer, f)

    def strokes(self, d, items):
        """items: list of (points [(x, z, radius)], material, cyclic)."""
        if not items:
            return
        base = len(d.strokes)
        d.add_strokes([len(p) for p, _, _ in items])
        for i, (pts, mat, cyc) in enumerate(items):
            s = d.strokes[base + i]
            s.material_index = self.mats[mat]
            s.cyclic = cyc
            s.fill_opacity = 1.0
            for p, (x, z, r) in zip(s.points, pts):
                p.position = (x, 0.0, z)
                p.radius = r
                p.opacity = 1.0
        d.tag_positions_changed()


def star(cx, cz, r_out, r_in, n, jitter, scale=1.0):
    pts = []
    for i in range(n * 2):
        a = i / (n * 2) * 2 * math.pi + 0.2
        r = (r_out if i % 2 == 0 else r_in) * (1 + rnd.uniform(-jitter, jitter)) * scale
        pts.append((cx + math.cos(a) * r * 1.25, cz + math.sin(a) * r, 0.05))
    return pts


def blob(r, n=28, seed=0):
    g = random.Random(seed)
    return [(math.cos(i / n * 2 * math.pi) * r * (1 + g.uniform(-0.18, 0.18)) * 1.3,
             math.sin(i / n * 2 * math.pi) * r * (1 + g.uniform(-0.18, 0.18)), 0.04) for i in range(n)]


# ------------------------------------------------------------------------------------------------ text
FONT_DATA = None


def text(sc, body, x, z, size, color, f0, f1, align="LEFT", y=-3.0):
    global FONT_DATA
    if FONT_DATA is None:
        FONT_DATA = bpy.data.fonts.load(FONT)
    cu = bpy.data.curves.new("T", "FONT")
    cu.body = body
    cu.font = FONT_DATA
    cu.size = size
    cu.align_x = align
    cu.materials.append(emit_mat("TM", color))
    ob = bpy.data.objects.new("T", cu)
    ob.location = (x, y, z)
    ob.rotation_euler = (math.pi / 2, 0, 0)
    sc.collection.objects.link(ob)
    visible(ob, f0, f1)
    return ob


def subtitle(sc, gp, line, f0, f1):
    who, _, say = line.partition("|") if "|" in line else ("", "", line)
    x0 = -W * 0.72
    # wrap at ~48 characters
    words, rows, cur = say.split(), [], ""
    for w_ in words:
        if len(cur) + len(w_) > 38:
            rows.append(cur)
            cur = w_
        else:
            cur = (cur + " " + w_).strip()
    rows.append(cur)
    zb = -H + 0.6
    for i, row in enumerate(reversed(rows)):
        text(sc, row, x0, zb + i * 0.68, 0.56, (1, 0.97, 0.92, 1) if who else (0.82, 0.87, 0.93, 1), f0, f1)
    top = zb + len(rows) * 0.68
    if who:
        text(sc, who.upper(), x0, top + 0.02, 0.4, (0.86, 0.06, 0.04, 1), f0, f1)
        top += 0.5
    x1, y0, y1 = W * 0.8, zb - 0.32, top + 0.12
    d = gp.frame("bar", f0)
    gp.strokes(d, [([(-x1, y0, 0.001), (x1, y0, 0.001), (x1, y1, 0.001), (-x1, y1, 0.001)], "bar", True)])
    gp.frame("bar", f1 + 1)


# ------------------------------------------------------------------------------------------------ build
def build():
    sc, cam = reset()
    gp = GP(sc)
    f = 1
    starts = []
    for si, s in enumerate(SHOTS):
        n = int(s["secs"] * FPS)
        f0, f1 = f, f + n - 1
        starts.append(f0)
        pic = plane("Pic%d" % si, emit_mat("PicM%d" % si, image=os.path.join(PANELS, "panel_%02d.png" % s["img"])), 0.0)
        visible(pic, f0, f1)
        place(pic, s["zoom"][0], s["focus"][0], f0)
        events = sorted(s.get("events", []), key=lambda e: e[0])
        snaps = [e for e in events if e[1] == "snap"]
        if snaps:
            t, _, (z, foc) = snaps[0]
            fs = f0 + int(t * FPS)
            frac = t / s["secs"]
            place(pic, s["zoom"][0] + (s["zoom"][1] - s["zoom"][0]) * frac,
                  tuple(a + (b - a) * frac for a, b in zip(s["focus"][0], s["focus"][1])), fs - 1)
            place(pic, z, foc, fs, "CONSTANT")   # the snap zoom: an instant cut in
            place(pic, z * 1.06, foc, f1)
        else:
            place(pic, s["zoom"][1], s["focus"][1], f1)
        # weather, drawn on twos
        if s.get("fx") == "rain":
            for k in range(f0, f1 + 1, 2):
                d = gp.frame("weather", k)
                items = []
                for _ in range(150):
                    x, z, ln = rnd.uniform(-W - 1, W), rnd.uniform(-H, H + 1.5), rnd.uniform(0.6, 1.4)
                    items.append(([(x, z, 0.012), (x + ln * 0.22, z - ln, 0.006)], "rain", False))
                gp.strokes(d, items)
            gp.clear("weather", f1 + 1)
        elif s.get("fx") == "snow":
            flakes = [(rnd.uniform(-W, W), rnd.uniform(-H, H), rnd.uniform(0.25, 0.7), rnd.uniform(0.02, 0.05), rnd.uniform(0, 6))
                      for _ in range(110)]
            for k in range(f0, f1 + 1, 2):
                t = (k - f0) / FPS
                d = gp.frame("weather", k)
                items = []
                for x, z, sp, r, ph in flakes:
                    zz = (z - sp * t + H) % (2 * H) - H
                    xx = x + math.sin(t * 0.8 + ph) * 0.35
                    items.append(([(xx, zz, r), (xx + 0.01, zz, r)], "snow", False))
                gp.strokes(d, items)
            gp.clear("weather", f1 + 1)
        # events
        for t, kind, args in events:
            fe = f0 + int(t * FPS)
            if kind == "speed":
                dur, (cx, cz) = args
                for k in range(fe, fe + int(dur * FPS), 2):
                    d = gp.frame("speed", k)
                    items = []
                    for _ in range(70):
                        a = rnd.uniform(0, 2 * math.pi)
                        r0 = rnd.uniform(3.2, 5.0)
                        ca, sa = math.cos(a) * 1.5, math.sin(a)
                        items.append(([(cx + ca * 12, cz + sa * 12, rnd.uniform(0.03, 0.09)),
                                       (cx + ca * r0, cz + sa * r0, 0.0)], "speed", False))
                    gp.strokes(d, items)
                gp.clear("speed", fe + int(dur * FPS))
            elif kind == "flash":
                for k, on in ((fe, True), (fe + 2, False)):
                    d = gp.frame("flash", k)
                    if on:
                        gp.strokes(d, [([(-W - 1, -H - 1, 0.01), (W + 1, -H - 1, 0.01), (W + 1, H + 1, 0.01), (-W - 1, H + 1, 0.01)], "flash", True)])
            elif kind == "impact":
                word, (cx, cz) = args
                for i, sc_ in enumerate((0.35, 1.2, 1.0, 1.0, 1.03, 1.0, 1.04, 1.0, 1.02, 1.0)):
                    d = gp.frame("impact", fe + i * 2)
                    gp.strokes(d, [(star(cx, cz, 2.3, 1.25, 13, 0.2, sc_), "white", True),
                                   (star(cx, cz, 1.6, 0.95, 11, 0.25, sc_), "red", True)])
                gp.clear("impact", fe + 22)
                t1 = text(sc, word, cx + 0.08, cz - 0.62, 1.25, (0, 0, 0, 1), fe + 1, fe + 21, "CENTER", -2.9)
                t2 = text(sc, word, cx, cz - 0.55, 1.25, (1, 0.97, 0.9, 1), fe + 1, fe + 21, "CENTER", -3.0)
                for ob in (t1, t2):
                    ob.rotation_euler = (math.pi / 2, math.radians(8), 0)
            elif kind == "shake":
                dur, amp = args
                for i in range(int(dur * FPS)):
                    decay = 1 - i / (dur * FPS)
                    cam.location = (rnd.uniform(-amp, amp) * decay, -20, rnd.uniform(-amp, amp) * decay)
                    cam.keyframe_insert("location", frame=fe + i)
                cam.location = (0, -20, 0)
                cam.keyframe_insert("location", frame=fe + int(dur * FPS))
        # subtitles: each line holds until the next one or the end of the shot
        lines = sorted(s.get("lines", []) + s.get("lines2", []))
        for i, (t, line) in enumerate(lines):
            a = f0 + int(t * FPS)
            b = (f0 + int(lines[i + 1][0] * FPS) - 1) if i + 1 < len(lines) else f1 - WIPE
            subtitle(sc, gp, line, a, b)
        f = f1 + 1
    # ink-splash transitions: a ragged black blob grows over the cut and shrinks away from it
    for si, fs in enumerate(starts[1:], 1):
        for i in range(WIPE * 2 + 1):
            k = fs - WIPE + i
            r = 11 * (1 - abs(i - WIPE) / WIPE) ** 0.7
            d = gp.frame("wipe", k)
            if r > 0.05:
                pts = blob(r, seed=si * 31 + i // 2)
                gp.strokes(d, [(pts, "ink", True)])
        gp.clear("wipe", fs + WIPE + 1)
    # fade out at the end
    end = f - 1
    sc.frame_start, sc.frame_end = 1, end
    for k in range(end - 11, end + 1):
        d = gp.frame("fade", k)
        a = (k - (end - 12)) / 12
        m = gp_mat("Fade%d" % k, None, (0, 0, 0, a))
        gp.mats["fade%d" % k] = len(gp.data.materials)
        gp.data.materials.append(m)
        gp.strokes(d, [([(-W - 1, -H - 1, 0.01), (W + 1, -H - 1, 0.01), (W + 1, H + 1, 0.01), (-W - 1, H + 1, 0.01)], "fade%d" % k, True)])
    # layer order: weather under speed lines under impacts; wipe and fade on top
    return sc


def render(sc):
    os.makedirs(OUT, exist_ok=True)
    if hasattr(sc.render.image_settings, "media_type"):
        sc.render.image_settings.media_type = "VIDEO"
    sc.render.image_settings.file_format = "FFMPEG"
    sc.render.ffmpeg.format = "MPEG4"
    sc.render.ffmpeg.codec = "H264"
    sc.render.ffmpeg.constant_rate_factor = "HIGH"
    sc.render.filepath = os.path.join(OUT, "intro_%s.mp4" % MODE)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "intro_%s.blend" % MODE))
    bpy.ops.render.render(animation=True)
    print("GP_COMIC_DONE", sc.render.filepath, sc.frame_end)


render(build())
