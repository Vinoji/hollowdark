"""Bake the catch animations from poses designed with AHollowPosedFigure (aim / 2-bone IK at points in space):
  /Game/Kid/Anims/A_Kid_Hung       the boy hanging by both hands from a captor's wrist, kicking      (loop 1.2 s)
  /Game/Kid/Anims/A_Kid_Dragged    the boy on his knees, his right arm in a dog's jaws, pulling back  (loop 1.0 s)
  /Game/Kid/Anims/A_MX_HoldUp      a man holding something up at arm's length in his right hand        (loop 1.2 s)
  /Game/Kid/Anims/A_MX_CarryUp     the same, walking                                                    (walk cycle)
  <robot>/A_<Robot>_HoldUp / _CarryUp  the robots (SecurityBot, Enforcer, RiotUnit), right arm up and forward
Each frame: the base animation's pose, then the limbs aimed; the bone rotations are written into a copy of the base
animation (positions and scales stay the base's). Run in the editor through Tools/ue_run.py (needs no level)."""
import math
import unreal

EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
EAL = unreal.EditorAssetLibrary
V = unreal.Vector
FPS = 30
MANNY = "/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple"
MANNY_IDLE = "/Game/Characters/Mannequins/Anims/Unarmed/MM_Idle"
MANNY_WALK = "/Game/Characters/Mannequins/Anims/Unarmed/Walk/MF_Unarmed_Walk_Fwd"
KID_IDLE = "/Game/Kid/Anims/A_MX_NervousIdle"
KID_KNEEL = "/Game/Kid/Anims/A_MX_Kneel"
LF = "/Game/LostForest/Characters/"


def kid_mesh():
    bp = unreal.load_asset("/Game/Variant_SideScrolling/Blueprints/BP_SideScrollingCharacter")
    cdo = unreal.get_default_object(bp.generated_class())
    return cdo.get_editor_property("outfit_mesh")


def add(a, b):
    return V(a.x + b[0], a.y + b[1], a.z + b[2])


def length(a, b):
    return math.sqrt((a.x - b.x) ** 2 + (a.y - b.y) ** 2 + (a.z - b.z) ** 2)


def nlerp(a, b, t):
    d = a.x * b.x + a.y * b.y + a.z * b.z + a.w * b.w
    s = -1.0 if d < 0 else 1.0
    x, y, z, w = (a.x + (b.x * s - a.x) * t, a.y + (b.y * s - a.y) * t, a.z + (b.z * s - a.z) * t, a.w + (b.w * s - a.w) * t)
    n = math.sqrt(x * x + y * y + z * z + w * w) or 1.0
    return unreal.Quat(x / n, y / n, z / n, w / n)


class Fig:
    """A figure at the origin facing +X (left = +Y)."""
    def __init__(self, mesh, yaw_off=-90.0):
        self.a = EAS.spawn_actor_from_class(unreal.HollowPosedFigure, V(0, 0, 0), unreal.Rotator(roll=0.0, pitch=0.0, yaw=yaw_off))
        self.a.set_body(unreal.load_asset(mesh) if isinstance(mesh, str) else mesh, None)
        self.names = [str(n) for n in self.a.get_bone_names()]

    def pose(self, anim, t):
        self.a.pose_from_anim(unreal.load_asset(anim), t)

    def at(self, bone):
        return self.a.bone_location(bone)

    def ik(self, upper, lower, end, target, pole):
        return self.a.reach_ik(upper, lower, end, target, pole)

    def aim(self, bone, child, target):
        return self.a.aim_bone(bone, child, target)

    def rots(self):
        return {n: t.rotation for n, t in zip(self.names, self.a.get_local_pose())}

    def done(self):
        EAS.destroy_actor(self.a)


