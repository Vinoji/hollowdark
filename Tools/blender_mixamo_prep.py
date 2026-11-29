"""Blender script: turn the Mixamo downloads (Saved/Mixamo/*.fbx, animation-only, root motion in the hips) into one FBX
with a small proxy skin and clean, game-ready clips -> Saved/MixamoPrep/MX_Clips.fbx (Unreal retargets it to the kid).
Per clip: trim, optionally take the travel out of the hips ("in place", the code moves the character), optionally take
out a slow body turn, and pick a loop for cycles.
Run: blender -b -P Tools/blender_mixamo_prep.py"""
import math
import os

import bpy
from mathutils import Matrix, Vector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "Saved", "Mixamo")
OUT = os.path.join(ROOT, "Saved", "MixamoPrep")
os.makedirs(OUT, exist_ok=True)

# name, file, (first, last) frame or None, in_place, straighten_turn, find_loop_in
CLIPS = [
    ("SneakWalk", "Sneak Walk", None, True, False, None),
    ("Push", "Push", None, True, True, (41, 181)),
    ("Pull", "Pull Heavy Object (1)", None, True, True, None),
    ("HurtWalk", "Injured Walk Left Turn", None, True, True, None),
    ("NervousIdle", "Nervously Look Around", None, True, False, None),
    ("LookAround", "Look Around", None, True, False, None),
    ("Kneel", "Kneeling Down", None, False, False, None),
    ("Climb", "Climbing (1)", (66, 140), False, False, None),
]


def load(name):
    bpy.ops.import_scene.fbx(filepath=os.path.join(SRC, name + ".fbx"), automatic_bone_orientation=False)
    arm = [o for o in bpy.context.selected_objects if o.type == "ARMATURE"][0]
    return arm


def yaw_of(m):
    f = m.to_3x3() @ Vector((0, -1, 0))        # Mixamo faces -Y
    return math.atan2(-f.x, -f.y)


def pose_sig(arm, names):
    return [arm.pose.bones[n].matrix_basis.to_quaternion() for n in names]


def find_loop(arm, lo, hi):
    names = [b.name for b in arm.pose.bones if any(k in b.name for k in ("UpLeg", "Leg", "Arm", "Spine"))]
    sigs = {}
    for f in range(lo, hi + 1):
        bpy.context.scene.frame_set(f)
        sigs[f] = pose_sig(arm, names)
    best = None
    for i in range(lo, lo + 40):
        for j in range(i + 24, hi + 1):
            d = sum(1 - abs(a.dot(b)) for a, b in zip(sigs[i], sigs[j]))
            if best is None or d < best[0]:
                best = (d, i, j)
    return best[1], best[2]


