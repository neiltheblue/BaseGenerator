import math
import random
import bmesh
from mathutils import Euler
from .common import subdivide_for_damage

THEME_ID = 'VEGETATION'
THEME_LABEL = "Vegetation & Flora"
THEME_DESC = "Grass tufts, fern clusters, mushrooms, fallen logs, and twisted roots"

ITEMS = [
    ('GRASS_TUFT', "Grass Tuft", "Cluster of thick, outward-arching grass blades for 3D printing", 'OUTLINER_OB_HAIR', 19),
    ('FERN', "Fern Cluster", "Rosette of broad, arched botanical fronds", 'OUTLINER_OB_CURVES', 20),
    ('MUSHROOMS', "Mushroom Cluster", "Cluster of woodland toadstools with curved stems and caps", 'META_CAPSULE', 21),
    ('LOG_STUMP', "Fallen Log / Stump", "Bark-textured rotting log segment with broken splinters", 'MESH_CYLINDER', 22),
    ('ROOTS', "Twisted Roots", "Gnarled creeping tree roots and forest vines", 'FORCE_CURVE', 23),
]

LABELS = {
    'GRASS_TUFT': "GrassTuft",
    'FERN': "FernCluster",
    'MUSHROOMS': "MushroomCluster",
    'LOG_STUMP': "FallenLog",
    'ROOTS': "TwistedRoots",
}

FLAT_SHADED_TYPES = set()
UPRIGHT_PLANT_TYPES = {'GRASS_TUFT', 'FERN', 'MUSHROOMS'}


