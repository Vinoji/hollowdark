"""Blender script: rigged + animated versions of the Lost Forest enemies.
Each enemy family gets an armature; every low-poly part from blender_lost_forest.py is bound rigidly to its bone
(weight 1 - right for armour plates, robot limbs and the faceted beasts). Animation clips are keyframed on every frame
(30 fps) from smooth periodic curves, so loops join seamlessly. Exports Saved/LostForestRigs/SK_LF_<Name>.fbx with all
clips as takes; Tools/lost_forest_rigs_import.py brings them in as skeletal meshes + anim sequences.
Rest pose = the bind pose (legs straight under the body); bones all point up (+Z) so every bone shares one axis frame:
rotations below are given in the character's axes (X forward, Y left, Z up), degrees.
Run: blender -b -P Tools/blender_lost_forest_rigs.py"""
import math
import os

_here = os.path.dirname(os.path.abspath(__file__))
_code = open(os.path.join(_here, "blender_lost_forest.py"), encoding="utf-8").read()
exec(_code[:_code.index("# ================================================================ export everything")])

import bpy  # noqa: E402
import bmesh  # noqa: E402
from mathutils import Euler, Matrix, Quaternion, Vector  # noqa: E402

OUT = os.path.join(os.path.dirname(_here), "Saved", "LostForestRigs")
os.makedirs(OUT, exist_ok=True)
FPS = 30
TAU = 2 * math.pi


def s1(p):
    return math.sin(TAU * p)


def c1(p):
    return math.cos(TAU * p)


def smooth(a, b, x):
    x = max(0.0, min(1.0, (x - a) / (b - a)))
    return x * x * (3 - 2 * x)