def bake(dst, src, frames, rot_at, src_time_at, loop=True):
    """frames: count; rot_at(f) -> {bone: Quat} for the bones it changes; src_time_at(f) -> time in src for the rest."""
    if EAL.does_asset_exist(dst):
        EAL.delete_asset(dst)
    anim = EAL.duplicate_asset(src, dst)
    srca = unreal.load_asset(src)
    ctrl = anim.get_editor_property("controller")
    tracks = [str(n) for n in unreal.AnimationLibrary.get_animation_track_names(srca)]
    ctrl.open_bracket(unreal.Text("bake catch anim"))
    ctrl.set_frame_rate(unreal.FrameRate(FPS, 1))
    ctrl.set_number_of_frames(unreal.FrameNumber(frames - 1))
    per = [rot_at(f) for f in range(frames)]
    for bone in tracks:
        pos, rot, scl = [], [], []
        for f in range(frames):
            tr = unreal.AnimationLibrary.get_bone_pose_for_time(srca, bone, src_time_at(f), False)
            pos.append(tr.translation)
            rot.append(per[f].get(bone, tr.rotation))
            scl.append(tr.scale3d)
        ctrl.set_bone_track_keys(bone, pos, rot, scl)
    ctrl.close_bracket()
    anim.set_editor_property("loop", loop) if hasattr(anim, "loop") else None
    EAL.save_loaded_asset(anim)
    print("BAKED", dst, frames, "frames")
    return anim


def keyed(keys, frames):
    """Loop through key poses (dicts of bone -> Quat) evenly, blending between them."""
    n = len(keys)
    def at(f):
        u = f / frames * n
        i, t = int(u) % n, u - int(u)
        t = t * t * (3 - 2 * t)
        a, b = keys[i], keys[(i + 1) % n]
        return {k: nlerp(a[k], b[k], t) for k in a}
    return at


ARMS = ("upperarm_l", "lowerarm_l", "hand_l", "upperarm_r", "lowerarm_r", "hand_r")
LEGS = ("thigh_l", "calf_l", "foot_l", "thigh_r", "calf_r", "foot_r")


def only(rots, bones):
    return {b: rots[b] for b in bones}


# ------------------------------------------------------------------ the boy
def kid_hung():
    fig = Fig(kid_mesh())
    keys = []
    for k in range(4):
        fig.pose(KID_IDLE, 0.5)
        head = fig.at("head")
        g = add(head, (10, 0, 34))                       # the captor's wrist, just above his head
        for side, sy in (("l", 1), ("r", -1)):
            sh = fig.at("upperarm_" + side)
            fig.ik("upperarm_" + side, "lowerarm_" + side, "hand_" + side, add(g, (0, sy * 5, 0)), add(sh, (22, sy * 28, 0)))
        ph = k / 4.0 * 2 * math.pi
        for side, sy, off in (("l", 1, 0.0), ("r", -1, math.pi)):
            hip, knee, foot = fig.at("thigh_" + side), fig.at("calf_" + side), fig.at("foot_" + side)
            leg = length(hip, knee) + length(knee, foot)
            s = math.sin(ph + off)
            target = add(hip, (24 * s, sy * 4, -leg * 0.9 + 16 * max(0.0, s)))
            fig.ik("thigh_" + side, "calf_" + side, "foot_" + side, target, add(hip, (60, sy * 6, -leg * 0.45)))
        keys.append(only(fig.rots(), ARMS + LEGS))
    fig.done()
    frames = 36
    return bake("/Game/Kid/Anims/A_Kid_Hung", KID_IDLE, frames, keyed(keys, frames), lambda f: 0.5)


def kid_dragged():
    fig = Fig(kid_mesh())
    kl = unreal.load_asset(KID_KNEEL).get_play_length() * 0.97
    keys = []
    for k, (reach, back) in enumerate([(52, 0), (40, 6), (48, 2)]):
        fig.pose(KID_KNEEL, kl)
        sh_r, sh_l = fig.at("upperarm_r"), fig.at("upperarm_l")
        # right arm out to the dog's jaws at chest height; left arm back, bracing
        fig.ik("upperarm_r", "lowerarm_r", "hand_r", add(sh_r, (reach, -8, -6 + back)), add(sh_r, (10, -30, -30)))
        fig.ik("upperarm_l", "lowerarm_l", "hand_l", add(sh_l, (-28, 14, -38)), add(sh_l, (0, 30, -10)))
        keys.append(only(fig.rots(), ARMS))
    fig.done()
    frames = 30
    return bake("/Game/Kid/Anims/A_Kid_Dragged", KID_KNEEL, frames, keyed(keys, frames), lambda f: kl)


