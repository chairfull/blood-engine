# Bake open test character via MPFB2 + CC0 system assets.
# Usage: blender --background --python make_mpfb_character.py -- \
#   <mpfb2.zip> <system_assets_dir> <male|female> <out.glb>
# Output GLB: body (skin texture), eyes, eyebrows,
# eyelashes, hair, 3 outfit suits +
# shoes as separate skinned meshes, materials named outfit0/1/2
# (engine discards non-active outfit), 53-bone game_engine rig,
# procedural walk clip. CC0 provenance: docs/CHARACTERS.md.
import bpy, sys, os, math

argv = sys.argv[sys.argv.index("--") + 1:]
mpfb_zip, assets, sex, out_glb = argv
male = sex == "male"

bpy.ops.wm.read_factory_settings(use_empty=True)
# MPFB installed once as extension:
# blender --command extension install-file -r user_default -e mpfb2.zip
bpy.ops.preferences.addon_enable(module="bl_ext.user_default.mpfb")

from bl_ext.user_default.mpfb.services.humanservice import HumanService
from bl_ext.user_default.mpfb.services.targetservice import TargetService

macro = TargetService.get_default_macro_info_dict()
macro["gender"] = 1.0 if male else 0.0
macro["age"] = 0.45
human = HumanService.create_human(macro_detail_dict=macro)
human.name = "body"
rig = HumanService.add_builtin_rig(human, "game_engine")
print("RIG bones", len(rig.data.bones), [b.name for b in rig.data.bones][:8])

skin = "young_caucasian_male" if male else "young_caucasian_female"
HumanService.set_character_skin(
    os.path.join(assets, "skins", skin, skin + ".mhmat"), human)

def add(path, name, asset_type="Clothes"):
    obj = HumanService.add_mhclo_asset(path, human,
        asset_type=asset_type, subdiv_levels=0)
    obj.name = name
    return obj

def add_named(path, name, asset_type, mat_name):
    obj = add(path, name, asset_type)
    # Material names are the engine's classification
    # contract (looks.blood mat_kind): MPFB defaults like
    # "body.low-poly" carry no eye/hair/brow/lash signal.
    for slot in obj.material_slots:
        if slot.material:
            slot.material.name = mat_name
    return obj

add_named(os.path.join(assets, "eyes/low-poly/low-poly.mhclo"),
    "eyes", "Eyes", "eyes")
add_named(os.path.join(
    assets, "eyebrows/eyebrow001/eyebrow001.mhclo"),
    "eyebrows", "Eyebrows", "eyebrows")
add_named(os.path.join(
    assets, "eyelashes/eyelashes01/eyelashes01.mhclo"),
    "eyelashes", "Eyelashes", "eyelashes")
hair = "short01" if male else "bob01"
add_named(os.path.join(assets, "hair", hair, hair + ".mhclo"),
    "hair", "Hair", "hair")
suits = (["male_casualsuit01", "male_casualsuit02",
          "male_elegantsuit01"] if male else
         ["female_casualsuit01", "female_casualsuit02",
          "female_elegantsuit01"])
for i, suit in enumerate(suits):
    obj = add(os.path.join(assets, "clothes", suit,
        suit + ".mhclo"), f"outfit{i}")
    for slot in obj.material_slots:
        if slot.material:
            slot.material.name = f"outfit{i}"
shoes = add(os.path.join(assets, "clothes/shoes01/shoes01.mhclo"),
    "shoes")
for slot in shoes.material_slots:
    if slot.material:
        slot.material.name = "shoes"

# Procedural walk clip: swing thighs/arms opposite, bob pelvis.
bpy.context.view_layer.objects.active = rig
bpy.ops.object.mode_set(mode="POSE")
scene = bpy.context.scene
scene.frame_start, scene.frame_end = 1, 25
def bone(name):
    for b in rig.pose.bones:
        if name in b.name.lower():
            return b
    return None
swings = [("thigh_l", 0.55, 0), ("thigh_r", 0.55, math.pi),
          ("calf_l", 0.5, -0.6), ("calf_r", 0.5, math.pi - 0.6),
          ("upperarm_l", 0.4, math.pi), ("upperarm_r", 0.4, 0)]
for frame in range(1, 26):
    t = (frame - 1) / 24.0 * 2 * math.pi
    for name, amp, phase in swings:
        b = bone(name)
        if b:
            b.rotation_mode = "XYZ"
            b.rotation_euler.x = amp * math.sin(t + phase)
            b.keyframe_insert("rotation_euler", frame=frame)
    pelvis = bone("pelvis") or bone("root")
    if pelvis:
        pelvis.location.z = 0.03 * abs(math.sin(t))
        pelvis.keyframe_insert("location", frame=frame)
bpy.ops.object.mode_set(mode="OBJECT")
if rig.animation_data and rig.animation_data.action:
    rig.animation_data.action.name = "walk"

for img in bpy.data.images:
    if img.size[0] > 1024 or img.size[1] > 1024:
        img.scale(min(img.size[0], 1024), min(img.size[1], 1024))
for obj in bpy.context.scene.objects:
    print("OBJ", obj.name, obj.type,
          len(obj.data.vertices) if obj.type == "MESH" else "")
bpy.ops.export_scene.gltf(filepath=out_glb, export_format="GLB",
    export_apply=True, export_animations=True)
print("WROTE", out_glb, os.path.getsize(out_glb))