class Rig:
    def __init__(self, name):
        self.name = name
        self.bones = []          # (name, head, parent)
        self.parts = []          # (bone, fn, matrix, args, kw)
        self.clips = []          # (clip name, frames, fn(t) -> {bone: (rot_deg_xyz, loc_xyz)})

    def bone(self, name, head, parent=None):
        self.bones.append((name, Vector(head), parent))

    def part(self, bone, fn, m, *args, **kw):
        self.parts.append((bone, fn, m, args, kw))

    def clip(self, name, seconds, fn):
        self.clips.append((name, max(2, int(round(seconds * FPS))), fn))

    # ------------------------------------------------------------ build + export
    def export(self):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        scene = bpy.context.scene
        scene.render.fps = FPS
        mats = [bpy.data.materials.new(n) for n in SLOTS]

        arm_data = bpy.data.armatures.new(self.name + "_Skeleton")
        arm = bpy.data.objects.new(self.name, arm_data)
        scene.collection.objects.link(arm)
        bpy.context.view_layer.objects.active = arm
        bpy.ops.object.mode_set(mode="EDIT")
        eb = {}
        for name, head, parent in self.bones:
            b = arm_data.edit_bones.new(name)
            b.head = head
            b.tail = head + Vector((0, 0, 0.08))
            b.roll = 0.0
            if parent:
                b.parent = eb[parent]
            eb[name] = b
        bpy.ops.object.mode_set(mode="OBJECT")

        # one mesh object per part, rigidly weighted to its bone, then joined
        objs = []
        for i, (bone, fn, m, args, kw) in enumerate(self.parts):
            k = Kit()  # noqa: F821
            fn(k, *args, **kw)
            bmesh.ops.transform(k.bm, matrix=m, verts=k.bm.verts)
            if m.determinant() < 0:
                bmesh.ops.reverse_faces(k.bm, faces=k.bm.faces[:])
            me = bpy.data.meshes.new("%s_p%d" % (self.name, i))
            k.bm.to_mesh(me)
            k.bm.free()
            for mt in mats:
                me.materials.append(mt)
            ob = bpy.data.objects.new(me.name, me)
            scene.collection.objects.link(ob)
            vg = ob.vertex_groups.new(name=bone)
            vg.add(list(range(len(me.vertices))), 1.0, "REPLACE")
            objs.append(ob)
        bpy.ops.object.select_all(action="DESELECT")
        for ob in objs:
            ob.select_set(True)
        bpy.context.view_layer.objects.active = objs[0]
        bpy.ops.object.join()
        body = bpy.context.view_layer.objects.active
        body.name = self.name + "_Mesh"
        me = body.data
        bm = bmesh.new()
        bm.from_mesh(me)
        bm.normal_update()
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        bm.to_mesh(me)
        bm.free()
        for p in me.polygons:
            p.use_smooth = False
        used = sorted({p.material_index for p in me.polygons})
        for i in reversed(range(len(SLOTS))):
            if i not in used:
                body.active_material_index = i
                bpy.ops.object.material_slot_remove()
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.02)
        bpy.ops.object.mode_set(mode="OBJECT")
        body.parent = arm
        mod = body.modifiers.new("Armature", "ARMATURE")
        mod.object = arm

        # clips
        arm.animation_data_create()
        rest = {b.name: b.matrix_local.to_3x3() for b in arm_data.bones}
        for pb in arm.pose.bones:
            pb.rotation_mode = "QUATERNION"
        for clip_name, frames, fn in self.clips:
            act = bpy.data.actions.new(clip_name)
            act.use_fake_user = True
            arm.animation_data.action = act
            for f in range(frames + 1):
                pose = fn(f / frames)
                for pb in arm.pose.bones:
                    rot, loc = pose.get(pb.name, ((0, 0, 0), (0, 0, 0)))
                    r0 = rest[pb.name]
                    q = Euler([math.radians(a) for a in rot], "XYZ").to_matrix()
                    pb.rotation_quaternion = (r0.inverted() @ q @ r0).to_quaternion()
                    pb.location = r0.inverted() @ Vector(loc)
                    pb.keyframe_insert("rotation_quaternion", frame=f + 1)
                    pb.keyframe_insert("location", frame=f + 1)
            act.use_frame_range = True
            act.frame_start, act.frame_end = 1, frames + 1
        scene.frame_start = 1
        scene.frame_end = max(f for _, f, _ in self.clips) + 1
        for pb in arm.pose.bones:
            pb.rotation_quaternion = Quaternion()
            pb.location = Vector()

        bpy.ops.object.select_all(action="DESELECT")
        arm.select_set(True)
        body.select_set(True)
        path = os.path.join(OUT, self.name + ".fbx")
        bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={"ARMATURE", "MESH"},
                                 apply_scale_options="FBX_SCALE_UNITS", mesh_smooth_type="FACE", add_leaf_bones=False,
                                 use_armature_deform_only=False, armature_nodetype="NULL",
                                 primary_bone_axis="Y", secondary_bone_axis="X",
                                 axis_forward="-Y", axis_up="Z",
                                 bake_anim=True, bake_anim_use_all_actions=True, bake_anim_use_nla_strips=False,
                                 bake_anim_force_startend_keying=True, bake_anim_simplify_factor=0.0, bake_anim_step=1.0)
        print("RIG", self.name, len(self.bones), "bones", len(me.polygons), "faces, clips",
              [(c, f) for c, f, _ in self.clips])


# ================================================================ HOUND rig (hound / sentry dog / alpha)
HOUND_LEGS = {"fl": (0.42, 0.12), "fr": (0.42, -0.12), "bl": (-0.42, 0.12), "br": (-0.42, -0.12)}
HOUND_Z = 0.8


