"""THE LOST MAZE launch teaser (MP4, 1920x1080, 30 fps, AAC), in the Hollowlight silhouette style, made in Blender:
  Life Glitch Toons logo video -> the Lost Maze story in silhouette comic shots (Saved/MazeTeaser/Raw, from
  Tools/make_maze_teaser_panels.py) -> LOST MAZE / NIGHTMARE MOUNTAIN -> COMING SOON - ON GOOGLE PLAY (text only).
  blender -b --factory-startup -P Tools/blender_maze_teaser.py -- [stills|full]   then render Saved/MazeTeaser/teaser.blend"""
import math
import os
import random
import sys
import wave

import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import make_intro_music as mm                                   # noqa: E402  (synth helpers: hit, taiko, reverb ...)

PICS = os.path.join(PROJ, "Saved", "MazeTeaser", "Raw")
ART = os.path.join(PROJ, "Saved", "title_art")
FONT = os.path.join(PROJ, "Saved", "fonts_dl", "PermanentMarker-Regular.ttf")
MUSIC = os.path.join(PROJ, "Saved", "IntroMusic")
LOGO_VIDEO = os.path.join(PROJ, "Content", "Movies", "LifeGlitchToons.mp4")
OUT = os.path.join(PROJ, "Saved", "MazeTeaser")
MODE = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv[:-1] else "full"
FPS = 30
W, H = 8.0, 4.5
rnd = random.Random(11)
C = (0.5, 0.5)

# ------------------------------------------------------------------------------------------------ the cut
# img, seconds, zoom (start, end), focus (start, end), lines [(t, text)], fx, impact time (flash + shake + speed lines)
import json                                                         # noqa: E402
VO = os.path.join(OUT, "vo")
VOI = json.load(open(os.path.join(VO, "lines.json")))
WHO = {"m": "MIA|", "l": "LEO|", "n": ""}


def say(t, lid):
    """A spoken line: (start in the shot, subtitle text, voice id)."""
    return (t, WHO[lid[0]] + VOI["text"][lid], lid)


SHOTS = [
    dict(img=1, secs=4.4, zoom=(1.0, 1.12), focus=(C, (0.48, 0.66)), lines=[say(0.5, "n1")]),
    dict(img=2, secs=3.8, zoom=(1.15, 1.3), focus=((0.5, 0.62), (0.5, 0.64)), lines=[say(0.3, "m1")]),
    dict(img=3, secs=3.6, zoom=(1.0, 1.12), focus=(C, (0.52, 0.4)), lines=[say(0.3, "n2")]),
    dict(img=3, secs=2.8, zoom=(1.9, 2.05), focus=((0.6, 0.66), (0.61, 0.64)), lines=[say(0.2, "m2")]),
    dict(img=4, secs=3.6, zoom=(1.0, 1.14), focus=(C, (0.52, 0.42)), lines=[say(0.6, "n3")], impact=0.0, music="villain"),
    dict(img=4, secs=1.8, zoom=(3.0, 3.3), focus=((0.52, 0.16), (0.52, 0.15)), lines=[], impact=0.2),
    dict(img=5, secs=3.0, zoom=(1.05, 1.2), focus=(C, (0.5, 0.52)), lines=[say(0.3, "m3")], impact=0.1),
    dict(img=6, secs=3.8, zoom=(1.0, 1.14), focus=(C, (0.55, 0.5)), lines=[say(0.4, "n4")]),
    dict(img=7, secs=4.0, zoom=(1.0, 1.25), focus=(C, (0.5, 0.7)), lines=[say(0.4, "l1")]),
    dict(img=8, secs=3.0, zoom=(1.1, 1.25), focus=((0.45, 0.6), (0.5, 0.6)), lines=[say(0.2, "n5")]),
    dict(img=9, secs=2.6, zoom=(1.1, 1.3), focus=((0.45, 0.6), (0.52, 0.62)), lines=[say(0.3, "l2")], impact=0.0),
]
for _s in SHOTS:                                                    # each shot lasts until its last line is spoken
    for _t, _txt, _lid in _s["lines"]:
        _s["secs"] = max(_s["secs"], _t + VOI["durs"][_lid] + 0.6)
TITLE_SECS = 9.0
DIP = 7                     # frames of the dip to black at each end of a shot


