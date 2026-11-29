"""Turn a placed HollowHunter into one of the rigged Lost Forest enemies (Tools/lost_forest_rigs_import.py):
same patrol / search / chase brain, new body, clips and headlamp height. Used by stealth_level.py (hunter(kind=...))
and by Saved/patch-style scripts on an existing level:  import / exec this file, then robotize(hunter_actor, "Hound").

Rigs face +X with their feet at z = 0 (the mannequin faces +Y, so the hunter's mesh yaw goes from -90 to 0).
Clip speeds (cm/s the cycle covers) come from the rig gaits in Tools/blender_lost_forest_rigs.py."""
import unreal

R = "/Game/LostForest/Characters/"
# kind: mesh scale, walk / run clip speed, headlamp (x, z) relative to the capsule centre (feet at -104)
KINDS = {
    "SecurityBot": dict(scale=1.0, walk=95.0, run=280.0, lamp=(16.0, 76.0)),     # lamp = the eye slits
    "Enforcer": dict(scale=1.0, walk=95.0, run=280.0, lamp=(16.0, 76.0)),
    "RiotUnit": dict(scale=1.0, walk=95.0, run=280.0, lamp=(16.0, 76.0)),
    "Hound": dict(scale=0.95, walk=85.0, run=260.0, lamp=(84.0, 2.0)),
    "SentryDog": dict(scale=0.95, walk=85.0, run=260.0, lamp=(84.0, 2.0)),
}


def robotize(h, kind):
    k = KINDS[kind]
    m = h.mesh
    skm = unreal.load_asset(R + kind + "/SK_LF_" + kind)
    if hasattr(m, "set_skinned_asset_and_update"):
        m.set_skinned_asset_and_update(skm)
    else:
        m.set_skeletal_mesh(skm)
    m.set_relative_location(unreal.Vector(0, 0, -104), False, False)
    m.set_relative_rotation(unreal.Rotator(0, 0, 0), False, False)
    m.set_relative_scale3d(unreal.Vector(k["scale"], k["scale"], k["scale"]))
    body = unreal.load_asset("/Game/Kid/Materials/MI_Kid_Body")   # the same black silhouette as every hunter
    for i in range(m.get_num_materials()):
        m.set_material(i, body)
    h.set_editor_property("body_material", body)
    # mesh slots "Glow*" (eye slits, chest light, collar lamp) glow in the lamp's colour (C++ AHollowHunter::BeginPlay)
    h.set_editor_property("eye_material", unreal.load_asset("/Game/Forest/Materials/MI_Glow_Search"))
    h.set_editor_property("eye_strength", 180.0)   # bright enough to read through the fog at game distance
    clip = lambda n: unreal.load_asset(R + kind + "/A_" + kind + "_" + n)
    h.set_editor_property("idle_anim", clip("Idle"))
    h.set_editor_property("walk_anim", clip("Walk"))
    h.set_editor_property("run_anim", clip("Run"))
    h.set_editor_property("walk_anim_speed", k["walk"])
    h.set_editor_property("run_anim_speed", k["run"])
    # the catch: robots hold the child up in both arms (Grab), dogs pin him down and shake (Bite)
    dog = kind in ("Hound", "SentryDog")
    h.set_editor_property("grab_anim", clip("Bite" if dog else "Grab"))
    h.set_editor_property("grab_pose_time", -1.0)
    h.set_editor_property("grab_reach", 108.0 if dog else 60.0)
    h.set_editor_property("grab_lift", 0.0 if dog else 60.0)
    h.set_editor_property("grab_knocks_down", dog)
    if dog:                                                     # a dog's voice: barks on the chase, panting / growl calm
        snd = lambda n: unreal.load_asset("/Game/Audio/" + n)
        h.set_editor_property("chase_sounds", [snd("S_DogBark1"), snd("S_DogBark2"), snd("S_DogBark3")])
        h.set_editor_property("chase_sound_interval", 0.55)
        h.set_editor_property("idle_sounds", [snd("S_DogPant"), snd("S_DogPant"), snd("S_DogGrowl")])
        h.set_editor_property("idle_sound_interval", 4.5)
        h.set_editor_property("catch_sound", snd("S_DogBite"))
        # an ambush dog sleeps on the ground until the child passes, then gets up and charges
        if clip("Sleep") and clip("WakeUp"):
            h.set_editor_property("sleep_anim", clip("Sleep"))
            h.set_editor_property("wake_anim", clip("WakeUp"))
            h.set_editor_property("wake_time", 0.8)
    lx, lz = k["lamp"]
    for c in h.get_components_by_class(unreal.PointLightComponent):
        if isinstance(c, unreal.SpotLightComponent):
            c.set_relative_location(unreal.Vector(lx, 0, lz), False, False)
        else:
            # the soft glow sits ahead of the face: lights the ground in front, keeps the head a dark shape
            c.set_relative_location(unreal.Vector(lx + 35, 0, lz - 10), False, False)
    h.tags = [t for t in h.tags if not str(t).startswith("Kind_")] + ["Kind_" + kind]
    return h