def hound_rig(name, spikes=0, armor=False, lamp=False):
    r = Rig(name)
    r.bone("root", (0, 0, 0))
    r.bone("body", (0, 0, HOUND_Z), "root")
    r.bone("head", (0.55, 0, HOUND_Z + 0.1), "body")
    r.bone("tail", (-0.55, 0, HOUND_Z + 0.05), "body")
    r.part("body", hound_body, M((0, 0, HOUND_Z)), spikes, armor)
    r.part("head", hound_head, M((0.55, 0, HOUND_Z + 0.1), (0, -12, 0)), lamp)
    r.part("tail", hound_tail, M((-0.55, 0, HOUND_Z + 0.05), (0, -15, 0)))
    for leg, (x, y) in HOUND_LEGS.items():
        hip_z = HOUND_Z - 0.05
        r.bone("thigh_" + leg, (x, y, hip_z), "body")
        r.bone("shin_" + leg, (x, y, hip_z - 0.36), "thigh_" + leg)
        r.part("thigh_" + leg, hound_leg_upper, M((x, y, hip_z)))
        r.part("shin_" + leg, hound_leg_lower, M((x, y, hip_z - 0.36), (0, 25 if x < 0 else -10, 0)))

    def legs(pose, t, phases, amp_f, amp_b, lift, base=0.0):
        for leg, ph in phases.items():
            p = (t + ph) % 1.0
            front = leg[0] == "f"
            amp = amp_f if front else amp_b
            th = -amp * s1(p) + base                     # negative = leg forward
            kn = lift * max(0.0, c1(p)) ** 1.5           # knee / hock folds while the foot travels forward
            pose["thigh_" + leg] = ((0, th, 0), (0, 0, 0))
            pose["shin_" + leg] = ((0, kn if front else kn * 0.55, 0), (0, 0, 0))

    def idle(t):
        p = {"body": ((0, 1.0 * s1(t), 0), (0, 0, 0.008 * s1(t * 2))),
             "head": ((0, 4 * s1(t + 0.2), 9 * s1(t)), (0, 0, 0)),
             "tail": ((0, 0, 12 * s1(t * 2)), (0, 0, 0))}
        return p

    def walk(t):
        p = {"body": ((2 * s1(t), 0, 2 * s1(t)), (0, 0, 0.015 * c1(2 * t))),
             "head": ((0, -3 * c1(2 * t), 4 * s1(t)), (0, 0, 0)),
             "tail": ((0, 0, 10 * s1(t)), (0, 0, 0))}
        legs(p, t, {"bl": 0.0, "fl": 0.25, "br": 0.5, "fr": 0.75}, 20, 22, 38)
        return p

    def run(t):
        p = {"body": ((0, 7 * s1(t), 0), (0, 0, 0.05 * abs(s1(t)))),
             "head": ((0, -8 * s1(t), 0), (0, 0, 0)),
             "tail": ((0, -20 + 10 * s1(t), 0), (0, 0, 0))}
        legs(p, t, {"fl": 0.0, "fr": 0.08, "bl": 0.5, "br": 0.58}, 36, 36, 58)
        return p

    def sniff(t):
        p = {"body": ((0, 6, 3 * s1(t)), (0, 0, -0.04)),
             "head": ((0, 38 + 6 * s1(t * 4), 14 * s1(t)), (0, 0, 0)),
             "tail": ((0, 0, 6 * s1(t * 2)), (0, 0, 0))}
        for leg in ("fl", "fr"):
            p["thigh_" + leg] = ((0, -8, 0), (0, 0, 0))
            p["shin_" + leg] = ((0, 14, 0), (0, 0, 0))
        return p

    def pounce(t):
        crouch = smooth(0.0, 0.35, t) * (1 - smooth(0.35, 0.5, t))
        air = smooth(0.38, 0.55, t) * (1 - smooth(0.75, 0.95, t))
        p = {"body": ((0, 8 * crouch - 14 * air, 0), (0, 0, -0.16 * crouch + 0.3 * air)),
             "head": ((0, -10 * air + 10 * crouch, 0), (0, 0, 0)),
             "tail": ((0, -30 * air, 0), (0, 0, 0))}
        for leg in ("fl", "fr"):
            p["thigh_" + leg] = ((0, 20 * crouch - 65 * air, 0), (0, 0, 0))
            p["shin_" + leg] = ((0, 30 * crouch + 20 * air, 0), (0, 0, 0))
        for leg in ("bl", "br"):
            p["thigh_" + leg] = ((0, -30 * crouch + 55 * air, 0), (0, 0, 0))
            p["shin_" + leg] = ((0, 40 * crouch - 20 * air, 0), (0, 0, 0))
        return p

    def snarl(t):
        jerk = max(0.0, s1(t * 3)) ** 3
        p = {"body": ((0, 5, 0), (-0.03, 0, -0.06)),
             "head": ((0, 8 - 10 * jerk, 4 * s1(t)), (0, 0, 0)),
             "tail": ((0, 25, 0), (0, 0, 0))}
        for leg in HOUND_LEGS:
            p["thigh_" + leg] = ((0, -12 if leg[0] == "f" else 14, 0), (0, 0, 0))
            p["shin_" + leg] = ((0, 18, 0), (0, 0, 0))
        return p

    def bite(t):
        """The catch: braced low on the front legs, head down over the prey, shaking it (loops)."""
        shake = s1(t * 2)                                   # two head shakes per loop
        tug = 0.5 + 0.5 * s1(t * 2 + 0.25)
        p = {"body": ((4 * shake, 12, 5 * shake), (-0.03 * tug, 0, -0.12)),
             "head": ((14 * shake, 30 + 6 * tug, 22 * shake), (0, 0, 0)),
             "tail": ((0, -28, 14 * s1(t * 4)), (0, 0, 0))}
        for leg in ("fl", "fr"):
            p["thigh_" + leg] = ((0, -26, 0), (0, 0, 0))
            p["shin_" + leg] = ((0, 34, 0), (0, 0, 0))
        for leg in ("bl", "br"):
            p["thigh_" + leg] = ((0, 16 + 6 * tug, 0), (0, 0, 0))
            p["shin_" + leg] = ((0, 10, 0), (0, 0, 0))
        return p

    def sleep(t):
        """Lying curled up, chin on the front paws, slow breathing (the ambush dog before it wakes)."""
        breath = s1(t)
        p = {"body": ((0, 2, 0), (0, 0, -0.47 + 0.012 * breath)),
             "head": ((0, 22 - 2 * breath, -8), (0, 0, 0)),
             "tail": ((0, 18, 55), (0, 0, 0))}
        for leg in ("fl", "fr"):
            p["thigh_" + leg] = ((0, -78, 0), (0, 0, 0))     # front legs stretched forward on the ground
            p["shin_" + leg] = ((0, 6, 0), (0, 0, 0))
        for leg in ("bl", "br"):
            p["thigh_" + leg] = ((0, -55, 0), (0, 0, 0))     # hind legs folded under the body
            p["shin_" + leg] = ((0, 125, 0), (0, 0, 0))
        return p

    def wake(t):
        """From asleep to standing in one go, head snapping up at the end (plays once)."""
        w = 1.0 - smooth(0.05, 0.75, t)
        base = sleep(0.0)
        p = {}
        for b, (rot, loc) in base.items():
            p[b] = (tuple(v * w for v in rot), tuple(v * w for v in loc))
        jerk = smooth(0.55, 0.8, t) * (1 - smooth(0.85, 1.0, t))
        r_, l_ = p["head"]
        p["head"] = ((r_[0], r_[1] - 14 * jerk, r_[2]), l_)
        return p

    r.clip("Idle", 2.4, idle)
    r.clip("Sleep", 3.2, sleep)
    r.clip("WakeUp", 0.8, wake)
    r.clip("Walk", 1.0, walk)
    r.clip("Run", 0.53, run)
    r.clip("Sniff", 1.6, sniff)
    r.clip("Bite", 0.55, bite)
    r.clip("Pounce", 1.0, pounce)
    r.clip("Snarl", 1.2, snarl)
    return r


