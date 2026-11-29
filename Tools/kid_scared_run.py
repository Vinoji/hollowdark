"""The hero's frightened run: /Game/Kid/Anims/A_Kid_ScaredRun, made from the mannequin jog (MF_Unarmed_Jog_Fwd) by
re-posing the upper body on every frame - legs and hips are untouched, so the feet still match the ground speed.
  - chest pitched forward, shoulders hunched
  - both arms up in front of the chest, elbows bent hard, hands flailing (a fast extra shake on top of the jog swing)
  - head ducked, with a glance back over the shoulder once per loop
The deltas are given in the character's own axes (the mannequin faces +Y, +X is its left, +Z up) and converted to
each bone's local space through the already re-posed parents.
Then the kid's locomotion blendspace (BS_Idle_Walk_Run) uses it for the forward jog sample.
Run in the editor:  Tools/ue_run.py Tools/kid_scared_run.py"""
import math
import unreal

AL = unreal.AnimationLibrary
A = unreal.EditorAssetLibrary
SRC = "/Game/Characters/Mannequins/Anims/Unarmed/Jog/MF_Unarmed_Jog_Fwd"
DST_DIR, DST_NAME = "/Game/Kid/Anims", "A_Kid_ScaredRun"
ONE = unreal.Vector(1, 1, 1)
TAU = 2 * math.pi
P = globals().get("SCARED", {})          # overrides while tuning (Saved/run_tune.py)


def g(key, default):
    return P.get(key, default)


# (roll about X = pitch the bone forward/back, pitch about Y = tilt sideways, yaw about Z = turn), degrees, per bone
# as a function of the loop phase t (0..1). Order matters: parents first.
def deltas(t):
    s2, c2 = math.sin(TAU * 2 * t), math.cos(TAU * 2 * t)          # twice per loop: the panic shake
    s4 = math.sin(TAU * 4 * t)
    glance = max(0.0, math.sin(TAU * (t - 0.1))) ** 2             # once per loop: a look back
    lean = g("lean", 13.0)
    arm_up = g("arm_up", 28.0)
    arm_out = g("arm_out", 14.0)
    elbow = g("elbow", 16.0)
    flail = g("flail", 22.0)
    return [
        ("spine_03", (g("sx", 1.0) * lean, 0.0, 0.0)),
        ("clavicle_l", (0.0, g("shrug", 10.0), 0.0)),
        ("clavicle_r", (0.0, -g("shrug", 10.0), 0.0)),
        ("upperarm_l", (g("ux", -1.0) * (arm_up + flail * s2), g("uy", 1.0) * arm_out, flail * 0.6 * c2)),
        ("upperarm_r", (g("ux", -1.0) * (arm_up - flail * s2), -g("uy", 1.0) * arm_out, -flail * 0.6 * c2)),
        ("lowerarm_l", (g("ex", 1.0) * (elbow + flail * s4), 0.0, 0.0)),
        ("lowerarm_r", (g("ex", 1.0) * (elbow - flail * s4), 0.0, 0.0)),
        ("head", (g("hx", 1.0) * (-10.0 + 6.0 * s2), 0.0, g("glance", 38.0) * glance)),
    ]


src = unreal.load_asset(SRC)
dst_path = DST_DIR + "/" + DST_NAME
# re-running overwrites the keys of the existing clip (every key is computed from the untouched source jog)
dst = unreal.load_asset(dst_path) if A.does_asset_exist(dst_path) else     unreal.AssetToolsHelpers.get_asset_tools().duplicate_asset(DST_NAME, DST_DIR, src)
n = AL.get_num_frames(src)
keys = n + 1 if g("keys_plus_one", True) else n
changed = {}                              # bone -> [local Transform per key]


def local(bone, f):
    if bone in changed:
        return changed[bone][f]
    return AL.get_bone_pose_for_frame(src, bone, min(f, n - 1), False)


def parent_cs(bone, f):
    chain = [str(b) for b in AL.find_bone_path_to_root(src, bone)]        # bone, parent, ..., root
    x = unreal.Transform()
    for b in chain[1:]:
        x = x.multiply(local(b, f))       # accumulated: child-most first
    return x


order = [b for b, _ in deltas(0.0)]
for bone in order:
    out = []
    for f in range(keys):
        t = (f % n) / float(n)
        d = dict(deltas(t))[bone]
        loc = AL.get_bone_pose_for_frame(src, bone, min(f, n - 1), False)
        pcs = parent_cs(bone, f)
        cs = loc.multiply(pcs)
        rot_d = unreal.Transform(unreal.Vector(0, 0, 0), unreal.Rotator(d[0], d[1], d[2]), ONE)
        want = unreal.Transform(cs.translation, cs.multiply(rot_d).rotation.rotator(), cs.scale3d)
        out.append(want.make_relative(pcs))
    changed[bone] = out

ctl = dst.get_editor_property("controller")
ctl.open_bracket(unreal.Text("scared run"), False)
for bone, xs in changed.items():
    ctl.set_bone_track_keys(bone, [x.translation for x in xs], [x.rotation for x in xs], [x.scale3d for x in xs], False)
ctl.close_bracket(False)
A.save_loaded_asset(dst)

if not g("preview_only", False):
    bs = unreal.load_asset("/Game/Characters/Mannequins/Anims/Unarmed/BS_Idle_Walk_Run")
    samples = []
    for s in bs.get_editor_property("sample_data"):
        if s.get_editor_property("animation").get_name() in ("MF_Unarmed_Jog_Fwd", DST_NAME):
            s.set_editor_property("animation", dst)
        samples.append(s)
    bs.set_editor_property("sample_data", samples)
    A.save_loaded_asset(bs)
print("SCARED_RUN_DONE", dst.get_path_name(), "keys", keys)
