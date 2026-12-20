import math
import random
import bmesh
from mathutils import Euler
from .common import subdivide_for_damage

THEME_ID = 'SCIFI'
THEME_LABEL = "Sci-Fi Wreckage"
THEME_DESC = "Industrial armor plates, pipes, barrels, cables, and shrapnel"

ITEMS = [
    ('PANEL', "Tech Panel", "Beveled hull armor plate with raised rib", 'MESH_GRID', 1),
    ('RIDDLED_PLATE', "Bullet-Riddled Plate", "Heavy armor plate peppered with bullet craters", 'CON_TRACKTO', 2),
    ('TORN_HULL', "Torn Hull", "Jagged sheared armor plating with exposed strut", 'MOD_DECIM', 3),
    ('VENT', "Vent / Grate", "Framed louvered exhaust grate", 'ALIGN_JUSTIFY', 4),
    ('PIPE', "Pipe", "Industrial conduit pipe with collar flanges", 'CURVE_NCIRCLE', 5),
    ('CABLE', "Cable", "Segmented flexible power conduit with frayed core", 'FORCE_CURVE', 6),
    ('IBEAM', "I-Beam", "Structural metal girder", 'MESH_CUBE', 7),
    ('BARREL', "Barrel", "Ribbed industrial fuel drum", 'MESH_CYLINDER', 8),
    ('CRATE', "Crate", "Chamfered cargo or battery cell", 'PACKAGE', 9),
    ('HEXNUT', "Hex Nut", "Heavy mechanical bolt fastener", 'SEQ_CHROMA_SCOPE', 10),
    ('SHRAPNEL', "Shrapnel", "Jagged metallic hull fragment", 'MESH_ICOSPHERE', 11),
]

LABELS = {
    'PANEL': "TechPanel",
    'RIDDLED_PLATE': "RiddledPlate",
    'TORN_HULL': "TornHull",
    'VENT': "VentGrate",
    'PIPE': "Pipe",
    'CABLE': "Cable",
    'IBEAM': "IBeam",
    'BARREL': "Barrel",
    'CRATE': "Crate",
    'HEXNUT': "HexNut",
    'SHRAPNEL': "Shrapnel",
}

FLAT_SHADED_TYPES = {'SHRAPNEL'}