def bake(arm, clip, rng, in_place, straighten, loop_in):
    act = arm.animation_data.action
    f0, f1 = (int(act.frame_range[0]), int(act.frame_range[1])) if rng is None else rng
    if loop_in:
        f0, f1 = find_loop(arm, *loop_in)
    sc = bpy.context.scene
    hips = [b for b in arm.pose.bones if b.name.endswith("Hips")][0]
    mw = arm.matrix_world
    frames = list(range(f0, f1 + 1))
    hw = {}
    for f in frames:
        sc.frame_set(f)
        hw[f] = mw @ hips.matrix
    p0, p1 = hw[f0].translation.copy(), hw[f1].translation.copy()
    lul = [b for b in arm.pose.bones if b.name.endswith("LeftUpLeg")][0]
    rul = [b for b in arm.pose.bones if b.name.endswith("RightUpLeg")][0]
    yaws, prev = {}, None
    for f in frames:
        sc.frame_set(f)
        side = (mw @ rul.head) - (mw @ lul.head)          # facing = 90 degrees from the hip line
        y = math.atan2(side.y, side.x)
        if prev is not None:                              # unwrap so averaging never jumps across +-180
            while y - prev > math.pi:
                y -= 2 * math.pi
            while y - prev < -math.pi:
                y += 2 * math.pi
        yaws[f] = prev = y
    # slow turn = yaw smoothed over ~0.5 s (keeps the natural hip sway); we take the slow part out
    smooth = {}
    for f in frames:
        win = [yaws[g] for g in frames if abs(g - f) <= 8]
        smooth[f] = sum(win) / len(win)
    rest = None
    poses = {}
    for f in frames:
        sc.frame_set(f)
        t = (f - f0) / max(1, f1 - f0)
        local = {b.name: b.matrix_basis.copy() for b in arm.pose.bones}
        m = hw[f].copy()
        if straighten:
            # rotate so the hip line is square to the walking axis (Mixamo forward = -Y: hip line along X)
            turn = smooth[f] - (0.0 if abs(smooth[f]) < math.pi / 2 else math.pi)
            rot = Matrix.Rotation(-turn, 4, "Z")
            pos = m.translation.copy()
            m = Matrix.Translation(pos) @ rot @ Matrix.Translation(-pos) @ m
            # straightening leaves the travel direction rotated too: handled by the in-place below
        # every clip starts with the hips over the origin (the capsule), else the body floats off the character
        if in_place and straighten:
            # a curved path: pin the hips over the origin (the small hip sway goes with it)
            m.translation.x, m.translation.y = 0.0, 0.0
        elif in_place:
            # a straight path: take out the steady travel, keep the sway
            drift = p0.lerp(p1, t)
            m.translation = m.translation - Vector((drift.x, drift.y, 0))
        else:
            m.translation = m.translation - Vector((p0.x, p0.y, 0))
        poses[f] = (local, m)
    new = bpy.data.actions.new(clip)
    new.use_fake_user = True
    arm.animation_data.action = new
    for i, f in enumerate(frames):
        local, m = poses[f]
        for b in arm.pose.bones:
            b.matrix_basis = local[b.name]
        hips.matrix = mw.inverted() @ m
        bpy.context.view_layer.update()
        for b in arm.pose.bones:
            b.keyframe_insert("rotation_quaternion", frame=i + 1)
            if b == hips:
                b.keyframe_insert("location", frame=i + 1)
    new.frame_range = (1, len(frames))
    print("CLIP", clip, "frames", f0, f1, "->", len(frames))
    return new


bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.scene.render.fps = 30
actions = []
base = None
for clip, fname, rng, in_place, straighten, loop_in in CLIPS:
    arm = load(fname)
    for b in arm.pose.bones:
        b.rotation_mode = "QUATERNION"
    actions.append(bake(arm, clip, rng, in_place, straighten, loop_in))
    if base is None:
        base = arm
        base.name = "MX_Armature"
    else:
        bpy.data.objects.remove(arm, do_unlink=True)
for a in list(bpy.data.actions):
    if a not in actions:
        bpy.data.actions.remove(a)

# proxy skin: one small triangle at every bone head, weighted 1 to that bone (Unreal needs a mesh to make a skeleton)
mw = base.matrix_world
base.animation_data.action = None
for b in base.pose.bones:
    b.matrix_basis = Matrix.Identity(4)
bpy.context.view_layer.update()
verts, faces, groups = [], [], []
for b in base.data.bones:
    h = mw @ b.head_local
    n = len(verts)
    verts += [h, h + Vector((0.01, 0, 0)), h + Vector((0, 0, 0.01))]
    faces.append((n, n + 1, n + 2))
    groups.append(b.name)
me = bpy.data.meshes.new("MX_Proxy")
me.from_pydata([tuple(v) for v in verts], [], faces)
ob = bpy.data.objects.new("MX_Proxy", me)
bpy.context.scene.collection.objects.link(ob)
for i, g in enumerate(groups):
    vg = ob.vertex_groups.new(name=g)
    vg.add([i * 3, i * 3 + 1, i * 3 + 2], 1.0, "REPLACE")
ob.parent = base
mod = ob.modifiers.new("Armature", "ARMATURE")
mod.object = base
ob.matrix_parent_inverse = base.matrix_world.inverted()

bpy.ops.object.select_all(action="DESELECT")
base.select_set(True)
ob.select_set(True)
bpy.context.view_layer.objects.active = base
bpy.context.scene.frame_start, bpy.context.scene.frame_end = 1, 300
bpy.ops.export_scene.fbx(filepath=os.path.join(OUT, "MX_Clips.fbx"), use_selection=True,
                         object_types={"ARMATURE", "MESH"}, add_leaf_bones=False, use_armature_deform_only=False,
                         bake_anim=True, bake_anim_use_all_actions=True, bake_anim_use_nla_strips=False,
                         bake_anim_force_startend_keying=True, bake_anim_simplify_factor=0.0,
                         axis_forward="-Y", axis_up="Z", apply_scale_options="FBX_SCALE_ALL")
print("MX_DONE", [a.name for a in actions])
