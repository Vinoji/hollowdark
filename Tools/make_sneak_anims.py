"""Sneak cycles for the child: /Game/Kid/Anims/A_Kid_SneakWalk and A_Kid_SneakIdle.
Built from the untouched mannequin walk / idle (backups in /Game/Kid/Anims/Src): the hips drop, the knees bend
(two-bone IK keeps every foot exactly where the walk put it), the back bends forward and the arms are held in close."""
import math, os
import unreal

_src = open(os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()),
                         "Tools", "make_push_anims." + "p" + "y")).read()
exec(_src.split("# untouched copies")[0])          # Pose, quaternion helpers, to_t, AL, DST

SRC_DIR = "/Game/Kid/Anims/Src"


def length(v):
    return math.sqrt(sum(c * c for c in v))


def scale(v, s):
    return (v[0] * s, v[1] * s, v[2] * s)


def cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def leg_ik(pose, side, foot_target, foot_rot):
    th, ca, fo = "thigh_" + side, "calf_" + side, "foot_" + side
    hip = pose.cs(th)[0]
    a = length(sub(pose.cs(ca)[0], hip))
    b = length(sub(pose.cs(fo)[0], pose.cs(ca)[0]))
    d_vec = sub(foot_target, hip)
    d = min(length(d_vec), (a + b) * 0.999)
    u = norm(d_vec)
    x = (a * a - b * b + d * d) / (2 * d)
    h = math.sqrt(max(a * a - x * x, 0.0))
    fwd = (0.0, 1.0, 0.0)                                  # knees bend forward (+Y)
    n = sub(fwd, scale(u, sum(p * q for p, q in zip(fwd, u))))
    n = norm(n)
    knee = add(hip, add(scale(u, x), scale(n, h)))
    pose.aim(th, ca, sub(knee, hip))
    pose.aim(ca, fo, sub(foot_target, pose.cs(ca)[0]))
    pose.set_cs_rot(fo, foot_rot)


def build_sneak(src, dst_name, drop, back, lean, arm_dir, elbow_dir, inward_amt=0.5, keep=0.3, neck=-0.6):
    path = DST + "/" + dst_name
    dst = unreal.find_object(None, path + "." + dst_name) or unreal.load_asset(path) or \
        unreal.AssetToolsHelpers.get_asset_tools().duplicate_asset(dst_name, DST, unreal.load_asset(src))
    seq = unreal.load_asset(src)
    tracks = [str(n) for n in AL.get_animation_track_names(seq)]
    dst_tracks = [str(n) for n in AL.get_animation_track_names(dst)]
    touched = ["pelvis", "thigh_l", "thigh_r", "calf_l", "calf_r", "foot_l", "foot_r",
               "spine_01", "spine_02", "spine_03", "clavicle_l", "clavicle_r", "upperarm_l", "upperarm_r",
               "lowerarm_l", "lowerarm_r", "hand_l", "hand_r", "neck_01", "head"]
    parents, names = {}, []
    for n in tracks + touched:
        chain = [str(b) for b in AL.find_bone_path_to_root(seq, n)]
        for i, bn in enumerate(chain):
            if bn not in parents:
                parents[bn] = chain[i + 1] if i + 1 < len(chain) else None
                names.append(bn)
    frames = AL.get_num_frames(seq)
    keys = {n: ([], [], []) for n in touched}
    probe = Pose(names, [to_t(t) for t in AL.get_bone_poses_for_frame(seq, names, 0, False)], parents)
    head0 = probe.cs("head")[0]
    probe.rotate_cs("spine_01", qaxis((1, 0, 0), 10))
    sign = 1.0 if probe.cs("head")[0][1] > head0[1] else -1.0
    for f in range(frames):
        pose = Pose(names, [to_t(t) for t in AL.get_bone_poses_for_frame(seq, names, f, False)], parents)
        feet = {s: pose.cs("foot_" + s) for s in ("l", "r")}
        # lower the hips: pelvis translation is in the root's space (component space for the mannequin)
        pp, pr = pose.local["pelvis"]
        ppar = parents["pelvis"]
        if ppar:
            proot = pose.cs(ppar)[1]
            delta = qrot(qinv(proot), (0.0, -back, -drop))
        else:
            delta = (0.0, -back, -drop)
        pose.local["pelvis"] = (add(pp, delta), pr)
        for s in ("l", "r"):
            leg_ik(pose, s, feet[s][0], feet[s][1])
        for bn, share in (("spine_01", 0.4), ("spine_02", 0.35), ("spine_03", 0.25)):
            pose.rotate_cs(bn, qaxis((1, 0, 0), sign * lean * share))
        pose.rotate_cs("neck_01", qaxis((1, 0, 0), sign * lean * neck))
        for side in ("l", "r"):
            sh = pose.cs("upperarm_" + side)[0]
            inward = -inward_amt if sh[0] > 0 else inward_amt

            def blend(bone, child, target):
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
    ctrl.open_bracket(unreal.Text("kid sneak"), True)
    for n in touched:
        if n not in dst_tracks:
            ctrl.add_bone_track(n, True)
    for n in touched:
        ctrl.set_bone_track_keys(n, keys[n][0], keys[n][1], keys[n][2], True)
    ctrl.close_bracket(True)
    unreal.EditorAssetLibrary.save_loaded_asset(dst)
    print("ANIM", path, frames, "frames")


ARMS = dict(arm_dir=(0, 0.45, -1.0), elbow_dir=(0, 1.0, 0.25))
build_sneak(SRC_DIR + "/Src_walk", "A_Kid_SneakWalk", drop=24.0, back=4.0, lean=32.0, **ARMS)
build_sneak(SRC_DIR + "/Src_idle", "A_Kid_SneakIdle", drop=30.0, back=6.0, lean=30.0, **ARMS)
print("SNEAK_DONE")