def build(bm, item_type, s, damage):
    if item_type == 'PANEL':
        w = random.uniform(4.5, 8.5) * s
        d = random.uniform(3.5, 7.0) * s
        h = random.uniform(0.8, 1.4) * s
        bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=(w, d, h), verts=bm.verts)
        bmesh.ops.translate(bm, vec=(0.0, 0.0, h * 0.5), verts=bm.verts)
        top_edges = [e for e in bm.edges if all(v.co.z > h * 0.5 for v in e.verts)]
        if top_edges:
            bmesh.ops.bevel(bm, geom=top_edges, offset=min(w, d) * 0.12, segments=1, affect='EDGES')
        rib_res = bmesh.ops.create_cube(bm, size=1.0)
        rib_verts = rib_res["verts"]
        bmesh.ops.scale(bm, vec=(w * 0.65, d * 0.22, h * 0.45), verts=rib_verts)
        bmesh.ops.translate(bm, vec=(0.0, 0.0, h + h * 0.2), verts=rib_verts)
        if damage > 0.15:
            subdivide_for_damage(bm, cuts=5)

    elif item_type == 'RIDDLED_PLATE':
        w = random.uniform(6.0, 9.5) * s
        d = random.uniform(4.5, 8.0) * s
        h = random.uniform(1.0, 1.6) * s
        bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=(w, d, h), verts=bm.verts)
        bmesh.ops.translate(bm, vec=(0.0, 0.0, h * 0.5), verts=bm.verts)
        top_edges = [e for e in bm.edges if all(v.co.z > h * 0.5 for v in e.verts)]
        if top_edges:
            bmesh.ops.bevel(bm, geom=top_edges, offset=min(w, d) * 0.1, segments=1, affect='EDGES')
        subdivide_for_damage(bm, cuts=6)

    elif item_type == 'PIPE':
        radius = random.uniform(0.65, 1.25) * s
        length = random.uniform(6.0, 12.0) * s
        bmesh.ops.create_cone(
            bm, cap_ends=True, cap_tris=False, segments=16,
            radius1=radius, radius2=radius, depth=length
        )
        for pos_ratio in (-0.35, 0.35):
            collar = bmesh.ops.create_cone(
                bm, cap_ends=True, cap_tris=False, segments=16,
                radius1=radius * 1.28, radius2=radius * 1.28, depth=length * 0.12
            )
            bmesh.ops.translate(bm, vec=(0.0, 0.0, length * pos_ratio), verts=collar["verts"])
        bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Euler((0.0, math.pi * 0.5, 0.0)).to_matrix(), verts=bm.verts)
        bmesh.ops.translate(bm, vec=(0.0, 0.0, radius * 0.9), verts=bm.verts)
        if damage > 0.15:
            subdivide_for_damage(bm, cuts=3)

    elif item_type == 'IBEAM':
        length = random.uniform(7.0, 13.0) * s
        width = random.uniform(2.2, 3.4) * s
        height = random.uniform(2.2, 3.4) * s
        flange_t = height * 0.22
        web_t = width * 0.26
        for z_off in (-height * 0.5 + flange_t * 0.5, height * 0.5 - flange_t * 0.5):
            res = bmesh.ops.create_cube(bm, size=1.0)
            bmesh.ops.scale(bm, vec=(length, width, flange_t), verts=res["verts"])
            bmesh.ops.translate(bm, vec=(0.0, 0.0, z_off), verts=res["verts"])
        web = bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=(length, web_t, height - flange_t * 1.8), verts=web["verts"])
        bmesh.ops.translate(bm, vec=(0.0, 0.0, height * 0.45), verts=bm.verts)
        if damage > 0.15:
            subdivide_for_damage(bm, cuts=3)

    elif item_type == 'CRATE':
        w = random.uniform(3.5, 5.5) * s
        d = random.uniform(3.5, 5.5) * s
        h = random.uniform(2.5, 4.2) * s
        bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=(w, d, h), verts=bm.verts)
        bmesh.ops.translate(bm, vec=(0.0, 0.0, h * 0.48), verts=bm.verts)
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=min(w, d, h) * 0.12, segments=1, affect='EDGES')
        cap = bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=(w * 0.6, d * 0.6, h * 0.18), verts=cap["verts"])
        bmesh.ops.translate(bm, vec=(0.0, 0.0, h * 0.98), verts=cap["verts"])
        if damage > 0.15:
            subdivide_for_damage(bm, cuts=4)

    elif item_type == 'HEXNUT':
        radius = random.uniform(1.3, 2.2) * s
        height = random.uniform(0.9, 1.6) * s
        bmesh.ops.create_cone(
            bm, cap_ends=True, cap_tris=False, segments=6,
            radius1=radius, radius2=radius, depth=height
        )
        bmesh.ops.translate(bm, vec=(0.0, 0.0, height * 0.45), verts=bm.verts)
        top_edges = [e for e in bm.edges if all(v.co.z > height * 0.5 for v in e.verts)]
        if top_edges:
            bmesh.ops.bevel(bm, geom=top_edges, offset=radius * 0.12, segments=1, affect='EDGES')
        stud = bmesh.ops.create_cone(
            bm, cap_ends=True, cap_tris=False, segments=12,
            radius1=radius * 0.48, radius2=radius * 0.48, depth=height * 0.65
        )
        bmesh.ops.translate(bm, vec=(0.0, 0.0, height * 1.05), verts=stud["verts"])

    elif item_type == 'VENT':
        w = random.uniform(5.0, 8.5) * s
        d = random.uniform(4.0, 7.0) * s
        h = random.uniform(0.8, 1.3) * s
        frame_t = min(w, d) * 0.14
        for y_off in (-d * 0.5 + frame_t * 0.5, d * 0.5 - frame_t * 0.5):
            bar = bmesh.ops.create_cube(bm, size=1.0)
            bmesh.ops.scale(bm, vec=(w, frame_t, h), verts=bar["verts"])
            bmesh.ops.translate(bm, vec=(0.0, y_off, h * 0.48), verts=bar["verts"])
        for x_off in (-w * 0.5 + frame_t * 0.5, w * 0.5 - frame_t * 0.5):
            bar = bmesh.ops.create_cube(bm, size=1.0)
            bmesh.ops.scale(bm, vec=(frame_t, d - frame_t * 1.8, h), verts=bar["verts"])
            bmesh.ops.translate(bm, vec=(x_off, 0.0, h * 0.48), verts=bar["verts"])
        slat_count = random.randint(4, 6)
        inner_d = d - frame_t * 2.0
        for i in range(slat_count):
            t = (i + 0.5) / slat_count - 0.5
            slat = bmesh.ops.create_cube(bm, size=1.0)
            bmesh.ops.scale(bm, vec=(w - frame_t * 1.6, inner_d / (slat_count * 1.5), h * 0.55), verts=slat["verts"])
            bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Euler((0.45, 0.0, 0.0)).to_matrix(), verts=slat["verts"])
            bmesh.ops.translate(bm, vec=(0.0, t * inner_d, h * 0.45), verts=slat["verts"])
        if damage > 0.15:
            subdivide_for_damage(bm, cuts=3)

    elif item_type == 'CABLE':
        radius = random.uniform(0.35, 0.65) * s
        length = random.uniform(8.0, 14.0) * s
        segments = 18
        arc_amp = random.uniform(0.8, 2.2) * s
        wave_freq = random.uniform(1.0, 1.8)
        prev_ring = None
        for i in range(segments + 1):
            t = i / segments
            px = (t - 0.5) * length
            py = math.sin(t * math.pi * wave_freq) * arc_amp
            pz = radius * 0.85
            ring_r = radius * (1.18 if i % 3 == 0 else 0.95)
            ring = []
            for k in range(10):
                ang = (2.0 * math.pi * k) / 10
                ring.append(bm.verts.new((px, py + math.cos(ang) * ring_r, pz + math.sin(ang) * ring_r)))
            if prev_ring is not None:
                for k in range(10):
                    kn = (k + 1) % 10
                    bm.faces.new((prev_ring[k], prev_ring[kn], ring[kn], ring[k]))
            else:
                bm.faces.new(list(reversed(ring)))
            if i == segments:
                bm.faces.new(ring)
            prev_ring = ring
        if damage > 0.25:
            end_x = length * 0.5
            end_y = math.sin(math.pi * wave_freq) * arc_amp
            for _ in range(3):
                wire = bmesh.ops.create_cone(
                    bm, cap_ends=True, cap_tris=False, segments=6,
                    radius1=radius * 0.22, radius2=radius * 0.1, depth=length * 0.18
                )
                bmesh.ops.rotate(
                    bm, cent=(0, 0, 0),
                    matrix=Euler((random.uniform(-0.5, 0.5), math.pi * 0.5 + random.uniform(-0.4, 0.4), random.uniform(-0.5, 0.5))).to_matrix(),
                    verts=wire["verts"]
                )
                bmesh.ops.translate(bm, vec=(end_x + length * 0.07, end_y, radius * 0.85), verts=wire["verts"])

    elif item_type == 'BARREL':
        radius = random.uniform(1.8, 2.5) * s
        height = random.uniform(4.2, 5.8) * s
        bmesh.ops.create_cone(
            bm, cap_ends=True, cap_tris=False, segments=24,
            radius1=radius, radius2=radius, depth=height
        )
        bmesh.ops.translate(bm, vec=(0.0, 0.0, height * 0.48), verts=bm.verts)
        for z_ratio in (0.04, 0.34, 0.66, 0.96):
            rim = bmesh.ops.create_cone(
                bm, cap_ends=True, cap_tris=False, segments=24,
                radius1=radius * 1.08, radius2=radius * 1.08, depth=height * 0.06
            )
            bmesh.ops.translate(bm, vec=(0.0, 0.0, height * z_ratio), verts=rim["verts"])
        bung = bmesh.ops.create_cone(
            bm, cap_ends=True, cap_tris=False, segments=10,
            radius1=radius * 0.18, radius2=radius * 0.18, depth=height * 0.08
        )
        bmesh.ops.translate(bm, vec=(radius * 0.45, 0.0, height * 0.98), verts=bung["verts"])
        if damage > 0.15:
            subdivide_for_damage(bm, cuts=3)
        if random.random() < 0.55:
            bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Euler((0.0, math.pi * 0.5, 0.0)).to_matrix(), verts=bm.verts)
            bmesh.ops.translate(bm, vec=(0.0, 0.0, radius * 0.85), verts=bm.verts)

    elif item_type == 'TORN_HULL':
        w = random.uniform(5.5, 9.5) * s
        d = random.uniform(4.5, 8.0) * s
        h = random.uniform(0.75, 1.3) * s
        bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=(w, d, h), verts=bm.verts)
        bmesh.ops.translate(bm, vec=(0.0, 0.0, h * 0.5), verts=bm.verts)
        subdivide_for_damage(bm, cuts=5)
        tear_sign_x = random.choice([-1.0, 1.0])
        tear_sign_y = random.choice([-1.0, 1.0])
        for v in bm.verts:
            score = (v.co.x / (w * 0.5)) * tear_sign_x + (v.co.y / (d * 0.5)) * tear_sign_y
            if score > 0.65:
                pull = (score - 0.65) * 0.55
                v.co.x -= tear_sign_x * w * pull * random.uniform(0.5, 1.2)
                v.co.y -= tear_sign_y * d * pull * random.uniform(0.5, 1.2)
                if v.co.z > h * 0.25:
                    v.co.z += h * random.uniform(0.4, 1.8) * pull
        strut = bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=(w * 0.75, d * 0.14, h * 0.7), verts=strut["verts"])
        bmesh.ops.translate(bm, vec=(0.0, 0.0, h * 1.15), verts=strut["verts"])

    else:  # SHRAPNEL
        bmesh.ops.create_icosphere(bm, subdivisions=2, radius=2.2 * s)
        for v in bm.verts:
            v.co.x *= random.uniform(0.65, 1.65)
            v.co.y *= random.uniform(0.65, 1.65)
            v.co.z *= random.uniform(0.28, 0.72)
        bmesh.ops.translate(bm, vec=(0.0, 0.0, 0.75 * s), verts=bm.verts)

# End of file: themes/scifi.py
