"""Blender (headless) half of tools/build_suspect_3d.py: rig a generated suspect exactly like Dr. Mohammad.

The doctor's GLB (Tripo) is the spec every suspect follows:
  * one textured mesh, height 1.0 with the feet on y=0, facing +X, his left side toward -Z (glTF axes)
  * the same 23 bones with the same Mixamo names and hierarchy (Root > Hips > Spine > Spine1 > Spine2 >
    Neck > Head, Shoulder > Arm > ForeArm > Hand on each side, UpLeg > Leg > Foot > ToeBase)
The viewer's solver (doctor_rig.js) works in world space (it aims bones at positions), so what matters is the
names, the hierarchy, joints that sit inside the body, and clean skin weights (Blender's automatic weights).

    blender --background --factory-startup --python tools/blender_rig_suspect.py -- raw.glb out.glb
"""
import math
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

src, dst = sys.argv[sys.argv.index("--") + 1:][:2]

# ---------------- load and merge ----------------
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
bpy.ops.object.select_all(action="DESELECT")
for o in meshes:
    o.select_set(True)
bpy.context.view_layer.objects.active = meshes[0]
if len(meshes) > 1:
    bpy.ops.object.join()
body = bpy.context.view_layer.objects.active
bpy.ops.object.parent_clear(type="CLEAR_KEEP_TRANSFORM")
for o in list(bpy.context.scene.objects):
    if o is not body:
        bpy.data.objects.remove(o, do_unlink=True)
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
body.name = "suspect_body"