# ================================================================ WALKER rig (patrol quad / guardian mech boss)
def walker_rig(name, boss=False):
    s = 2.2 if boss else 1.0
    z = 1.24
    r = Rig(name)
    r.bone("root", (0, 0, 0))
    r.bone("body", (0, 0, z * s), "root")
    r.part("body", walker_body, M((0, 0, z * s), scale=s), boss)
    legs = {}
    for x in (0.5, -0.5):
        for sy in (1, -1):
            sx = 1 if x > 0 else -1
            leg = ("f" if x > 0 else "b") + ("l" if sy > 0 else "r")
            hip = (x * s, sy * 0.48 * s, (z - 0.12) * s)
            knee = (hip[0] + sx * KNEE[0] * s, hip[1] + sy * KNEE[1] * s, hip[2] + KNEE[2] * s)  # noqa: F821
            r.bone("hip_" + leg, hip, "root")
            r.bone("knee_" + leg, knee, "hip_" + leg)
            r.part("hip_" + leg, walker_leg_upper, M(hip, scale=(sx * s, sy * s, s)))
            r.part("knee_" + leg, walker_leg_lower, M(knee, scale=(sx * s, sy * s, s)))
            legs[leg] = (sx, sy)
    foot_y = 0.42 * s

    def step(pose, t, phases, stride, lift):
        for leg, ph in phases.items():
            sx, sy = legs[leg]
            p = (t + ph) % 1.0
            dx = stride * s * (-c1(p)) * 0.5                 # foot travels forward while sin(p) > 0
            up = lift * max(0.0, s1(p)) ** 1.3
            yaw = -math.degrees(dx / (sy * foot_y))
            pose["hip_" + leg] = ((sy * up, 0, yaw), (0, 0, 0))
            pose["knee_" + leg] = ((-sy * up * 0.55, 0, 0), (0, 0, 0))

    def idle(t):
        p = {"body": ((1.0 * s1(t), 0, 3 * s1(t)), (0, 0, 0.012 * s * s1(2 * t)))}
        return p

    def walk(t):
        p = {"body": ((2 * s1(t), 0, 0), (0, 0, 0.025 * s * c1(2 * t)))}
        step(p, t, {"fl": 0.0, "br": 0.0, "fr": 0.5, "bl": 0.5}, 0.42, 16)
        return p

    def chase(t):
        p = {"body": ((3 * s1(t), -4, 0), (0, 0, 0.05 * s * c1(2 * t)))}
        step(p, t, {"fl": 0.0, "br": 0.05, "fr": 0.5, "bl": 0.55}, 0.62, 24)
        return p

    def scan(t):
        sweep = 14 * s1(t)
        p = {"body": ((0, 6, sweep), (0, 0, -0.1 * s))}
        for leg, (sx, sy) in legs.items():
            p["hip_" + leg] = ((-sy * 6, 0, 0), (0, 0, 0))
            p["knee_" + leg] = ((sy * 6, 0, 0), (0, 0, 0))
        return p

    def investigate(t):
        tilt = smooth(0.1, 0.3, t) * (1 - smooth(0.7, 0.9, t))
        p = {"body": ((10 * tilt * s1(t * 2), 9 * tilt, 6 * s1(t)), (0, 0, -0.05 * s * tilt))}
        return p

    r.clip("Idle", 3.0, idle)
    r.clip("Walk", 1.6, walk)
    r.clip("Chase", 0.9, chase)
    r.clip("Scan", 4.0, scan)
    r.clip("Investigate", 2.5, investigate)
    return r


