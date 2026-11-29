"""Import the opening pictures (Saved/IntroFinal/panel_NN.png: the user's art, originals copied in Saved/IntroArt) to
/Game/Intro/Panels and build /Game/Intro/Comic/DA_IntroComic (UHollowComicAsset) with the story lines, timing, motion and
sounds. Run in the editor through Tools/ue_run.py."""
import unreal

EAL = unreal.EditorAssetLibrary
AT = unreal.AssetToolsHelpers.get_asset_tools()
SRC = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()) + "IntroComic/"   # game renders, comic-styled by Tools/intro_comicify.py
DEST = "/Game/Intro/ComicPanels"
NUM_PICS = 23
DA = "/Game/Intro/Comic/DA_IntroComic"
V2 = unreal.Vector2D

# Lines: "NAME|words" = spoken (name in red over the line); plain = the boy narrating. One at a time as bottom subtitles.
# Each shot is a camera move on one of the 7 pictures: img, secs, zoom (start, end), focus (start, end) = the picture
# point (0-1) kept at the screen centre (clamped so the picture always fills the screen), shake, snd (looping bed).
def S(img, secs, zoom, focus, lines, snd=("S_Wind", 0.4), shake=0.0, fx="None", tint=(1, 1, 1), cut="Fade", sfx=None):
    return dict(img=img, secs=secs, zoom=zoom, focus=focus, lines=lines, snd=snd, shake=shake, fx=fx, tint=tint, cut=cut, sfx=sfx)

