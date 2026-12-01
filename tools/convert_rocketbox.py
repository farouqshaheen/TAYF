"""Blender (headless): a Microsoft Rocketbox avatar -> a suspect GLB built exactly like Dr. Mohammad's.

The doctor's GLB is the spec (see tools/blender_rig_suspect.py): one textured mesh, height 1.0 with the feet on
y=0, facing +X, and the same 23 Mixamo-named bones (Root > Hips > Spine > Spine1 > Spine2 > Neck > Head,
Shoulder > Arm > ForeArm > Hand, UpLeg > Leg > Foot > ToeBase). Rocketbox avatars are rigged with a 3ds Max
Biped (81 bones: fingers, face, eyes). This keeps their professional skin weights:

  * every Biped bone is mapped to one of the 23 (fingers -> Hand, face and eyes -> Head, toe -> ToeBase),
    and its weights are added into that bone's vertex group;
  * a fresh armature is built from the Biped joint positions (same names, hierarchy and +X facing as the
    doctor's), so the viewer's pose system (doctor_rig.js / doctor_pose.js) drives it unchanged;
  * textures are relinked from the avatar's Textures folder and shrunk to 1024 px (colour + normal map).

    blender --background --factory-startup --python tools/convert_rocketbox.py -- <avatar dir> <out.glb>
            [--drop-material helmet] [--head-tone R,G,B] [--beard] [--grey-temples] [--grey-hair] [--moustache] [--mustard-blazer]
Normally run through tools/fetch_rocketbox.py --convert.
"""
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

argv = sys.argv[sys.argv.index("--") + 1:]
src_dir, dst = argv[0], argv[1]
drop = [argv[i + 1] for i, a in enumerate(argv) if a == "--drop-material"]
# --head-tone R,G,B: multiply the face texture (a warmer, darker complexion; light hair turns dark)
tone = next((tuple(float(x) for x in argv[i + 1].split(",")) for i, a in enumerate(argv) if a == "--head-tone"), None)
beard = "--beard" in argv              # a short trimmed beard painted on the face texture (tools/rocketbox_face.py)
grey = "--grey-temples" in argv
blazer = "--mustard-blazer" in argv
stache = "--moustache" in argv         # a thick grey moustache
hair = "--grey-hair" in argv           # short grey hair over a bald scalp    # Walid: the blazer turns mustard, the shirt white (tools/rocketbox_face.py)
name = os.path.basename(os.path.normpath(src_dir))
fbx = os.path.join(src_dir, "Export", f"{name}.fbx")
tex_dir = os.path.join(src_dir, "Textures")
TEX = 1024

# ---------------- import ----------------
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=fbx, automatic_bone_orientation=True)
src_arm = next(o for o in bpy.context.scene.objects if o.type == "ARMATURE")
body = next(o for o in bpy.context.scene.objects if o.type == "MESH")
joint = {b.name: src_arm.matrix_world @ b.head_local for b in src_arm.data.bones}
parent_of = {b.name: (b.parent.name if b.parent else None) for b in src_arm.data.bones}

# the mesh in world space, without its old armature
bpy.ops.object.select_all(action="DESELECT")
body.select_set(True)
bpy.context.view_layer.objects.active = body
for m in list(body.modifiers):
    body.modifiers.remove(m)
bpy.ops.object.parent_clear(type="CLEAR_KEEP_TRANSFORM")
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
for o in list(bpy.context.scene.objects):
    if o is not body:
        bpy.data.objects.remove(o, do_unlink=True)
body.name = "suspect_body"

# ---------------- optional: drop a part (e.g. the hard hat) by material ----------------
if drop:
    import bmesh
    idx = [i for i, m in enumerate(body.data.materials) if m and any(d in m.name.lower() for d in drop)]
    bm = bmesh.new()
    bm.from_mesh(body.data)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index in idx], context="FACES")
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    bm.to_mesh(body.data)
    bm.free()
    for i in sorted(idx, reverse=True):
        body.data.materials.pop(index=i)
    print("dropped materials:", drop)

