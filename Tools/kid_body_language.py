"""Boy v4 body language (reference sheet "The Boy (Improved)"): alert, not cowering.
Rebuilds the clips the locomotion blendspace plays from the untouched mannequin originals (/Game/Kid/Anims/Src):
  MM_Idle              <- Src_idle : arms down by his sides, elbows a little bent, loose fists, chest a touch forward,
                                     shoulders slightly up, head a little low (the old version clutched his chest)
  MF_Unarmed_Walk_Fwd  <- Src_walk : natural arm swing kept, same lean / shoulders / fists
  A_Kid_ScaredRun      <- Src_jog  : arms pump in front (no flailing), lean 11
Deltas are in the character's axes (mannequin faces +Y, +X = its left, +Z up), applied through the re-posed parents
(same method as Tools/kid_scared_run.py). Fingers curl in their own local space.
Run in the editor: Tools/ue_run.py Tools/kid_body_language.py"""
import math
import unreal

AL = unreal.AnimationLibrary
A = unreal.EditorAssetLibrary
ONE = unreal.Vector(1, 1, 1)
TAU = 2 * math.pi
P = globals().get("BODY", {})
FINGERS = [f + "_0%d_%s" % (k, s) for s in ("l", "r") for f in ("index", "middle", "ring", "pinky") for k in (1, 2, 3)]
THUMBS = ["thumb_0%d_%s" % (k, s) for s in ("l", "r") for k in (2, 3)]


def g(k, d):
    return P.get(k, d)


def idle_deltas(t):
    br = math.sin(TAU * t)                       # one breath per loop
    return [
        ("spine_03", (g("lean", 6.0) + 1.2 * br, 0.0, 0.0)),
        ("clavicle_l", (0.0, g("shrug", 6.0) + 1.0 * br, 0.0)),
        ("clavicle_r", (0.0, -g("shrug", 6.0) - 1.0 * br, 0.0)),
        ("upperarm_l", (g("arm_fwd", -3.0), g("arm_in", -4.0), 0.0)),
        ("upperarm_r", (g("arm_fwd", -3.0), -g("arm_in", -4.0), 0.0)),
        ("lowerarm_l", (g("elbow", 24.0), 0.0, 0.0)),          # v8: relaxed elbows (14 looked stiff and straight)
        ("lowerarm_r", (g("elbow", 24.0), 0.0, 0.0)),
        ("hand_l", (0.0, 0.0, g("hand_in", 14.0))),             # v8: hands turned a little inward
        ("hand_r", (0.0, 0.0, -g("hand_in", 14.0))),
        ("head", (g("head", -5.0), 0.0, 0.0)),
    ]


def walk_deltas(t):
    return [
        ("spine_03", (g("wlean", 7.0), 0.0, 0.0)),
        ("clavicle_l", (0.0, g("wshrug", 5.0), 0.0)),
        ("clavicle_r", (0.0, -g("wshrug", 5.0), 0.0)),
        ("lowerarm_l", (g("welbow", 10.0), 0.0, 0.0)),
        ("lowerarm_r", (g("welbow", 10.0), 0.0, 0.0)),
        ("head", (g("whead", -4.0), 0.0, 0.0)),
    ]


def run_deltas(t):
    return [
        ("spine_03", (g("rlean", 11.0), 0.0, 0.0)),
        ("clavicle_l", (0.0, 5.0, 0.0)),
        ("clavicle_r", (0.0, -5.0, 0.0)),
        ("lowerarm_l", (g("relbow", 18.0), 0.0, 0.0)),
        ("lowerarm_r", (g("relbow", 18.0), 0.0, 0.0)),
        ("head", (-6.0, 0.0, 0.0)),
    ]


def repose(src_path, dst_path, deltas, fist=g("fist", 55.0)):
    src = unreal.load_asset(src_path)
    dst = unreal.load_asset(dst_path)
    n = AL.get_num_frames(src)
    keys = n + 1
    changed = {}

    def local(bone, f):
        if bone in changed:
            return changed[bone][f]
        return AL.get_bone_pose_for_frame(src, bone, min(f, n - 1), False)

    def parent_cs(bone, f):
        chain = [str(b) for b in AL.find_bone_path_to_root(src, bone)]
        x = unreal.Transform()
        for b in chain[1:]:
            x = x.multiply(local(b, f))
        return x

    for bone in [b for b, _ in deltas(0.0)]:
        out = []
        for f in range(keys):
            d = dict(deltas((f % n) / float(n)))[bone]
            loc = AL.get_bone_pose_for_frame(src, bone, min(f, n - 1), False)
            pcs = parent_cs(bone, f)
            cs = loc.multiply(pcs)
            rd = unreal.Transform(unreal.Vector(0, 0, 0), unreal.Rotator(d[0], d[1], d[2]), ONE)
            out.append(unreal.Transform(cs.translation, cs.multiply(rd).rotation.rotator(), cs.scale3d).make_relative(pcs))
        changed[bone] = out
    # loose fists: every finger joint curls in its own space (mannequin fingers bend about local Z)
    for bone in FINGERS + THUMBS:
        out = []
        amt = fist * (0.55 if bone.startswith("thumb") else (1.0 if "_01_" in bone else 0.8))
        for f in range(keys):
            loc = AL.get_bone_pose_for_frame(src, bone, min(f, n - 1), False)
            rd = unreal.Transform(unreal.Vector(0, 0, 0), unreal.Rotator(0.0, 0.0, g("curl_sign", 1.0) * amt), ONE)
            out.append(unreal.Transform(loc.translation, rd.multiply(loc).rotation.rotator(), loc.scale3d))
        changed[bone] = out
    ctl = dst.get_editor_property("controller")
    ctl.open_bracket(unreal.Text("boy v4 body language"), False)
    for bone, xs in changed.items():
        ctl.set_bone_track_keys(bone, [x.translation for x in xs], [x.rotation for x in xs], [x.scale3d for x in xs], False)
    ctl.close_bracket(False)
    A.save_loaded_asset(dst)
    return dst.get_name()


S = "/Game/Kid/Anims/Src/"
U = "/Game/Characters/Mannequins/Anims/Unarmed/"
done = [repose(S + "Src_idle", U + "MM_Idle", idle_deltas)]
if not g("idle_only", False):
    done.append(repose(S + "Src_walk", U + "Walk/MF_Unarmed_Walk_Fwd", walk_deltas))
    done.append(repose(S + "Src_jog", "/Game/Kid/Anims/A_Kid_ScaredRun", run_deltas))
print("BODY_DONE", done)