# fx: None / Rain / Snow / Dust / Alarm;  cut: Fade / Slide / Flash;  sfx: (word, time, (x, y) screen 0-1, sound)
C = (0.5, 0.5)
RAIN = (0.75, 0.85, 1.0)
PLAN = [
    # 1 the last peaceful day
    S(1, 6.5, (1.0, 1.12), (C, (0.45, 0.62)), ["We had nothing. Only each other."], ("S_Wind", 0.3)),
    S(2, 6.5, (1.5, 1.65), ((0.4, 0.72), (0.42, 0.74)), ["My sister always took care of me."], ("S_Wind", 0.3)),
    S(2, 5.0, (1.9, 2.0), ((0.74, 0.62), (0.74, 0.6)), ["Our guardian just watched."], ("S_Wind", 0.3)),
    # 2 the betrayal
    S(3, 6.0, (1.05, 1.15), (C, (0.62, 0.6)), ["That night, he met a stranger."], ("S_Wind", 0.5), fx="Rain", tint=RAIN, cut="Slide"),
    S(3, 5.0, (2.0, 2.15), ((0.73, 0.64), (0.75, 0.64)), ["...and sold us."], ("S_Wind", 0.5), fx="Rain", tint=RAIN),
    S(4, 6.0, (1.2, 1.35), ((0.3, 0.6), (0.26, 0.64)), ["We were asleep when the lights came."], ("S_Wind", 0.45)),
    # 3 taken
    S(5, 5.5, (1.0, 1.12), (C, (0.62, 0.66)), ["They came for us in the rain."], ("S_Wind", 0.65), 0.003, fx="Rain", tint=RAIN, cut="Flash"),
    S(6, 5.0, (1.5, 1.65), ((0.38, 0.68), (0.4, 0.66)), ["BROTHER|Sister!"], ("S_Wind", 0.65), 0.004, fx="Rain", tint=RAIN, cut="Flash"),
    S(6, 5.5, (1.9, 2.05), ((0.8, 0.7), (0.8, 0.68)), ["He just watched. Then he turned away."], ("S_Wind", 0.5), fx="Rain", tint=RAIN),
    # 4 the laboratory
    S(7, 6.0, (1.0, 1.15), (C, (0.5, 0.66)), ["They took us somewhere deep under the forest."], ("S_Hum", 0.6), fx="Dust", tint=(0.55, 0.95, 1.0), cut="Slide"),
    S(8, 6.0, (1.35, 1.5), ((0.3, 0.72), (0.4, 0.7)), ["Other children went in. None came out."], ("S_Hum", 0.6), fx="Dust", tint=(0.55, 0.95, 1.0)),
    S(8, 5.0, (2.0, 2.15), ((0.78, 0.5), (0.78, 0.47)), ["And someone was always watching."], ("S_Hum", 0.6)),
    # 5 the red scarf
    S(9, 5.5, (1.4, 1.55), ((0.52, 0.7), (0.52, 0.72)), ["The room was freezing."], ("S_Wind", 0.4), fx="Snow", tint=(0.8, 0.9, 1.0)),
    S(9, 7.5, (2.0, 2.15), ((0.52, 0.72), (0.53, 0.74)), ["BROTHER|Are we going home?", "SISTER|Yes. We'll find a way."], ("S_Wind", 0.35), fx="Snow", tint=(0.8, 0.9, 1.0)),
    S(10, 8.0, (1.0, 1.12), (C, (0.5, 0.42)), ["SISTER|Don't be scared. As long as you have this, I'm always with you."], ("S_Wind", 0.3), fx="Snow", tint=(0.8, 0.9, 1.0)),
    # 6 separation
    S(11, 5.0, (1.3, 1.45), ((0.6, 0.72), (0.62, 0.7)), ["SISTER|Don't let go of the scarf!"], ("S_Hum", 0.6), 0.004, cut="Flash"),
    S(11, 4.5, (2.0, 2.1), ((0.4, 0.8), (0.42, 0.8)), ["BROTHER|SISTER!"], ("S_Hum", 0.6), 0.005),
    S(12, 6.0, (1.15, 1.3), (C, (0.5, 0.72)), ["The door slammed shut.", "No one came back."], ("S_Hum", 0.35), 0.006, cut="Flash",
      sfx=("SLAM!", 0.3, (0.3, 0.3), "S_LandThud")),
    # 7 the escape
    S(13, 5.0, (1.3, 1.45), ((0.48, 0.8), (0.48, 0.82)), ["Hours passed."], ("S_Hum", 0.3)),
    S(14, 6.0, (1.0, 1.15), (C, (0.55, 0.7)), ["Then... the alarms. Another child had escaped."], ("S_Siren", 0.45), 0.002, fx="Alarm", cut="Flash"),
    S(15, 5.0, (1.3, 1.5), ((0.68, 0.55), (0.7, 0.55)), ["And my door... clicked open."], ("S_Siren", 0.4), fx="Alarm",
      sfx=("CLICK!", 2.2, (0.48, 0.3), "S_LandStep")),
    S(16, 4.5, (1.0, 1.1), (C, (0.5, 0.55)), ["I woke up."], ("S_Siren", 0.3), fx="Alarm"),
    S(17, 5.5, (1.0, 1.2), (C, (0.58, 0.68)), ["I had one chance."], ("S_Siren", 0.3), 0.002, cut="Slide"),
    # 8 the run
    S(18, 5.5, (1.0, 1.12), (C, (0.36, 0.72)), ["The halls were red with alarms."], ("S_Siren", 0.45), fx="Alarm", cut="Slide"),
    S(19, 5.5, (1.35, 1.5), ((0.45, 0.52), (0.44, 0.56)), ["I held my breath."], ("S_Hum", 0.55)),
    S(20, 5.0, (1.0, 1.12), (C, (0.4, 0.7)), ["Then it saw me.", "The only way out was down."], ("S_Siren", 0.5), 0.004, fx="Alarm", cut="Flash",
      sfx=("CLANG!", 0.4, (0.25, 0.3), "S_LandThud")),
    S(20, 3.5, (1.8, 1.95), ((0.3, 0.8), (0.32, 0.8)), ["BROTHER|I'll come back for you!"], ("S_Siren", 0.5), 0.005, fx="Alarm"),
    S(21, 6.0, (1.0, 1.15), ((0.45, 0.45), (0.5, 0.62)), ["I jumped."], ("S_Waterfall", 0.6), 0.003, cut="Flash",
      sfx=("SPLASH!", 3.6, (0.55, 0.72), "S_WaterLand")),
    # 9 the forest (where the game begins)
    S(22, 6.5, (1.15, 1.3), ((0.45, 0.8), (0.48, 0.84)), ["The river carried me far away.", "I woke up in the forest."], ("S_Night", 0.4), cut="Slide"),
    S(23, 6.0, (1.0, 1.12), (C, (0.55, 0.38)), ["Beyond the trees, the lab was waiting."], ("S_Night", 0.4)),
    S(23, 7.0, (1.5, 1.7), ((0.44, 0.78), (0.5, 0.45)), ["Hold on, sister. I'm coming."], ("S_Wind", 0.35)),
]


# music per shot: "S" = M_Sorrow (the brother-and-sister theme), "V" = M_Villain; it cross-fades on a change
MUSIC = "SSS" + "VVVVVVVVV" + "SSS" + "VVV" + "S" + "VV" + "SS" + "VVVVV" + "SSS"
assert len(MUSIC) == len(PLAN), (len(MUSIC), len(PLAN))