# ================================================================ CRAWLER rig
def crawler_rig():
    r = Rig("SK_LF_Crawler")
    r.bone("root", (0, 0, 0))
    r.bone("body", (0, 0, 0.26), "root")
    r.part("body", crawler_body, M((0, 0, 0.26)))
    legs = {}
    for i, x in enumerate((0.16, 0.0, -0.16)):
        for sy in (1, -1):
            leg = "leg%d%s" % (i, "l" if sy > 0 else "r")
            r.bone(leg, (x, sy * 0.18, 0.24), "body")
            r.part(leg, crawler_leg, M((x, sy * 0.18, 0.24), (0, 0, x * 60 * sy), scale=(1, sy, 1)))
            group = (i + (0 if sy > 0 else 1)) % 2
            legs[leg] = (sy, group)

    def crawl(t):
        p = {"body": ((2 * s1(2 * t), 0, 0), (0, 0, 0.012 * c1(2 * t)))}
        for leg, (sy, g) in legs.items():
            ph = (t + 0.5 * g) % 1.0
            dx = 0.07 * (-c1(ph))
            up = 22 * max(0.0, s1(ph))
            p[leg] = ((sy * up, 0, -math.degrees(dx / (sy * 0.36))), (0, 0, 0))
        return p

    def idle(t):
        p = {"body": ((0, 2 * s1(t), 0), (0, 0, 0.006 * s1(2 * t)))}
        for leg, (sy, g) in legs.items():
            twitch = 6 * max(0.0, s1(t * 2 + g * 0.37)) ** 6
            p[leg] = ((sy * twitch, 0, 0), (0, 0, 0))
        return p

    def alarm(t):
        p = {"body": ((0, -10, 8 * s1(t * 4)), (0, 0, 0.03))}
        for leg, (sy, g) in legs.items():
            p[leg] = ((sy * 8, 0, 0), (0, 0, 0))
        return p

    r.clip("Idle", 2.0, idle)
    r.clip("Crawl", 0.5, crawl)
    r.clip("Alarm", 1.0, alarm)
    return r