# ---------------- normalise like the doctor: facing +X, feet on y=0 (glTF), height 1 ----------------
# Rocketbox faces -Y (the nose bone is in front of the head): turn +90 deg about Z so he faces +X
nose = joint.get("Bip01 MNose", joint["Bip01 Head"] + Vector((0, -0.1, 0)))
face_dir = (nose - joint["Bip01 Head"]).normalized()
turn = Matrix.Rotation(-math.atan2(face_dir.y, face_dir.x), 4, "Z")
co = [turn @ v.co for v in body.data.vertices]
zmin, zmax = min(c.z for c in co), max(c.z for c in co)
H = zmax - zmin
pelvis = turn @ joint["Bip01 Pelvis"]
norm = Matrix.Scale(1.0 / H, 4) @ Matrix.Translation((-pelvis.x, -pelvis.y, -zmin)) @ turn
body.data.transform(norm)
J0 = {k: norm @ v for k, v in joint.items()}
print(f"{name}: {H:.3f} m tall, {len(body.data.vertices)} vertices, turned {math.degrees(-math.atan2(face_dir.y, face_dir.x)):.0f} deg")

# ---------------- the 23 bones, from the Biped joints ----------------
B = "Bip01 "
MAP = {"Pelvis": "Hips", "Spine": "Spine", "Spine1": "Spine1", "Spine2": "Spine2", "Neck": "Neck", "Head": "Head"}
for s, side in (("L", "Left"), ("R", "Right")):
    MAP.update({f"{s} Clavicle": f"{side}Shoulder", f"{s} UpperArm": f"{side}Arm", f"{s} Forearm": f"{side}ForeArm",
                f"{s} Hand": f"{side}Hand", f"{s} Thigh": f"{side}UpLeg", f"{s} Calf": f"{side}Leg",
                f"{s} Foot": f"{side}Foot", f"{s} Toe0": f"{side}ToeBase"})
J = {new: J0[B + old] for old, new in MAP.items()}
head_top = Vector((J["Head"].x, J["Head"].y, max(v.co.z for v in body.data.vertices)))
for side, s in (("Left", "L"), ("Right", "R")):
    mid_finger = J0.get(B + f"{s} Finger2", J[f"{side}Hand"])
    J[f"{side}HandEnd"] = J[f"{side}Hand"] + (mid_finger - J[f"{side}Hand"]) * 2.2
    J[f"{side}ToeEnd"] = J[f"{side}ToeBase"] + Vector((0.06, 0, 0))

arm_data = bpy.data.armatures.new("Armature")
rig = bpy.data.objects.new("Armature", arm_data)
bpy.context.scene.collection.objects.link(rig)
bpy.ops.object.select_all(action="DESELECT")
rig.select_set(True)
bpy.context.view_layer.objects.active = rig
bpy.ops.object.mode_set(mode="EDIT")
eb = arm_data.edit_bones


def bone(n, head_, tail, parent=None):
    b = eb.new(n)
    b.head, b.tail = head_, tail
    if (b.tail - b.head).length < 1e-3:
        b.tail = b.head + Vector((0, 0, 0.02))
    if parent:
        b.parent = eb[parent]
    return b


M = "mixamorig:"
hips = J["Hips"]
bone("Root", Vector((hips.x, hips.y, 0)), Vector((hips.x, hips.y, 0.05)))
bone(M + "Hips", J["Hips"], J["Spine"], "Root")
bone(M + "Spine", J["Spine"], J["Spine1"], M + "Hips")
bone(M + "Spine1", J["Spine1"], J["Spine2"], M + "Spine")
bone(M + "Spine2", J["Spine2"], J["Neck"], M + "Spine1")
bone(M + "Neck", J["Neck"], J["Head"], M + "Spine2")
bone(M + "Head", J["Head"], head_top, M + "Neck")
for side in ("Left", "Right"):
    bone(M + f"{side}Shoulder", J[f"{side}Shoulder"], J[f"{side}Arm"], M + "Spine2")
    bone(M + f"{side}Arm", J[f"{side}Arm"], J[f"{side}ForeArm"], M + f"{side}Shoulder")
    bone(M + f"{side}ForeArm", J[f"{side}ForeArm"], J[f"{side}Hand"], M + f"{side}Arm")
    bone(M + f"{side}Hand", J[f"{side}Hand"], J[f"{side}HandEnd"], M + f"{side}ForeArm")
    bone(M + f"{side}UpLeg", J[f"{side}UpLeg"], J[f"{side}Leg"], M + "Hips")
    bone(M + f"{side}Leg", J[f"{side}Leg"], J[f"{side}Foot"], M + f"{side}UpLeg")
    bone(M + f"{side}Foot", J[f"{side}Foot"], J[f"{side}ToeBase"], M + f"{side}Leg")
    bone(M + f"{side}ToeBase", J[f"{side}ToeBase"], J[f"{side}ToeEnd"], M + f"{side}Foot")