def import_music():
    src = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()) + "IntroMusic/"
    out = {}
    for name in ("M_Sorrow", "M_Villain", "M_Gameplay"):
        t = unreal.AssetImportTask()
        t.filename, t.destination_path, t.destination_name = src + name + ".wav", "/Game/Intro/Music", name
        t.automated, t.replace_existing, t.save = True, True, True
        AT.import_asset_tasks([t])
        w = unreal.load_asset("/Game/Intro/Music/" + name)
        w.set_editor_property("looping", True)
        EAL.save_loaded_asset(w)
        out[name[2]] = w
    return out


def pan_for(focus, zoom):
    """Screen offset (fraction of the screen) that puts picture point `focus` at the centre, clamped to stay covered."""
    lim = max(0.0, (zoom - 1.0) / 2.0)
    return V2(*[max(-lim, min(lim, (0.5 - f) * zoom)) for f in focus])


def import_panels():
    tasks = []
    for i in range(1, NUM_PICS + 1):
        t = unreal.AssetImportTask()
        t.filename = SRC + "panel_%02d.png" % i
        t.destination_path = DEST
        t.destination_name = "T_Intro_%02d" % i
        t.automated, t.replace_existing, t.save = True, True, True
        tasks.append(t)
    AT.import_asset_tasks(tasks)
    out = []
    for i in range(1, NUM_PICS + 1):
        tex = unreal.load_asset("%s/T_Intro_%02d" % (DEST, i))
        tex.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_UI)
        tex.set_editor_property("mip_gen_settings", unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS)
        tex.set_editor_property("never_stream", True)
        tex.set_editor_property("srgb", True)
        EAL.save_loaded_asset(tex)
        out.append(tex)
    return out


def import_fx():
    src = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()) + "IntroFx/"
    out = {}
    for name in ("T_FxRain", "T_FxSnow"):
        t = unreal.AssetImportTask()
        t.filename, t.destination_path, t.destination_name = src + name + ".png", "/Game/Intro/Fx", name
        t.automated, t.replace_existing, t.save = True, True, True
        AT.import_asset_tasks([t])
        tex = unreal.load_asset("/Game/Intro/Fx/" + name)
        tex.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_UI)
        tex.set_editor_property("never_stream", True)
        tex.set_editor_property("address_x", unreal.TextureAddress.TA_WRAP)
        tex.set_editor_property("address_y", unreal.TextureAddress.TA_WRAP)
        EAL.save_loaded_asset(tex)
        out[name] = tex
    return out


texs = import_panels()
fx = import_fx()
music = import_music()
da = unreal.load_asset(DA) if EAL.does_asset_exist(DA) else AT.create_asset("DA_IntroComic", "/Game/Intro/Comic", unreal.HollowComicAsset, None)
panels = []
for d in PLAN:
    p = unreal.HollowComicPanel()
    p.set_editor_property("image", texs[d["img"] - 1])
    p.set_editor_property("lines", [unreal.Text(l) for l in d["lines"]])
    p.set_editor_property("seconds", d["secs"])
    p.set_editor_property("start_zoom", d["zoom"][0])
    p.set_editor_property("end_zoom", d["zoom"][1])
    p.set_editor_property("start_pan", pan_for(d["focus"][0], d["zoom"][0]))
    p.set_editor_property("end_pan", pan_for(d["focus"][1], d["zoom"][1]))
    p.set_editor_property("shake", d["shake"])
    p.set_editor_property("sound", unreal.load_asset("/Game/Audio/" + d["snd"][0]))
    p.set_editor_property("sound_volume", d["snd"][1])
    p.set_editor_property("fx", getattr(unreal.HollowComicFx, d["fx"].upper()))
    p.set_editor_property("fx_tint", unreal.LinearColor(*d["tint"], 1.0))
    p.set_editor_property("cut", getattr(unreal.HollowComicCut, d["cut"].upper()))
    if d["sfx"]:
        word, t, pos, snd = d["sfx"]
        p.set_editor_property("sfx", unreal.Text(word))
        p.set_editor_property("sfx_time", t)
        p.set_editor_property("sfx_pos", V2(*pos))
        p.set_editor_property("sfx_sound", unreal.load_asset("/Game/Audio/" + snd))
    p.set_editor_property("music", music[MUSIC[len(panels)]])
    p.set_editor_property("music_volume", 0.55 if MUSIC[len(panels)] == "S" else 0.6)
    panels.append(p)
da.set_editor_property("panels", panels)
da.set_editor_property("rain_texture", fx["T_FxRain"])
da.set_editor_property("snow_texture", fx["T_FxSnow"])
da.set_editor_property("objective", unreal.Text("FIND YOUR SISTER"))
da.set_editor_property("music", music["S"])
da.set_editor_property("music_volume", 0.55)
EAL.save_loaded_asset(da)
print("INTRO_COMIC panels:", len(da.get_editor_property("panels")))