def kid_down():
    """Knocked onto his back by a dog (the game tips the whole body back): arms pushing up at the dog's face, legs
    kicking. Posed standing - 'forward' here is 'up' once he lies down."""
    fig = Fig(kid_mesh())
    keys = []
    for k in range(4):
        fig.pose(KID_IDLE, 0.5)
        ph = k / 4.0 * 2 * math.pi
        for side, sy, off in (("l", 1, 0.0), ("r", -1, math.pi)):
            sh = fig.at("upperarm_" + side)
            push = 6 * math.sin(ph + off)
            fig.ik("upperarm_" + side, "lowerarm_" + side, "hand_" + side, add(sh, (36 + push, -sy * 8, 4)),
                   add(sh, (0, sy * 30, -30)))
        for side, sy, off in (("l", 1, 0.0), ("r", -1, math.pi)):
            hip, knee, foot = fig.at("thigh_" + side), fig.at("calf_" + side), fig.at("foot_" + side)
            leg = length(hip, knee) + length(knee, foot)
            s = math.sin(ph + off)
            # knees drawn up, kicking out in turn
            target = add(hip, (22 + 18 * s, sy * 6, -leg * (0.72 + 0.16 * max(0.0, s))))
            fig.ik("thigh_" + side, "calf_" + side, "foot_" + side, target, add(hip, (80, sy * 8, -leg * 0.3)))
        keys.append(only(fig.rots(), ARMS + LEGS))
    fig.done()
    frames = 24
    return bake("/Game/Kid/Anims/A_Kid_Down", KID_IDLE, frames, keyed(keys, frames), lambda f: 0.5)


# ------------------------------------------------------------------ the captors
def hold_arm(fig, bob):
    sh = fig.at("upperarm_r")
    fig.ik("upperarm_r", "lowerarm_r", "hand_r", add(sh, (46, 14, 26 + bob)), add(sh, (0, -40, -30)))


def man_hold():
    fig = Fig(MANNY)
    keys = []
    for k in range(4):
        fig.pose(MANNY_IDLE, 0.4 + k * 0.3)
        hold_arm(fig, 3 * math.sin(k / 4 * 2 * math.pi))
        keys.append(only(fig.rots(), ARMS[3:]))
    frames = 36
    bake("/Game/Kid/Anims/A_MX_HoldUp", MANNY_IDLE, frames, keyed(keys, frames), lambda f: 0.4 + f / FPS)
    # walking: the walk cycle, frame by frame, with the arm held up
    walk = unreal.load_asset(MANNY_WALK)
    wl = walk.get_play_length()
    wframes = max(2, int(round(wl * FPS)))
    per = []
    for f in range(wframes):
        fig.pose(MANNY_WALK, f / FPS)
        hold_arm(fig, 2 * math.sin(f / wframes * 4 * math.pi))
        per.append(only(fig.rots(), ARMS[3:]))
    fig.done()
    bake("/Game/Kid/Anims/A_MX_CarryUp", MANNY_WALK, wframes, lambda f: per[f], lambda f: f / FPS)


def robot_hold(name):
    base = LF + name + "/"
    mesh = base + "SK_LF_" + name
    idle, walk = base + "A_%s_Idle" % name, base + "A_%s_Walk" % name
    fig = Fig(mesh, 0.0)

    def arm():
        sh, el = fig.at("upperarm_r"), fig.at("lowerarm_r")
        up = length(sh, el)
        d = (0.86, 0.1, 0.5)                                # forward, toward the body's middle, up
        fig.aim("upperarm_r", "lowerarm_r", add(sh, tuple(x * up for x in d)))
        return {b: fig.rots()[b] for b in ("upperarm_r", "lowerarm_r")}

    for src, dst in ((idle, base + "A_%s_HoldUp" % name), (walk, base + "A_%s_CarryUp" % name)):
        a = unreal.load_asset(src)
        frames = max(2, int(round(a.get_play_length() * FPS)))
        per = []
        for f in range(frames):
            fig.pose(src, f / FPS)
            per.append(arm())
        bake(dst, src, frames, lambda f, per=per: per[f], lambda f: f / FPS)
    fig.done()


if __name__ == "__main__" or True:
    import builtins
    want = getattr(builtins, "HL_CATCH_ANIMS", ["kid_hung", "kid_dragged", "man_hold", "robots"])
    if "kid_hung" in want:
        kid_hung()
    if "kid_dragged" in want:
        kid_dragged()
    if "kid_down" in want:
        kid_down()
    if "man_hold" in want:
        man_hold()
    if "robots" in want:
        for r in ("SecurityBot", "Enforcer", "RiotUnit"):
            robot_hold(r)
    print("CATCH_ANIMS_DONE")