bpy.ops.object.mode_set(mode="OBJECT")

# ---------------- skin: Rocketbox's own weights, folded into the 23 bones ----------------
def target(biped):
    n = biped
    while n is not None:
        short = n[len(B):] if n.startswith(B) else n
        if short in MAP:
            return MAP[short]
        n = parent_of.get(n)
    return "Hips"


old_groups = {g.index: g.name for g in body.vertex_groups}
weights = []
for v in body.data.vertices:
    acc = {}
    for g in v.groups:
        t = target(old_groups[g.group])
        acc[t] = acc.get(t, 0.0) + g.weight
    weights.append(acc)
for g in list(body.vertex_groups):
    body.vertex_groups.remove(g)
vg = {n: body.vertex_groups.new(name=M + n) for n in sorted({t for acc in weights for t in acc} | set(MAP.values()))}
for v, acc in zip(body.data.vertices, weights):
    total = sum(acc.values()) or 1.0
    for n, x in acc.items():
        vg[n].add([v.index], x / total, "REPLACE")
mod = body.modifiers.new("Armature", "ARMATURE")
mod.object = rig
body.parent = rig
for poly in body.data.polygons:
    poly.use_smooth = True

# ---------------- textures: relink, shrink, and wire a clean glTF material ----------------
def load(base):
    path = os.path.abspath(os.path.join(tex_dir, base))
    if not os.path.exists(path):
        return None
    img = bpy.data.images.load(path, check_existing=True)
    if img.size[0] > TEX:
        img.scale(TEX, TEX)
    if (tone or beard or grey or stache or hair) and "head_color" in base.lower():
        import numpy as np
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import rocketbox_face as face
        w, h = img.size
        px = np.empty(w * h * 4, dtype=np.float32)
        img.pixels.foreach_get(px)
        px = px.reshape(h, w, 4)[::-1].copy()          # Blender stores rows bottom-up
        if tone:
            face.tone(px, tone)
        if beard:
            face.beard(px)
        if grey:
            face.grey_temples(px)
        if hair:
            face.grey_hair(px)
        if stache:
            face.moustache(px)
        img.pixels.foreach_set(np.clip(px[::-1], 0, 1).ravel())
        img.update()
        print("face edits:", tone, "beard" if beard else "", "grey temples" if grey else "")
    if blazer and "body_color" in base.lower():
        import numpy as np
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import rocketbox_face as face
        w, h = img.size
        px = np.empty(w * h * 4, dtype=np.float32)
        img.pixels.foreach_get(px)
        px = px.reshape(h, w, 4)[::-1].copy()
        face.mustard_blazer(px)
        img.pixels.foreach_set(np.clip(px[::-1], 0, 1).ravel())
        img.update()
        print("outfit: mustard blazer, white shirt")
    return img


for mat in body.data.materials:
    if not mat or not mat.node_tree:
        continue
    nt = mat.node_tree
    files = [os.path.basename(n.image.filepath.replace("\\", "/")) for n in nt.nodes if n.type == "TEX_IMAGE" and n.image]
    color = next((f for f in files if "color" in f.lower()), None)
    normal = next((f for f in files if "normal" in f.lower()), None)
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.75
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    if color and (img := load(color)):
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = img
        nt.links.new(t.outputs["Color"], bsdf.inputs["Base Color"])
    if normal and (img := load(normal)):
        img.colorspace_settings.name = "Non-Color"
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = img
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nt.links.new(t.outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
    print(f"material {mat.name}: {color} {normal}")

# ---------------- export ----------------
bpy.ops.object.select_all(action="SELECT")
bpy.ops.export_scene.gltf(filepath=dst, export_format="GLB", use_selection=True, export_yup=True, export_skins=True,
                          export_animations=False, export_apply=False, export_image_format="JPEG",
                          export_jpeg_quality=88)
print("wrote", dst)