# ---------------- clean: weld, drop the ground plane and loose crumbs ----------------
# Image-to-3D generators often add a square floor sheet (about as wide as the whole figure) a little
# above the soles. Find it by height: the vertices far out from the body in the lower quarter all share
# one z. Remove its faces, then everything left loose, then small crumbs.
bm = bmesh.new()
bm.from_mesh(body.data)
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
zs = sorted(v.co.z for v in bm.verts)
zmin, zmax = zs[0], zs[-1]
height = zmax - zmin
xs = sorted(v.co.x for v in bm.verts)
ys = sorted(v.co.y for v in bm.verts)
cx, cy = xs[len(xs) // 2], ys[len(ys) // 2]
far_low = sorted(v.co.z for v in bm.verts
                 if v.co.z < zmin + 0.25 * height and math.hypot(v.co.x - cx, v.co.y - cy) > 0.3 * height)
removed_floor = 0
if len(far_low) >= 4:
    floor_z = far_low[len(far_low) // 2]
    band = 0.012 * height
    floor = [f for f in bm.faces if all(abs(v.co.z - floor_z) < band for v in f.verts) and abs(f.normal.z) > 0.8]
    outside = [v for v in bm.verts if abs(v.co.z - floor_z) < band and math.hypot(v.co.x - cx, v.co.y - cy) > 0.12 * height]
    bmesh.ops.delete(bm, geom=floor, context="FACES_ONLY")
    outside = [v for v in outside if v.is_valid]
    bmesh.ops.delete(bm, geom=outside, context="VERTS")
    removed_floor = len(floor)
loose = [v for v in bm.verts if not v.link_faces]
bmesh.ops.delete(bm, geom=loose, context="VERTS")
bm.verts.ensure_lookup_table()
seen, pieces = set(), []
for v in bm.verts:
    if v.index in seen:
        continue
    stack, piece = [v], []
    seen.add(v.index)
    while stack:
        a = stack.pop()
        piece.append(a)
        for e in a.link_edges:
            b = e.other_vert(a)
            if b.index not in seen:
                seen.add(b.index)
                stack.append(b)
    pieces.append(piece)
biggest = max(len(p) for p in pieces)
doomed = [a for piece in pieces if len(piece) < biggest * 0.02 for a in piece]
bmesh.ops.delete(bm, geom=doomed, context="VERTS")
bm.to_mesh(body.data)
bm.free()
print(f"cleanup: floor faces {removed_floor}, loose {len(loose)}, pieces {len(pieces)}, crumbs {len(doomed)}")

# ---------------- normalise like the doctor: height 1, feet on the floor, facing +X ----------------
co = [v.co.copy() for v in body.data.vertices]
zmin = min(c.z for c in co)
zmax = max(c.z for c in co)
H = zmax - zmin
upper = [c for c in co if c.z > zmin + 0.5 * H]
span_x = max(c.x for c in upper) - min(c.x for c in upper)
span_y = max(c.y for c in upper) - min(c.y for c in upper)
span = 0 if span_x > span_y else 1           # the axis the arms spread along
other = 1 - span
mid = sum(c[span] for c in upper) / len(upper)
reach_ = max(abs(c[span] - mid) for c in upper)
hands = [c for c in upper if abs(c[span] - mid) > reach_ * 0.85]
torso = [c for c in upper if abs(c[span] - mid) < 0.08 * H]
front_sign = 1 if (sum(c[other] for c in hands) / len(hands)) > (sum(c[other] for c in torso) / len(torso)) else -1
front = Vector((0, 0, 0))
front[other] = front_sign                     # palms-forward hands sit in front of the chest
angle = -math.atan2(front.y, front.x)         # turn so he faces +X (his left is then +Y = glTF -Z)
print(f"orientation: arms along {'XY'[span]}, front {'+' if front_sign > 0 else '-'}{'XY'[other]}, turn {math.degrees(angle):.0f} deg")
body.data.transform(Matrix.Rotation(angle, 4, "Z"))
co = [v.co for v in body.data.vertices]
xs = sorted(c.x for c in co)
ys = sorted(c.y for c in co)
s = 1.0 / H
body.data.transform(Matrix.Translation((-xs[len(xs) // 2], -ys[len(ys) // 2], -zmin)))
body.data.transform(Matrix.Scale(s, 4))
co = [v.co.copy() for v in body.data.vertices]

# ---------------- landmarks ----------------
bvh = BVHTree.FromObject(body, bpy.context.evaluated_depsgraph_get())


def slab(z0, z1, side=0):
    """Vertices with z in [z0, z1); side=+1 his left (+Y), -1 his right, 0 any."""
    return [c for c in co if z0 <= c.z < z1 and (side == 0 or c.y * side > 0)]


def mean(pts):
    n = max(len(pts), 1)
    return sum(pts, Vector()) / n


def occupied(y, z):
    """Is (y, z) inside the front silhouette? (ray from in front along -X)"""
    hit = bvh.ray_cast(Vector((2.0, y, z)), Vector((-1, 0, 0)), 4.0)
    return hit[0] is not None


def centre_x(y, z):
    """Middle of the body along X at (y, z): halfway between the front and back surfaces."""
    f = bvh.ray_cast(Vector((2.0, y, z)), Vector((-1, 0, 0)), 4.0)[0]
    b = bvh.ray_cast(Vector((-2.0, y, z)), Vector((1, 0, 0)), 4.0)[0]
    if f is None or b is None:
        return None
    return (f.x + b.x) / 2


# heights from human proportions (a standing adult, height 1): hip joint, shoulders, neck, head
crotch = 0.47
# the hands: the outermost points left and right (palms-forward A pose)
ys = [c.y for c in co if c.z > 0.3]
reach = {+1: max(ys), -1: min(ys)}
# width of the shoulders: the silhouette at 80% height (above the arms' slope)
def half_width(z, side):
    y = 0.0
    while y < 0.5 and occupied(side * (y + 0.004), z):
        y += 0.004
    return y


neck_z = 0.835
shoulder_z = 0.80
head_z = 0.86
def spine_at(z):
    xs = [x for x in (centre_x(y, z) for y in (-0.04, -0.02, 0.0, 0.02, 0.04)) if x is not None]
    return Vector((sum(xs) / len(xs) if xs else 0.0, 0, z))


hips = spine_at(0.50)


spine = spine_at(hips.z + 0.06)
spine1 = spine_at(hips.z + 0.06 + (neck_z - hips.z - 0.06) / 3)
spine2 = spine_at(hips.z + 0.06 + 2 * (neck_z - hips.z - 0.06) / 3)
neck = spine_at(neck_z)
head = spine_at(head_z)
head_top = Vector((head.x, 0, 1.0))

J = {"Hips": hips, "Spine": spine, "Spine1": spine1, "Spine2": spine2, "Neck": neck, "Head": head}
for side, name in ((+1, "Left"), (-1, "Right")):
    # Shoulder joint: just inside the chest's edge (measured below the armpit, where arm and chest are apart).
    chest = half_width(0.66, side)
    arm = Vector((spine2.x, side * max(0.085, min(chest - 0.02, 0.13)), 0.815))
    # The arm's own vertices: everything clearly outside the chest. Trace its centre line from the shoulder
    # out to the fingertips: centroids of 2 cm bands by distance from the shoulder joint.
    pts = [c for c in co if c.y * side > chest + 0.01 and c.z > 0.42]
    dist = sorted(((c - arm).length, c) for c in pts)
    tip = dist[-1][0]
    line = []
    d0 = 0.06
    while d0 < tip:
        band = [c for d, c in dist if d0 <= d < d0 + 0.02]
        if len(band) >= 6:
            line.append((d0 + 0.01, mean(band)))
        d0 += 0.02

    def along(d):
        """Centre-line point at distance d from the shoulder (linear between bands)."""
        for (da, a), (db, b) in zip(line, line[1:]):
            if da <= d <= db:
                return a.lerp(b, (d - da) / max(db - da, 1e-6))
        return line[0][1] if d < line[0][0] else line[-1][1]

    hand_len = 0.10                     # wrist to fingertip, 1.0-tall figure
    wrist_d = tip - hand_len
    elbow_d = wrist_d * 0.56            # upper arm : forearm = 0.186 : 0.146 of body height
    elbow = along(elbow_d)
    wrist = along(wrist_d)
    hand_end = along(tip - 0.02)
    clav = Vector((neck.x, side * 0.02, (neck.z + 0.815) / 2))
    J[f"{name}Shoulder"] = clav
    J[f"{name}Arm"] = arm
    J[f"{name}ForeArm"] = elbow
    J[f"{name}Hand"] = wrist
    J[f"{name}HandEnd"] = hand_end if (hand_end - wrist).length > 0.03 else wrist + (wrist - elbow).normalized() * 0.08
    # legs: centres of the leg cross-sections
    def leg_at(z):
        pts = slab(z - 0.01, z + 0.01, side)
        pts = [c for c in pts if abs(c.y) < 0.2]
        return mean(pts) if pts else Vector((0, side * 0.06, z))
    up = leg_at(0.40)
    up.z = hips.z - 0.01
    knee = leg_at(0.27)
    knee.x += 0.01  # knees bend forward
    ankle = leg_at(0.055)
    foot = [c for c in co if c.z < 0.06 and c.y * side > 0]
    toe_x = max(c.x for c in foot) if foot else ankle.x + 0.08
    J[f"{name}UpLeg"] = up
    J[f"{name}Leg"] = knee
    J[f"{name}Foot"] = ankle
    J[f"{name}ToeBase"] = Vector((ankle.x + (toe_x - ankle.x) * 0.6, ankle.y, 0.02))
    J[f"{name}ToeEnd"] = Vector((toe_x, ankle.y, 0.015))
for k, v in J.items():
    print(f"  {k:16s} {v.x:+.3f} {v.y:+.3f} {v.z:+.3f}")

# ---------------- skeleton: the doctor's 23 bones ----------------
arm_data = bpy.data.armatures.new("Armature")
rig = bpy.data.objects.new("Armature", arm_data)
bpy.context.scene.collection.objects.link(rig)
bpy.context.view_layer.objects.active = rig
bpy.ops.object.mode_set(mode="EDIT")
eb = arm_data.edit_bones


def bone(name, head_, tail, parent=None, connect=False):
    b = eb.new(name)
    b.head, b.tail = head_, tail
    if (b.tail - b.head).length < 1e-3:
        b.tail = b.head + Vector((0, 0, 0.02))
    if parent:
        b.parent = eb[parent]
        b.use_connect = connect
    return b


M = "mixamorig:"
bone("Root", Vector((hips.x, 0, 0)), Vector((hips.x, 0, 0.05)))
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

# ---------------- skin ----------------
# Generated meshes are not closed, so Blender's bone-heat weights fail on them. Instead every vertex is
# weighted by distance to the bone segments, but only within its own body part (an arm vertex never takes
# the chest, the left leg never the right), blending smoothly between neighbouring bones at each joint.
def seg(name):
    b = J[name]
    nxt = {"Hips": "Spine", "Spine": "Spine1", "Spine1": "Spine2", "Spine2": "Neck", "Neck": "Head"}
    if name == "Head":
        return b, head_top
    if name in nxt:
        return b, J[nxt[name]]
    side = "Left" if name.startswith("Left") else "Right"
    part = name[len(side):]
    tail = {"Shoulder": "Arm", "Arm": "ForeArm", "ForeArm": "Hand", "Hand": "HandEnd",
            "UpLeg": "Leg", "Leg": "Foot", "Foot": "ToeBase", "ToeBase": "ToeEnd"}[part]
    return b, J[side + tail]


def dist_seg(p, a, b):
    ab = b - a
    t = max(0.0, min(1.0, (p - a).dot(ab) / max(ab.length_squared, 1e-9)))
    return (a + ab * t - p).length


CORE = ["Hips", "Spine", "Spine1", "Spine2", "Neck", "Head"]
GROUPS = {"core": CORE}
for side in ("Left", "Right"):
    GROUPS[side + "_arm"] = [side + "Shoulder", side + "Arm", side + "ForeArm", side + "Hand"]
    GROUPS[side + "_leg"] = [side + "UpLeg", side + "Leg", side + "Foot", side + "ToeBase"]
SEGS = {n: seg(n) for g in GROUPS.values() for n in g}
chest_half = {s_: half_width(0.66, s_) for s_ in (+1, -1)}
SIGMA = 0.018


def smooth01(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def chain_weights(p, names, blend):
    """Limbs: split by WHERE along the limb the vertex sits (its projection on the bone chain), not by raw
    distance, so a thick sleeve near the wrist stays with the forearm. `blend` = half-width of each joint's
    blend zone (metres, body height 1)."""
    lens, best = [], None
    for k, n in enumerate(names):
        a, b = SEGS[n]
        ab = b - a
        t = max(0.0, min(1.0, (p - a).dot(ab) / max(ab.length_squared, 1e-9)))
        d = (a + ab * t - p).length
        lens.append(ab.length)
        if best is None or d < best[0]:
            best = (d, k, t)
    _, k, t = best
    s_ = sum(lens[:k]) + t * lens[k]
    w = {}
    for j, n in enumerate(names):
        start = sum(lens[:j])
        end = start + lens[j]
        h0 = blend[j - 1] if j > 0 else 0.0
        h1 = blend[j] if j < len(names) - 1 else 0.0
        rise = 1.0 if j == 0 else smooth01((s_ - (start - h0)) / max(2 * h0, 1e-6))
        fall = 1.0 if j == len(names) - 1 else 1 - smooth01((s_ - (end - h1)) / max(2 * h1, 1e-6))
        x = min(rise, fall)
        if x > 0.01:
            w[n] = x
    tot = sum(w.values()) or 1.0
    return [(n, x / tot) for n, x in w.items()]


def weights_for(p):
    side = 1 if p.y > 0 else -1
    sname = "Left" if side > 0 else "Right"
    if p.z < hips.z - 0.02 and (p.z < 0.40 or abs(p.y) > 0.015):
        legs = GROUPS[sname + "_leg"]
        w = chain_weights(p, legs, [0.03, 0.02, 0.015])
        # the top of the thigh blends into the hips
        top = smooth01((p.z - (hips.z - 0.07)) / 0.06)
        if top > 0:
            w = [(n, x * (1 - 0.5 * top)) for n, x in w] + [("Hips", 0.5 * top)]
        return w
    if p.z > 0.42 and abs(p.y) > chest_half[side] + 0.005 and p.z < 0.86:
        return chain_weights(p, GROUPS[sname + "_arm"], [0.02, 0.025, 0.012])
    names = CORE + [sname + "Shoulder", sname + "Arm"]
    d = {n: dist_seg(p, *SEGS[n]) for n in names}
    dmin = min(d.values())
    w = {n: math.exp(-(x - dmin) / SIGMA) for n, x in d.items()}
    top = sorted(w.items(), key=lambda kv: -kv[1])[:3]
    tot = sum(x for _, x in top)
    return [(n, x / tot) for n, x in top if x / tot > 0.02]


for g in list(body.vertex_groups):
    body.vertex_groups.remove(g)
vg = {n: body.vertex_groups.new(name="mixamorig:" + n) for n in SEGS}
for v in body.data.vertices:
    for n, x in weights_for(v.co):
        vg[n].add([v.index], x, "REPLACE")
bpy.ops.object.select_all(action="DESELECT")
body.select_set(True)
bpy.context.view_layer.objects.active = body
bpy.ops.object.vertex_group_normalize_all(group_select_mode="ALL", lock_active=False)
mod = body.modifiers.new("Armature", "ARMATURE")
mod.object = rig
body.parent = rig
print("skin: distance weights by body part on", len(body.data.vertices), "vertices")
# smooth shading (the generator gives no normals, so it would come out faceted)
for poly in body.data.polygons:
    poly.use_smooth = True

# ---------------- export (glTF: Y up, he faces +X like the doctor) ----------------
bpy.ops.object.select_all(action="SELECT")
bpy.ops.export_scene.gltf(filepath=dst, export_format="GLB", use_selection=True, export_yup=True,
                          export_skins=True, export_animations=False, export_apply=False)
print("wrote", dst)