# ================================================================ HUMANOID BOT rig (security / worker / enforcer / riot)
def bot_rig(name, b=1.0, light=RED, shield=False, baton=False, kind=None):
    r = Rig(name)
    r.bone("root", (0, 0, 0))
    r.bone("pelvis", (0, 0, 0.92), "root")
    r.bone("spine", (0, 0, 1.04), "pelvis")
    r.bone("head", (0, 0, 1.60), "spine")
    r.part("pelvis", bot_pelvis, M((0, 0, 0.92)), b)
    r.part("spine", bot_torso, M((0, 0, 1.04)), b, light, kind)
    r.part("head", bot_head, M((0, 0, 1.60)), kind)
    for side, sy in (("l", 1), ("r", -1)):
        sh = (0, sy * 0.3 * b, 1.54)
        el = (0, sy * 0.3 * b, 1.21)
        hp = (0, sy * 0.1 * b, 0.88)
        kn = (0, sy * 0.1 * b, 0.43)
        r.bone("upperarm_" + side, sh, "spine")
        r.bone("lowerarm_" + side, el, "upperarm_" + side)
        r.bone("thigh_" + side, hp, "pelvis")
        r.bone("shin_" + side, kn, "thigh_" + side)
        r.part("upperarm_" + side, bot_upper_arm, M(sh), b)
        r.part("lowerarm_" + side, bot_lower_arm, M(el), b)
        r.part("thigh_" + side, bot_thigh, M(hp), b)
        r.part("shin_" + side, bot_shin, M(kn), b)
    if shield:
        r.part("lowerarm_l", riot_shield, M((0.3, 0.42 * b, 1.0)))
    if baton:
        r.part("lowerarm_r", baton_part, M((0.06, -0.3 * b, 0.9), (0, 0, 0)))

    def gait(p, t, thigh, knee, arm, elbow, lean, bob):
        for side, ph in (("l", 0.0), ("r", 0.5)):
            q = (t + ph) % 1.0
            p["thigh_" + side] = ((0, -thigh * s1(q), 0), (0, 0, 0))
            p["shin_" + side] = ((0, knee * max(0.0, c1(q - 0.08)) ** 1.4 + 4, 0), (0, 0, 0))
            p["upperarm_" + side] = ((0, arm * s1(q), 0), (0, 0, 0))
            p["lowerarm_" + side] = ((0, -elbow, 0), (0, 0, 0))
        p["pelvis"] = ((0, 0, 5 * s1(t)), (0, 0, -bob * 0.5 + bob * abs(c1(t))))
        p["spine"] = ((0, lean, -7 * s1(t)), (0, 0, 0))
        p["head"] = ((0, -lean * 0.5, 2 * s1(t)), (0, 0, 0))

    def idle(t):
        return {"spine": ((0, 1.5 * s1(t), 2 * s1(t * 0.5 + 0.1)), (0, 0, 0)),
                "head": ((0, 2 * s1(t + 0.3), 10 * s1(t * 0.5)), (0, 0, 0)),
                "upperarm_l": ((-3, 2 * s1(t), 0), (0, 0, 0)), "upperarm_r": ((3, 2 * s1(t + 0.5), 0), (0, 0, 0)),
                "lowerarm_l": ((0, -10, 0), (0, 0, 0)), "lowerarm_r": ((0, -10, 0), (0, 0, 0)),
                "pelvis": ((0, 0, 0), (0, 0, 0.005 * s1(t * 2)))}

    def walk(t):
        p = {}
        gait(p, t, 17, 32, 16, 16, 3, 0.02)
        return p

    def run(t):
        p = {}
        gait(p, t, 32, 72, 30, 88, 12, 0.05)
        return p

    def carry(t):
        p = {}
        gait(p, t, 20, 36, 0, 0, 5, 0.02)
        for side in ("l", "r"):
            p["upperarm_" + side] = ((0, -24 + 2 * s1(t * 2), 0), (0, 0, 0))
            p["lowerarm_" + side] = ((0, -68, 0), (0, 0, 0))
        return p

    def operate(t):
        return {"spine": ((0, 22, 3 * s1(t)), (0, 0, 0)), "head": ((0, 14, 6 * s1(t * 0.5)), (0, 0, 0)),
                "upperarm_l": ((0, -48 + 8 * max(0.0, s1(t * 2)), 0), (0, 0, 0)),
                "upperarm_r": ((0, -40 + 8 * max(0.0, s1(t * 2 + 0.5)), 0), (0, 0, 0)),
                "lowerarm_l": ((0, -38, 0), (0, 0, 0)), "lowerarm_r": ((0, -45, 0), (0, 0, 0)),
                "thigh_l": ((0, -6, 0), (0, 0, 0)), "thigh_r": ((0, -6, 0), (0, 0, 0)),
                "shin_l": ((0, 12, 0), (0, 0, 0)), "shin_r": ((0, 12, 0), (0, 0, 0)),
                "pelvis": ((0, 0, 0), (0, 0, -0.03))}

    def alert(t):
        look = 35 * (smooth(0.05, 0.2, t) - 2 * smooth(0.4, 0.55, t) + smooth(0.8, 0.95, t))
        return {"spine": ((0, -4, look * 0.3), (0, 0, 0)), "head": ((0, -6, look), (0, 0, 0)),
                "upperarm_r": ((0, -55, 0), (0, 0, 0)), "lowerarm_r": ((0, -40, 0), (0, 0, 0)),
                "upperarm_l": ((-8, -10, 0), (0, 0, 0)), "lowerarm_l": ((0, -25, 0), (0, 0, 0)),
                "thigh_l": ((0, -10, 0), (0, 0, 0)), "thigh_r": ((0, 10, 0), (0, 0, 0)),
                "shin_l": ((0, 8, 0), (0, 0, 0)), "shin_r": ((0, 8, 0), (0, 0, 0)),
                "pelvis": ((0, 0, 0), (0, 0, -0.02))}

    def grab(t):
        """The catch: both arms out holding the child up, leaning back a little, shaking him (loops)."""
        shake = s1(t * 2)
        lift = 0.5 + 0.5 * s1(t)
        p = {"pelvis": ((0, 0, 3 * shake), (0, 0, -0.02)),
             "spine": ((0, -6 + 2 * lift, 6 * shake), (0, 0, 0)),
             "head": ((0, 12, -4 * shake), (0, 0, 0)),
             "thigh_l": ((0, -14, 0), (0, 0, 0)), "thigh_r": ((0, 12, 0), (0, 0, 0)),
             "shin_l": ((0, 12, 0), (0, 0, 0)), "shin_r": ((0, 10, 0), (0, 0, 0))}
        for side, sg in (("l", 1), ("r", -1)):
            p["upperarm_" + side] = ((sg * 6, -78 - 8 * lift + 4 * shake * sg, 0), (0, 0, 0))
            p["lowerarm_" + side] = ((0, -24 - 10 * lift, 0), (0, 0, 0))
        return p

    r.clip("Idle", 3.0, idle)
    r.clip("Walk", 1.2, walk)
    r.clip("Run", 0.7, run)
    r.clip("Carry", 1.3, carry)
    r.clip("Grab", 0.9, grab)
    r.clip("Operate", 1.6, operate)
    r.clip("Alert", 2.4, alert)
    return r


