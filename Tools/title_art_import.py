"""Imports the title-menu art (Saved/title_art) and the menu font (Crimson Text, OFL) into /Game/UI. Rerunnable."""
import unreal, os

ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
AT = unreal.AssetToolsHelpers.get_asset_tools()
EAL = unreal.EditorAssetLibrary


def imp(src, dest, name):
    t = unreal.AssetImportTask()
    t.filename = src
    t.destination_path = dest
    t.destination_name = name
    t.replace_existing = True
    t.automated = True
    t.save = False
    AT.import_asset_tasks([t])
    return EAL.load_asset(dest + "/" + name)


for n in ("T_TitleLogo", "T_BrushStroke", "T_HintGlow"):
    tex = imp(os.path.join(ROOT, "Saved/title_art", n + ".png"), "/Game/UI", n)
    tex.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_UI)
    tex.set_editor_property("mip_gen_settings", unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS)
    tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_EDITOR_ICON)
    tex.set_editor_property("never_stream", True)
    EAL.save_loaded_asset(tex)
    print("TEX", n, tex.blueprint_get_size_x(), tex.blueprint_get_size_y())

for n in ("CrimsonText-Regular", "CrimsonText-SemiBold"):
    name = "FF_" + n.replace("-", "_")
    face = imp(os.path.join(ROOT, "Saved/fonts_dl", n + ".ttf"), "/Game/UI/Fonts", name)
    if face is None:
        print("FONT FAIL", n)
        continue
    try:
        face.set_editor_property("loading_policy", unreal.FontLoadingPolicy.INLINE)
    except Exception as e:
        print("policy", e)
    EAL.save_loaded_asset(face)
    print("FONT", name, type(face).__name__)

for a in EAL.list_assets("/Game/UI", recursive=True):
    print("ASSET", a)
