"""Render the forest from the gameplay camera's point of view (FOV 65, 10 m from the path) at a few X positions.
Writes Saved/Shots/forest_<x>.png. Run inside the Hollowlight editor: Tools/ue_run.py Tools/forest_shot.py"""
import math
import os
import unreal

EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
cam = [a for a in EAS.get_all_level_actors() if a.get_actor_label() == "PreviewCam"][0]
cc = cam.get_cine_camera_component()
fb = cc.filmback
fb.sensor_width = 36.0
fb.sensor_height = 20.25
cc.filmback = fb
cc.set_editor_property("current_focal_length", 18.0 / math.tan(math.radians(32.5)))
out = os.path.join(unreal.Paths.project_saved_dir(), "Shots")
os.makedirs(out, exist_ok=True)
# screenshots are taken at the end of the frame, so one camera position per run; X comes from Saved/shot_x.txt
xf = os.path.join(unreal.Paths.project_saved_dir(), "shot_x.txt")
xs = [int(open(xf).read().strip())] if os.path.exists(xf) else [-100]
for x in xs:
    cam.set_actor_location_and_rotation(unreal.Vector(x, 1000, 200), unreal.Rotator(0, 0, -90), False, False)
    unreal.AutomationLibrary.take_high_res_screenshot(1600, 900, os.path.join(out, "forest_%d.png" % x), camera=cam)
print("SHOTS_QUEUED", xs)