# ================================================================ DRONE rig
def drone_rig(name, kind):
    sc = {"scout": 1.0, "search": 1.35, "alarm": 1.15, "snare": 1.25, "heavy": 1.6}[kind]
    r = Rig(name)
    r.bone("root", (0, 0, 0))
    r.bone("body", (0, 0, 0), "root")
    r.part("body", drone_body, M(), kind)
    rotors = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            nm = "rotor_%s%s" % ("f" if sx > 0 else "b", "l" if sy > 0 else "r")
            pos = (sx * 0.32 * sc, sy * 0.32 * sc, 0.075 * sc)
            r.bone(nm, pos, "body")
            r.part(nm, rotor, M(pos))
            rotors.append((nm, sx * sy))

    def spin(p, t, turns):
        for nm, d in rotors:
            p[nm] = ((0, 0, d * (360.0 * turns * t) % 360.0), (0, 0, 0))

    def hover(t):
        p = {"body": ((3 * s1(t), 2 * s1(t + 0.25), 0), (0, 0, 0.05 * s1(t)))}
        spin(p, t, 10)
        return p

    def fly(t):
        p = {"body": ((2 * s1(t), 14, 0), (0, 0, 0.04 * s1(t)))}
        spin(p, t, 5)
        return p

    def scan(t):
        p = {"body": ((0, 10, 28 * s1(t)), (0, 0, 0.03 * s1(2 * t)))}
        spin(p, t, 20)
        return p

    def alert(t):
        p = {"body": ((6 * s1(t * 4), -6 + 3 * s1(t * 3), 10 * s1(t * 2)), (0, 0, 0.04 * s1(t * 2)))}
        spin(p, t, 5)
        return p

    r.clip("Hover", 2.0, hover)
    r.clip("Fly", 1.0, fly)
    r.clip("Scan", 4.0, scan)
    r.clip("Alert", 1.0, alert)
    return r


