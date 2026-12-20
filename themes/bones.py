import math
import random
import bmesh
from mathutils import Vector, Euler
from .common import build_single_bone

THEME_ID = 'BONES'
THEME_LABEL = "Bones & Skulls"
THEME_DESC = "Skulls, femurs, ribcages, and scattered bone piles"

ITEMS = [
    ('SKULL', "Skull", "Miniature skull with recessed eye sockets and jaw", 'GHOST_ENABLED', 24),
    ('FEMUR', "Femur Bone", "Long bone shaft with bulbous rounded condyle joints", 'BONE_DATA', 25),
    ('RIBCAGE', "Ribcage Fragment", "Curved spine segment with arched ribs", 'MOD_WIREFRAME', 26),
    ('BONE_PILE', "Bone Pile", "Crossed cluster of bones and scattered skull", 'GROUP_BONE', 27),
]

LABELS = {
    'SKULL': "Skull",
    'FEMUR': "FemurBone",
    'RIBCAGE': "Ribcage",
    'BONE_PILE': "BonePile",
}

FLAT_SHADED_TYPES = set()


def _build_skull_geom(bm, s, offset_vec=Vector((0.0, 0.0, 0.0))):
    prev_verts = set(bm.verts)
    cranium = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.9 * s)
    c_verts = cranium["verts"]
    for v in c_verts:
        v.co.y *= 1.18
        v.co.z *= 0.92
        if v.co.z < -0.5 * s:
            v.co.z = -0.5 * s
        if v.co.y < -0.6 * s and v.co.z < 0.2 * s:
            v.co.x *= 0.68
    bmesh.ops.translate(bm, vec=(0.0, 0.0, 1.85 * s), verts=c_verts)
    jaw = bmesh.ops.create_cube(bm, size=1.0)
    j_verts = jaw["verts"]
    bmesh.ops.scale(bm, vec=(1.35 * s, 1.45 * s, 1.1 * s), verts=j_verts)
    bmesh.ops.translate(bm, vec=(0.0, -1.25 * s, 0.85 * s), verts=j_verts)
    jaw_edges = [e for e in bm.edges if e.verts[0] in j_verts and e.verts[1] in j_verts]
    bmesh.ops.bevel(bm, geom=jaw_edges, offset=0.25 * s, segments=1, affect='EDGES')

    skull_verts = [v for v in bm.verts if v not in prev_verts]
    left_eye = Vector((-0.65 * s, -1.75 * s, 1.65 * s))
    right_eye = Vector((0.65 * s, -1.75 * s, 1.65 * s))
    nose_pt = Vector((0.0, -1.95 * s, 1.15 * s))
    for v in skull_verts:
        for eye_pt in (left_eye, right_eye):
            d_eye = (v.co - eye_pt).length
            if d_eye < 0.65 * s:
                v.co.y += (1.0 - d_eye / (0.65 * s)) * 0.55 * s
        d_nose = (v.co - nose_pt).length
        if d_nose < 0.42 * s:
            v.co.y += (1.0 - d_nose / (0.42 * s)) * 0.45 * s

    bmesh.ops.rotate(
        bm, cent=(0.0, 0.0, 0.0),
        matrix=Euler((random.uniform(-0.25, 0.35), random.uniform(-0.35, 0.35), random.uniform(0.0, 6.28))).to_matrix(),
        verts=skull_verts,
    )
    bmesh.ops.translate(bm, vec=offset_vec, verts=skull_verts)


def build(bm, item_type, s, damage):
    if item_type == 'SKULL':
        _build_skull_geom(bm, s)

    elif item_type == 'FEMUR':
        length = random.uniform(5.5, 8.5) * s
        radius = random.uniform(0.55, 0.85) * s
        build_single_bone(
            bm,
            length=length,
            radius=radius,
            offset_vec=Vector((0.0, 0.0, radius * 0.78)),
            rot_euler=Euler((0.0, 0.0, 0.0)),
        )

    elif item_type == 'RIBCAGE':
        spine_len = random.uniform(4.8, 7.2) * s
        spine_r = 0.48 * s
        vert_count = 5
        for i in range(vert_count):
            t = (i / max(1, vert_count - 1)) - 0.5
            v_blk = bmesh.ops.create_cube(bm, size=1.0)
            bmesh.ops.scale(bm, vec=(spine_len / (vert_count * 1.15), spine_r * 1.5, spine_r * 1.4), verts=v_blk["verts"])
            bmesh.ops.translate(bm, vec=(t * spine_len, 0.0, spine_r * 0.7), verts=v_blk["verts"])
        rib_pairs = 4
        for i in range(rib_pairs):
            t = ((i + 0.5) / rib_pairs) - 0.5
            rx = t * spine_len * 0.85
            rib_span = random.uniform(2.6, 3.8) * s * (1.0 - abs(t) * 0.45)
            for side in (-1.0, 1.0):
                segs = 6
                prev_ring = None
                for k in range(segs + 1):
                    u = k / segs
                    ang = u * math.pi * 0.72
                    py = side * math.sin(ang) * rib_span
                    pz = spine_r * 0.7 + (1.0 - math.cos(ang)) * rib_span * 0.72
                    rib_r = max(0.14 * s, 0.28 * s * (1.0 - u * 0.45))
                    ring = []
                    for m in range(6):
                        a = (2.0 * math.pi * m) / 6
                        ring.append(bm.verts.new((rx + math.cos(a) * rib_r, py, pz + math.sin(a) * rib_r)))
                    if prev_ring is not None:
                        for m in range(6):
                            mn = (m + 1) % 6
                            bm.faces.new((prev_ring[m], prev_ring[mn], ring[mn], ring[m]))
                    else:
                        bm.faces.new(list(reversed(ring)))
                    if k == segs:
                        bm.faces.new(ring)
                    prev_ring = ring

    elif item_type == 'BONE_PILE':
        for i in range(4):
            b_len = random.uniform(4.2, 6.8) * s
            b_rad = random.uniform(0.42, 0.65) * s
            ox = random.uniform(-1.2, 1.2) * s
            oy = random.uniform(-1.2, 1.2) * s
            oz = b_rad * (0.75 + i * 0.35)
            rot = Euler((random.uniform(-0.25, 0.25), random.uniform(-0.25, 0.25), random.uniform(0.0, math.pi)))
            build_single_bone(bm, b_len, b_rad, Vector((ox, oy, oz)), rot)
        _build_skull_geom(bm, s * 0.85, offset_vec=Vector((random.uniform(-0.8, 0.8) * s, random.uniform(-0.8, 0.8) * s, 0.35 * s)))

# End of file: themes/bones.py