def build(bm, item_type, s, damage):
    if item_type == 'GRASS_TUFT':
        blade_count = random.randint(8, 13)
        for i in range(blade_count):
            ang = (2.0 * math.pi * i) / blade_count + random.uniform(-0.25, 0.25)
            blade_h = random.uniform(2.8, 5.2) * s
            blade_w = random.uniform(0.35, 0.58) * s
            lean = random.uniform(0.45, 1.15) * s
            segs = 4
            prev_pair = None
            dx, dy = math.cos(ang), math.sin(ang)
            px, py = -dy, dx
            root_off = random.uniform(0.0, 0.45) * s
            for k in range(segs + 1):
                t = k / segs
                cur_w = blade_w * (1.0 - t * 0.85)
                curve_r = root_off + (t * t) * lean
                cz = t * blade_h - 0.1 * s
                cx = dx * curve_r
                cy = dy * curve_r
                if k == segs:
                    tip = bm.verts.new((cx, cy, cz))
                    if prev_pair is not None:
                        bm.faces.new((prev_pair[0], prev_pair[1], tip))
                else:
                    v_l = bm.verts.new((cx - px * cur_w * 0.5, cy - py * cur_w * 0.5, cz))
                    v_r = bm.verts.new((cx + px * cur_w * 0.5, cy + py * cur_w * 0.5, cz))
                    if prev_pair is not None:
                        bm.faces.new((prev_pair[0], prev_pair[1], v_r, v_l))
                    prev_pair = (v_l, v_r)
        bmesh.ops.solidify(bm, geom=list(bm.faces), thickness=0.14 * s)

    elif item_type == 'FERN':
        frond_count = random.randint(5, 7)
        for i in range(frond_count):
            ang = (2.0 * math.pi * i) / frond_count + random.uniform(-0.2, 0.2)
            frond_len = random.uniform(4.2, 6.8) * s
            frond_w = random.uniform(1.1, 1.65) * s
            arch_h = random.uniform(1.8, 3.0) * s
            segs = 5
            prev_pair = None
            dx, dy = math.cos(ang), math.sin(ang)
            px, py = -dy, dx
            for k in range(segs + 1):
                t = k / segs
                width_env = math.sin(max(0.05, min(0.98, t)) * math.pi) * frond_w
                r_dist = 0.25 * s + t * frond_len
                z_val = math.sin(t * math.pi * 0.85) * arch_h - 0.08 * s
                cx, cy = dx * r_dist, dy * r_dist
                if k == segs:
                    tip = bm.verts.new((cx, cy, max(-0.05 * s, z_val)))
                    if prev_pair is not None:
                        bm.faces.new((prev_pair[0], prev_pair[1], tip))
                else:
                    v_l = bm.verts.new((cx - px * width_env * 0.5, cy - py * width_env * 0.5, z_val))
                    v_r = bm.verts.new((cx + px * width_env * 0.5, cy + py * width_env * 0.5, z_val))
                    if prev_pair is not None:
                        bm.faces.new((prev_pair[0], prev_pair[1], v_r, v_l))
                    prev_pair = (v_l, v_r)
        bmesh.ops.solidify(bm, geom=list(bm.faces), thickness=0.16 * s)

    elif item_type == 'MUSHROOMS':
        shroom_count = random.randint(2, 4)
        offsets = [(0.0, 0.0), (1.35 * s, 0.75 * s), (-1.2 * s, 0.9 * s), (0.3 * s, -1.35 * s)]
        for i in range(shroom_count):
            ox, oy = offsets[i]
            m_scale = random.uniform(0.65, 1.15) if i > 0 else 1.1
            stem_r = 0.42 * s * m_scale
            stem_h = random.uniform(2.2, 3.6) * s * m_scale
            cap_r = random.uniform(1.15, 1.65) * s * m_scale
            stem = bmesh.ops.create_cone(
                bm, cap_ends=True, cap_tris=False, segments=12,
                radius1=stem_r * 1.25, radius2=stem_r * 0.85, depth=stem_h
            )
            bmesh.ops.translate(bm, vec=(ox, oy, stem_h * 0.48), verts=stem["verts"])
            cap = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=cap_r)
            for v in cap["verts"]:
                if v.co.z < 0.0:
                    v.co.z *= 0.25
                else:
                    v.co.z *= 0.65
            tilt = Euler((random.uniform(-0.14, 0.14), random.uniform(-0.14, 0.14), 0.0)).to_matrix()
            bmesh.ops.rotate(bm, cent=(0.0, 0.0, 0.0), matrix=tilt, verts=cap["verts"])
            bmesh.ops.translate(bm, vec=(ox, oy, stem_h * 0.92), verts=cap["verts"])

    elif item_type == 'LOG_STUMP':
        radius = random.uniform(1.1, 1.65) * s
        length = random.uniform(6.5, 10.5) * s
        log = bmesh.ops.create_cone(
            bm, cap_ends=True, cap_tris=False, segments=16,
            radius1=radius * 1.08, radius2=radius * 0.92, depth=length
        )
        bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Euler((0.0, math.pi * 0.5, 0.0)).to_matrix(), verts=log["verts"])
        bmesh.ops.translate(bm, vec=(0.0, 0.0, radius * 0.82), verts=log["verts"])
        subdivide_for_damage(bm, cuts=3)
        for v in bm.verts:
            if v.co.z > radius * 0.25:
                ang = math.atan2(v.co.z - radius * 0.82, v.co.y)
                bark = 1.0 + 0.08 * math.sin(ang * 10.0 + v.co.x * 800.0)
                v.co.y *= bark
        branch = bmesh.ops.create_cone(
            bm, cap_ends=True, cap_tris=False, segments=10,
            radius1=radius * 0.42, radius2=radius * 0.3, depth=radius * 2.1
        )
        bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Euler((0.65, 0.3, 0.4)).to_matrix(), verts=branch["verts"])
        bmesh.ops.translate(bm, vec=(random.uniform(-0.2, 0.2) * length, radius * 0.5, radius * 1.35), verts=branch["verts"])

    elif item_type == 'ROOTS':
        root_count = random.randint(3, 5)
        for i in range(root_count):
            base_ang = (2.0 * math.pi * i) / root_count + random.uniform(-0.35, 0.35)
            root_len = random.uniform(5.0, 8.5) * s
            start_r = random.uniform(0.55, 0.9) * s
            segs = 10
            prev_ring = None
            wiggle_amp = random.uniform(0.4, 1.1) * s
            wiggle_freq = random.uniform(1.2, 2.2)
            for k in range(segs + 1):
                t = k / segs
                cur_r = max(0.08 * s, start_r * ((1.0 - t) ** 0.75))
                dist = t * root_len
                ang = base_ang + math.sin(t * math.pi * wiggle_freq) * (wiggle_amp / max(0.001, root_len))
                cx = math.cos(ang) * dist
                cy = math.sin(ang) * dist
                cz = cur_r * 0.75 + math.sin((1.0 - t) * math.pi * 0.5) * (start_r * 1.1) - (t * t) * 0.25 * s
                ring = []
                for m in range(8):
                    a = (2.0 * math.pi * m) / 8
                    rx = -math.sin(ang) * math.cos(a) * cur_r
                    ry = math.cos(ang) * math.cos(a) * cur_r
                    rz = math.sin(a) * cur_r * 0.85
                    ring.append(bm.verts.new((cx + rx, cy + ry, cz + rz)))
                if prev_ring is not None:
                    for m in range(8):
                        mn = (m + 1) % 8
                        bm.faces.new((prev_ring[m], prev_ring[mn], ring[mn], ring[m]))
                else:
                    bm.faces.new(list(reversed(ring)))
                if k == segs:
                    bm.faces.new(ring)
                prev_ring = ring

# End of file: themes/vegetation.py