# ------------------------------------------------------------------------------------------------ helpers
def emit_mat(name, color=(1, 1, 1, 1), image=None, alpha_mask=False):
    """Emission material; returns (material, the node whose input 1 is the animated strength)."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = color
    k = nt.nodes.new("ShaderNodeMath")
    k.operation = "MULTIPLY"
    k.inputs[0].default_value = 1.0
    k.inputs[1].default_value = 1.0
    nt.links.new(k.outputs[0], em.inputs["Strength"])
    if image:
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = bpy.data.images.load(image)
        tex.interpolation = "Cubic"
        tex.extension = "CLIP"
        if alpha_mask:
            nt.links.new(tex.outputs["Alpha"], k.inputs[0])       # black background: transparent parts emit nothing
            if color == (1, 1, 1, 1):
                nt.links.new(tex.outputs["Color"], em.inputs["Color"])
        else:
            nt.links.new(tex.outputs["Color"], em.inputs["Color"])
    nt.links.new(em.outputs[0], out.inputs["Surface"])
    return m, k


def strength(k, f, v):
    k.inputs[1].default_value = v
    k.inputs[1].keyframe_insert("default_value", frame=f)


def fade(k, f0, f1, dip, peak=1.0, flash=False):
    strength(k, f0 - 1, 0.0)
    if flash:
        strength(k, f0, 3.5)
        strength(k, f0 + 5, peak)
    else:
        strength(k, f0 + dip, peak)
    strength(k, f1 - dip, peak)
    strength(k, f1, 0.0)


def plane(sc, name, mat, y, sx=1.0, sz=1.0):
    me = bpy.data.meshes.new(name)
    me.from_pydata([(-1, 0, -1), (1, 0, -1), (1, 0, 1), (-1, 0, 1)], [], [(0, 1, 2, 3)])
    me.uv_layers.new().data.foreach_set("uv", [0, 0, 1, 0, 1, 1, 0, 1])
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    ob.location.y = y
    ob.scale = (sx, 1, sz)
    sc.collection.objects.link(ob)
    return ob


def visible(ob, f0, f1):
    for f, hide in ((0, True), (f0, False), (f1 + 1, True)):
        ob.hide_render = hide
        ob.keyframe_insert("hide_render", frame=f)


def place(ob, zoom, focus, f):
    lx = max(-(zoom - 1) * W, min((zoom - 1) * W, -(focus[0] - 0.5) * 2 * W * zoom))
    lz = max(-(zoom - 1) * H, min((zoom - 1) * H, (focus[1] - 0.5) * 2 * H * zoom))
    ob.location.x, ob.location.z = lx, lz
    ob.scale = (W * zoom, 1, H * zoom)
    ob.keyframe_insert("location", frame=f)
    ob.keyframe_insert("scale", frame=f)


FONT_DATA = None


def text(sc, body, x, z, size, color, f0, f1, align="LEFT", y=-3.0, shadow=True, dip=5):
    global FONT_DATA
    if FONT_DATA is None:
        FONT_DATA = bpy.data.fonts.load(FONT)
    obs = []
    for sh in ((True, False) if shadow else (False,)):
        cu = bpy.data.curves.new("T", "FONT")
        cu.body = body
        cu.font = FONT_DATA
        cu.size = size
        cu.align_x = align
        cu.align_y = "BOTTOM"
        m, k = emit_mat("TM", (0, 0, 0, 1) if sh else color)
        cu.materials.append(m)
        ob = bpy.data.objects.new("T", cu)
        off = size * 0.06 if sh else 0.0
        ob.location = (x + off, y + (0.05 if sh else 0), z - off)
        ob.rotation_euler = (math.pi / 2, 0, 0)
        sc.collection.objects.link(ob)
        visible(ob, f0, f1)
        fade(k, f0, f1, dip)
        obs.append(ob)
    return obs


def subtitle(sc, line, f0, f1):
    who, say = line.split("|", 1) if "|" in line else ("", line)
    x0 = -W * 0.8
    rows, cur = [], ""
    for w_ in say.split():
        if len(cur) + len(w_) > 34:
            rows.append(cur)
            cur = w_
        else:
            cur = (cur + " " + w_).strip()
    rows.append(cur)
    zb = -H + 0.55
    for i, row in enumerate(reversed(rows)):
        text(sc, row, x0, zb + i * 0.72, 0.6, (1, 0.97, 0.92, 1), f0, f1)
    if who:
        text(sc, who.upper(), x0, zb + len(rows) * 0.72 + 0.05, 0.42, (1.0, 0.62, 0.2, 1), f0, f1)


# ------------------------------------------------------------------------------------------------ grease pencil
class GP:
    def __init__(self, sc):
        self.data = bpy.data.grease_pencils.new("FX")
        self.ob = bpy.data.objects.new("FX", self.data)
        self.ob.location.y = -2
        sc.collection.objects.link(self.ob)
        self.mats = {}
        for name, col in (("rain", (0.75, 0.85, 1.0, 0.5)), ("speed", (1, 1, 1, 0.85))):
            m = bpy.data.materials.new("GP_" + name)
            bpy.data.materials.create_gpencil_data(m)
            m.grease_pencil.color = col
            m.grease_pencil.show_fill = False
            self.mats[name] = len(self.data.materials)
            self.data.materials.append(m)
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

    def strokes(self, d, items):
        if not items:
            return
        base = len(d.strokes)
        d.add_strokes([len(p) for p, _ in items])
        for i, (pts, mat) in enumerate(items):
            s = d.strokes[base + i]
            s.material_index = self.mats[mat]
            for p, (x, z, r) in zip(s.points, pts):
                p.position = (x, 0.0, z)
                p.radius = r
                p.opacity = 1.0
        d.tag_positions_changed()


# ------------------------------------------------------------------------------------------------ build
def comic_scene():
    sc = bpy.context.scene                                        # the active scene, so frame_set animates it
    sc.name = "Comic"
    sc.render.engine = "BLENDER_EEVEE"
    sc.render.fps = FPS
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1920, 1080, 100
    sc.view_settings.view_transform = "Standard"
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
    gp = GP(sc)
    f = 1
    events = {"villain": None, "impacts": [], "title": None, "voice": []}
    for si, s in enumerate(SHOTS):
        n = int(s["secs"] * FPS)
        f0, f1 = f, f + n - 1
        if s.get("music") == "villain":
            events["villain"] = (f0 - 1) / FPS
        m, k = emit_mat("Pic%d" % si, image=os.path.join(PICS, "panel_%02d.png" % s["img"]))
        pic = plane(sc, "Pic%d" % si, m, 0.0)
        visible(pic, f0, f1)
        place(pic, s["zoom"][0], s["focus"][0], f0)
        place(pic, s["zoom"][1], s["focus"][1], f1)
        imp = s.get("impact")
        fade(k, f0, f1, DIP, flash=imp is not None and imp < 0.2)
        if imp is not None:
            fi = f0 + int(imp * FPS)
            events["impacts"].append((fi - 1) / FPS)
            if imp >= 0.2:
                strength(k, fi - 1, 1.0)
                strength(k, fi, 3.0)
                strength(k, fi + 5, 1.0)
            for i in range(14):                                   # shake
                a = 0.3 * (1 - i / 14)
                co.location = (rnd.uniform(-a, a), -20, rnd.uniform(-a, a))
                co.keyframe_insert("location", frame=fi + i)
            co.location = (0, -20, 0)
            co.keyframe_insert("location", frame=fi + 14)
            for kf in range(fi, min(f1, fi + 30), 2):              # speed lines
                d = gp.frame("speed", kf)
                items = []
                for _ in range(64):
                    a = rnd.uniform(0, 2 * math.pi)
                    r0 = rnd.uniform(3.6, 5.4)
                    ca, sa = math.cos(a) * 1.6, math.sin(a)
                    items.append(([(ca * 12, sa * 12, rnd.uniform(0.03, 0.08)), (ca * r0, sa * r0, 0.0)], "speed"))
                gp.strokes(d, items)
            gp.frame("speed", min(f1, fi + 30))
        if s.get("fx") == "rain":
            for kf in range(f0, f1 + 1, 2):
                d = gp.frame("rain", kf)
                items = []
                for _ in range(130):
                    x, z, ln = rnd.uniform(-W - 1, W), rnd.uniform(-H, H + 1.5), rnd.uniform(0.6, 1.4)
                    items.append(([(x, z, 0.012), (x + ln * 0.22, z - ln, 0.006)], "rain"))
                gp.strokes(d, items)
            gp.frame("rain", f1 + 1)
        for i, (t, line, lid) in enumerate(s["lines"]):
            a = f0 + int(t * FPS)
            if lid.startswith("n"):                               # only the narrator speaks; Leo and Mia are subtitles
                events["voice"].append(((a - 1) / FPS, lid))
            b = (f0 + int(s["lines"][i + 1][0] * FPS) - 1) if i + 1 < len(s["lines"]) else f1 - 2
            subtitle(sc, line, a, b)
        f = f1 + 1
    # title: black beat, LOST MAZE grows in, COMING SOON on an orange brush stroke, the studio line
    f += int(0.6 * FPS)
    t0 = f
    events["title"] = (t0 - 1) / FPS
    events["voice"].append(((t0 - 1) / FPS + 2.9, "n6"))
    t1 = t0 + int(TITLE_SECS * FPS)
    title = text(sc, "LOST MAZE", 0, 0.75, 1.9, (1, 0.97, 0.92, 1), t0, t1, "CENTER", -1.0, True, 4)
    for ob in title:                                              # it grows slowly
        for fr, k_ in ((t0, 0.94), (t1, 1.04)):
            ob.scale = (k_, k_, k_)
            ob.keyframe_insert("scale", frame=fr)
    text(sc, "NIGHTMARE MOUNTAIN", 0, -0.05, 0.62, (1.0, 0.69, 0.27, 1), t0 + 14, t1, "CENTER", -1.0, True, 8)
    c0 = t0 + int(2.4 * FPS)
    bm, bk = emit_mat("Brush", (1.0, 0.55, 0.12, 1), image=os.path.join(ART, "T_BrushStroke.png"), alpha_mask=True)
    BW = 4.7
    brush = plane(sc, "Brush", bm, -1.5, BW, BW * 170 / 1024)
    brush.location.z = -1.75
    visible(brush, c0, t1)
    fade(bk, c0, t1, 10)
    for fr, sx in ((c0, 0.4), (c0 + 8, BW)):                      # the stroke paints across
        brush.scale = (sx, 1, BW * 170 / 1024)
        brush.keyframe_insert("scale", frame=fr)
    text(sc, "COMING SOON", 0, -2.2, 0.95, (0.05, 0.04, 0.04, 1), c0 + 6, t1, "CENTER", -3.0, False, 10)
    text(sc, "ON GOOGLE PLAY", 0, -3.15, 0.5, (1, 0.97, 0.92, 1), c0 + 22, t1, "CENTER", -3.0, True, 10)
    text(sc, "A LIFE GLITCH TOONS GAME", 0, -4.05, 0.26, (0.6, 0.62, 0.68, 1), c0 + 36, t1, "CENTER", -3.0, False, 12)
    sc.frame_start, sc.frame_end = 1, t1 + 10
    return sc, events


def mix_audio(events, comic_secs, logo_secs):
    """One stereo track for the whole trailer (the logo video keeps its own sound strip)."""
    def load(name):
        with wave.open(os.path.join(MUSIC, name + ".wav")) as w:
            return np.frombuffer(w.readframes(w.getnframes()), np.int16).reshape(-1, 2).astype(np.float64) / 32768
    sorrow, villain = load("M_Sorrow"), load("M_Villain")
    SR = mm.SR
    n = int(comic_secs * SR)
    out = np.zeros((n, 2))

    def put(sig, at, gain=1.0, fade_in=0.0, fade_out=0.0, length=None):
        i = int(at * SR)
        sig = sig[: int(length * SR)] if length else sig
        sig = sig.copy()
        if fade_in:
            k = int(fade_in * SR)
            sig[:k] *= np.linspace(0, 1, k)[:, None]
        if fade_out:
            k = min(len(sig), int(fade_out * SR))
            sig[-k:] *= np.linspace(1, 0, k)[:, None]
        j = min(n, i + len(sig))
        out[i:j] += sig[: j - i] * gain

    vt, tt = events["villain"], events["title"]
    put(sorrow, 0.0, 0.8, 1.5, 1.2, length=vt + 0.6)
    loops = int(np.ceil((tt - vt) / (len(villain) / SR))) + 1
    put(np.concatenate([villain] * loops), vt, 0.85, 0.05, 0.4, length=tt - vt - 0.15)
    for t in events["impacts"]:
        put(np.stack([mm.taiko(1.2, 60, 1.0)] * 2, axis=1), t, 0.7)
    boom = np.stack([mm.hit(4.0)] * 2, axis=1)
    put(boom, tt, 1.3)
    put(np.stack([mm.taiko(1.5, 48, 1.0)] * 2, axis=1), tt, 0.8)
    put(sorrow, tt + 1.2, 0.45, 2.0, 2.5, length=comic_secs - tt - 1.2)
    duck = np.ones(n)
    for t, lid in events["voice"]:
        i0, i1 = int((t - 0.15) * SR), int((t + VOI["durs"][lid] + 0.25) * SR)
        duck[max(0, i0):min(n, i1)] = 0.38
    k = int(0.25 * SR)
    duck = np.convolve(duck, np.ones(k) / k, mode="same")
    out *= duck[:, None]
    for t, lid in events["voice"]:
        with wave.open(os.path.join(VO, lid + ".wav")) as w:
            v = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float64) / 32768
            vr = w.getframerate()
        v = np.interp(np.arange(int(len(v) * SR / vr)) * vr / SR, np.arange(len(v)), v)
        put(np.stack([v, v], axis=1), t, 1.15)
    out = mm.master(out, 0.9)
    pad = np.zeros((int(logo_secs * SR), 2))
    full = np.concatenate([pad, out])
    p = os.path.join(OUT, "teaser_audio.wav")
    with wave.open(p, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((np.clip(full, -1, 1) * 32767).astype(np.int16).tobytes())
    return p


def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    os.makedirs(OUT, exist_ok=True)
    comic, events = comic_scene()
    ed = bpy.data.scenes.new("Trailer")
    ed.render.fps = FPS
    ed.render.resolution_x, ed.render.resolution_y, ed.render.resolution_percentage = 1920, 1080, 100
    ed.view_settings.view_transform = "Standard"
    se = ed.sequence_editor_create()
    logo = se.strips.new_movie("StudioLogo", LOGO_VIDEO, 2, 1, fit_method="FIT")
    logo_frames = logo.frame_final_duration
    try:
        se.strips.new_sound("StudioLogoSound", LOGO_VIDEO, 3, 1)
    except Exception as e:                                        # noqa: BLE001
        print("no logo sound:", e)
    start = logo_frames + int(0.4 * FPS)
    cs = se.strips.new_scene("Comic", comic, 2, start)
    comic_frames = comic.frame_end
    audio = mix_audio(events, comic_frames / FPS, (start - 1) / FPS)
    se.strips.new_sound("Music", audio, 4, 1)
    ed.frame_start, ed.frame_end = 1, start + comic_frames - 1
    print("TRAILER frames", ed.frame_end, "seconds %.1f" % (ed.frame_end / FPS))
    return ed, comic, start


STILLS = [60, 330, 470, 580, 730, 900, 1100, 1210, 1340]


def render(ed, comic, start):
    if MODE == "stills":
        comic.render.image_settings.file_format = "PNG"
        for fr in STILLS:
            comic.frame_set(fr)
            comic.render.filepath = os.path.join(OUT, "still_%04d.png" % fr)
            bpy.ops.render.render(write_still=True)
        print("TRAILER_STILLS_DONE")
        return
    if hasattr(ed.render.image_settings, "media_type"):
        ed.render.image_settings.media_type = "VIDEO"
        ed.render.image_settings.file_format = "FFMPEG"
    ed.render.ffmpeg.format = "MPEG4"
    ed.render.ffmpeg.codec = "H264"
    ed.render.ffmpeg.constant_rate_factor = "HIGH"
    ed.render.ffmpeg.audio_codec = "AAC"
    ed.render.ffmpeg.audio_bitrate = 192
    ed.render.ffmpeg.audio_channels = "STEREO"
    ed.render.filepath = os.path.join(OUT, "LostMaze_Teaser_ComingSoon.mp4")
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "teaser.blend"))
    # render with:  blender -b Saved/Trailer/trailer.blend -S Trailer -a
    print("TRAILER_SAVED", ed.render.filepath)


render(*build())
