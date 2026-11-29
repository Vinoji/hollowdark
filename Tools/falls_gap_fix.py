"""Fill the see-through notches between the stone blocks of the swamp waterfall (Falls_B + the two Cliff_C at X 1200..4300).
Samples the rock top height along X with line traces, then puts MI_Rock boxes behind every notch, as high as the lower
of its two neighbouring peaks, so the cliff reads as one solid wall. Rerunnable (tag FallsGap)."""
import unreal, random
TAG = "FallsGap"
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
for a in EAS.get_all_level_actors():
    if TAG in [str(t) for t in a.tags]:
        a.destroy_actor()
cube = unreal.load_asset("/Engine/BasicShapes/Cube")
rock = unreal.load_asset("/Game/Forest/Materials/MI_Rock")
X0, X1, STEP = 1150, 4350, 50
SRC = [a for a in EAS.get_all_level_actors() if a.get_actor_label() in ("Pl_Falls_B", "Pl_Cliff_C") and X0 - 200 < a.get_actor_location().x < X1 + 200]
TOPZ = {}
for a in SRC:
    m = a.static_mesh_component.static_mesh
    xf = a.get_actor_transform()
    for sec in range(m.get_num_sections(0)):
        sd = unreal.ProceduralMeshLibrary.get_section_from_static_mesh(m, 0, sec)
        ws = [xf.transform_location(v) for v in sd[0]]
        tri = sd[1]
        for t in range(0, len(tri) - 2, 3):
            p3 = (ws[tri[t]], ws[tri[t + 1]], ws[tri[t + 2]])
            lo, hi, z = min(q.x for q in p3), max(q.x for q in p3), min(q.z for q in p3)
            for k in range(int(lo // STEP) + 1, int(hi // STEP) + 1):   # bucket centres strictly inside the triangle span
                if z > TOPZ.get(k, -9999.0):
                    TOPZ[k] = z
def top(x):
    return TOPZ.get(int(round(x / STEP)), -9999.0)
xs = list(range(X0, X1 + 1, STEP))
tops = [top(x) for x in xs]
print("TOPS", [int(t) for t in tops])
import builtins
DEBUG = getattr(builtins, "HL_GAPDBG", False)
mat = unreal.load_asset("/Game/Forest/Materials/MI_Glow_Red") if DEBUG else rock
rng = random.Random(7)
n = 0
# a solid backing wall behind the whole set piece, stepped to follow the rock tops (minus a margin so it never shows
# above them): whatever seam there is between two blocks now shows rock, not the forest behind.
i0 = 0
while i0 < len(xs):
    i1 = i0
    while i1 + 1 < len(xs) and abs(tops[i1 + 1] - tops[i0]) < 30:
        i1 += 1
    h = tops[i0] - 60
    if h > 100:
        xa, xb = xs[i0] - STEP / 2, xs[i1] + STEP / 2
        for yy, dh in ((-2350, 0), (-1850, -120)):
            a = EAS.spawn_actor_from_object(cube, unreal.Vector((xa + xb) / 2, yy, (h + dh - 200) / 2))
            a.set_actor_scale3d(unreal.Vector((xb - xa + 40) / 100, 3.0, (h + dh + 200) / 100))
            c = a.static_mesh_component
            c.set_material(0, mat)
            c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
            a.tags = [TAG]
            a.set_actor_label("FallsGap_%02d" % n)
            a.set_folder_path("SwampV2/FallsGap")
            n += 1
    i0 = i1 + 1
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
print("FALLS_GAP_DONE", n)