RIGS = [
    lambda: hound_rig("SK_LF_Hound"),
    lambda: hound_rig("SK_LF_SentryDog", armor=True, lamp=True),
    lambda: hound_rig("SK_LF_AlphaHound", spikes=1),
    lambda: walker_rig("SK_LF_Walker"),
    lambda: walker_rig("SK_LF_GuardianMech", boss=True),
    crawler_rig,
    lambda: bot_rig("SK_LF_SecurityBot", light=LIGHT, kind="security"),
    lambda: bot_rig("SK_LF_WorkerBot", light=LIGHT),
    lambda: bot_rig("SK_LF_Enforcer", b=1.45, baton=True, kind="enforcer"),
    lambda: bot_rig("SK_LF_RiotUnit", b=1.25, shield=True, baton=True, kind="riot"),
    lambda: drone_rig("SK_LF_ScoutDrone", "scout"),
    lambda: drone_rig("SK_LF_SearchDrone", "search"),
    lambda: drone_rig("SK_LF_AlarmDrone", "alarm"),
    lambda: drone_rig("SK_LF_SnareDrone", "snare"),
    lambda: drone_rig("SK_LF_HeavyDrone", "heavy"),
]
done, bad = 0, []
for mk in RIGS:
    try:
        mk().export()
        done += 1
    except Exception as e:
        import traceback
        traceback.print_exc()
        bad.append(repr(e))
print("RIGS_DONE", done, "failed", bad)
