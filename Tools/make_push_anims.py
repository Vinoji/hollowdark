"""Builds /Game/Kid/Anims/A_Kid_Push and A_Kid_Pull from the mannequin walk cycles:
legs keep the walk (forward for push, backward for pull), the spine leans into / away from the crate and both arms
reach straight forward at chest height, as if the hands are on the crate.
Component space of the mannequin: forward = +Y, up = +Z. All rotations are done in component space with plain
quaternion maths, then turned back into the parent-local keys the sequence stores."""
import math
import unreal

SRC_FWD = "/Game/Characters/Mannequins/Anims/Unarmed/Walk/MF_Unarmed_Walk_Fwd"
SRC_BWD = "/Game/Characters/Mannequins/Anims/Unarmed/Walk/MF_Unarmed_Walk_Bwd"
DST = "/Game/Kid/Anims"
AL = unreal.AnimationLibrary


# ---------------------------------------------------------------- tiny quaternion / vector helpers (x, y, z, w)
def qmul(a, b):
    ax, ay, az, aw = a
    bx, by, bz, bw = b
    return (aw * bx + ax * bw + ay * bz - az * by,
            aw * by - ax * bz + ay * bw + az * bx,
            aw * bz + ax * by - ay * bx + az * bw,
            aw * bw - ax * bx - ay * by - az * bz)


def qinv(q):
    return (-q[0], -q[1], -q[2], q[3])


def qrot(q, v):
    p = qmul(qmul(q, (v[0], v[1], v[2], 0.0)), qinv(q))
    return (p[0], p[1], p[2])


def qaxis(axis, deg):
    s = math.sin(math.radians(deg) / 2)
    n = math.sqrt(sum(c * c for c in axis))
    return (axis[0] / n * s, axis[1] / n * s, axis[2] / n * s, math.cos(math.radians(deg) / 2))


def norm(v):
    n = math.sqrt(sum(c * c for c in v)) or 1.0
    return (v[0] / n, v[1] / n, v[2] / n)


def between(a, b):
    a, b = norm(a), norm(b)
    c = (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])
    d = sum(x * y for x, y in zip(a, b))
    q = (c[0], c[1], c[2], 1.0 + d)
    n = math.sqrt(sum(x * x for x in q))
    return tuple(x / n for x in q)


def add(a, b):
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


# ---------------------------------------------------------------- pose <-> component space
class Pose:
    def __init__(self, names, local, parents):
        self.names = names
        self.local = {n: (t[0], t[1]) for n, t in zip(names, local)}    # name -> (pos, quat) in parent space
        self.parents = parents

    def cs(self, name):
        p = self.parents[name]
        pos, rot = self.local[name]
        if p is None:
            return pos, rot
        ppos, prot = self.cs(p)
        return add(ppos, qrot(prot, pos)), qmul(prot, rot)

    def set_cs_rot(self, name, rot):
        p = self.parents[name]
        prot = self.cs(p)[1] if p else (0, 0, 0, 1)
        self.local[name] = (self.local[name][0], qmul(qinv(prot), rot))

    def rotate_cs(self, name, dq):
        self.set_cs_rot(name, qmul(dq, self.cs(name)[1]))

    def aim(self, bone, child, target_dir):
        """Rotate `bone` (component space) so the bone -> child vector points along target_dir."""
        bpos, brot = self.cs(bone)
        cpos = self.cs(child)[0]
        self.set_cs_rot(bone, qmul(between(sub(cpos, bpos), target_dir), brot))


def to_t(tr):
    t, q = tr.translation, tr.rotation
    return (t.x, t.y, t.z), (q.x, q.y, q.z, q.w)


def build(src, dst_name, lean, arm_dir, elbow_dir, inward_amt=0.12, keep=0.0, shrug=0.0, neck=-0.5):
    if dst_name.startswith("/"):
        path, dst_name = dst_name, dst_name.rsplit("/", 1)[1]
    else:
        path = DST + "/" + dst_name
    unreal.EditorAssetLibrary.make_directory(DST)
    dst = unreal.find_object(None, path + "." + dst_name) or unreal.load_asset(path) or                 unreal.AssetToolsHelpers.get_asset_tools().duplicate_asset(dst_name, DST, unreal.load_asset(src))
    seq = unreal.load_asset(src)            # read the walk from the original, write into the copy
    tracks = [str(n) for n in AL.get_animation_track_names(seq)]
    dst_tracks = [str(n) for n in AL.get_animation_track_names(dst)]
    touched = ["spine_01", "spine_02", "spine_03", "clavicle_l", "clavicle_r", "upperarm_l", "upperarm_r",
               "lowerarm_l", "lowerarm_r", "hand_l", "hand_r", "neck_01", "head"]
    parents, names = {}, []
    for n in tracks + touched:
        chain = [str(b) for b in AL.find_bone_path_to_root(seq, n)]   # [n, parent, ..., root]
        for i, b in enumerate(chain):
            if b not in parents:
                parents[b] = chain[i + 1] if i + 1 < len(chain) else None
                names.append(b)
    frames = AL.get_num_frames(seq)
    # unreal.log_warning("DBG tracks %d names %d head in %s poses %d" % (len(tracks), len(names), "head" in names, len(AL.get_bone_poses_for_frame(seq, names, 0, False))))
    keys = {n: ([], [], []) for n in touched}
    # lean axis: the character's side-to-side axis; pick the sign that moves the head forward (+Y) for positive lean
    probe = Pose(names, [to_t(t) for t in AL.get_bone_poses_for_frame(seq, names, 0, False)], parents)
    head0 = probe.cs("head")[0]
    probe.rotate_cs("spine_01", qaxis((1, 0, 0), 10))
    sign = 1.0 if probe.cs("head")[0][1] > head0[1] else -1.0
    for f in range(frames):
        pose = Pose(names, [to_t(t) for t in AL.get_bone_poses_for_frame(seq, names, f, False)], parents)
        for b, share in (("spine_01", 0.4), ("spine_02", 0.35), ("spine_03", 0.25)):
            pose.rotate_cs(b, qaxis((1, 0, 0), sign * lean * share))
        pose.rotate_cs("neck_01", qaxis((1, 0, 0), sign * lean * neck))      # -0.5 = keep looking ahead
        for side, x in (("l", 1.0), ("r", -1.0)):
            sh = pose.cs("upperarm_" + side)[0]
            # hands roughly shoulder-width apart in front of the chest (side axis = X, sign from the bone position)
            inward = -inward_amt if sh[0] > 0 else inward_amt
            if shrug:
                c0, u0 = pose.cs("clavicle_" + side)[0], pose.cs("upperarm_" + side)[0]
                d = norm(sub(u0, c0))
                pose.aim("clavicle_" + side, "upperarm_" + side, norm((d[0], d[1], d[2] + shrug)))

            def blend(bone, child, target):
                # keep a little of the original swing so the arms stay alive
                o = norm(sub(pose.cs(child)[0], pose.cs(bone)[0]))
                return norm(tuple(t + keep * oo for t, oo in zip(norm(target), o)))
            pose.aim("upperarm_" + side, "lowerarm_" + side,
                     blend("upperarm_" + side, "lowerarm_" + side, (arm_dir[0] + inward, arm_dir[1], arm_dir[2])))
            pose.aim("lowerarm_" + side, "hand_" + side,
                     blend("lowerarm_" + side, "hand_" + side, (elbow_dir[0] + inward, elbow_dir[1], elbow_dir[2])))
        for n in touched:
            pos, rot = pose.local[n]
            keys[n][0].append(unreal.Vector(*pos))
            keys[n][1].append(unreal.Quat(rot[0], rot[1], rot[2], rot[3]))
            keys[n][2].append(unreal.Vector(1, 1, 1))
    ctrl = dst.controller
    ctrl.open_bracket(unreal.Text("kid push"), True)
    for n in touched:
        if n not in dst_tracks:
            ctrl.add_bone_track(n, True)
    for n in touched:
        ctrl.set_bone_track_keys(n, keys[n][0], keys[n][1], keys[n][2], True)
    ctrl.close_bracket(True)
    unreal.EditorAssetLibrary.save_loaded_asset(dst)
    unreal.log_warning("ANIM %s dst tracks before %d after %d" % (path, len(dst_tracks), len(AL.get_animation_track_names(dst))))
    print("ANIM", path, frames, "frames, lean sign", sign)


# untouched copies of the mannequin cycles: every pose below is built from these, because the originals get the
# scared style written into them (the locomotion blend space uses them and its samples can't be changed from Python)
ORIG = {"walk": SRC_FWD, "bwd": SRC_BWD, "jog": "/Game/Characters/Mannequins/Anims/Unarmed/Jog/MF_Unarmed_Jog_Fwd",
        "idle": "/Game/Characters/Mannequins/Anims/Unarmed/MM_Idle"}
SRC_DIR = DST + "/Src"
unreal.EditorAssetLibrary.make_directory(SRC_DIR)
SRC = {}
for k, path in ORIG.items():
    copy = SRC_DIR + "/Src_" + k
    if not unreal.EditorAssetLibrary.does_asset_exist(copy):
        unreal.AssetToolsHelpers.get_asset_tools().duplicate_asset("Src_" + k, SRC_DIR, unreal.load_asset(path))
        unreal.EditorAssetLibrary.save_asset(copy)
    SRC[k] = copy

build(SRC["walk"], "A_Kid_Push", lean=22.0, arm_dir=(0, 1.0, -0.05), elbow_dir=(0, 1.0, 0.05))
build(SRC["bwd"], "A_Kid_Pull", lean=-14.0, arm_dir=(0, 1.0, -0.15), elbow_dir=(0, 1.0, -0.05))
# holding the crate without moving: idle legs and breathing, hands on the crate
build(SRC["idle"], "A_Kid_Hold", lean=12.0, arm_dir=(0, 1.0, -0.1), elbow_dir=(0, 1.0, 0.0))
# frightened child: hunched, shoulders up, elbows in, hands pulled up to the chest - written into the cycles the
# locomotion blend space plays (idle / walk / jog forward)
SCARED = dict(arm_dir=(0, 0.25, -1.0), elbow_dir=(0, 0.6, 0.55), shrug=0.3)
build(SRC["idle"], ORIG["idle"], lean=14.0, inward_amt=0.9, keep=0.15, neck=-0.2, **SCARED)
build(SRC["walk"], ORIG["walk"], lean=16.0, inward_amt=0.7, keep=0.35, neck=-0.25, **SCARED)
build(SRC["jog"], ORIG["jog"], lean=24.0, inward_amt=0.6, keep=0.45, neck=-0.35,
      arm_dir=(0, 0.3, -1.0), elbow_dir=(0, 0.7, 0.5), shrug=0.3)
print("ANIMS_DONE")
