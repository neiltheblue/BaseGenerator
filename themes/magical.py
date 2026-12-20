import math
import random
import bmesh
from mathutils import Vector, Euler
from .common import build_crystal_spike

THEME_ID = 'MAGICAL'
THEME_LABEL = "Arcane & Magical Items"
THEME_DESC = "Potion bottles, spellbooks, scrolls, crystal staves, and summoning candles"

ITEMS = [
    ('POTION_BOTTLE', "Potion Bottles", "Cluster of corked alchemical flasks and faceted vials", 'MATFLUID', 38),
    ('SPELLBOOK', "Spellbook / Grimoire", "Hardcover tome with recessed page block and raised spine bands", 'ASSET_MANAGER', 39),
    ('SCROLL', "Arcane Scroll", "Rolled parchment scroll with turned wooden finials and seal band", 'FILE_TEXT', 40),
    ('STAFF', "Crystal Staff", "Gnarled arcane staff cradling a faceted crystal orb", 'LIGHT_POINT', 41),
    ('CANDLES', "Ritual Candles", "Cluster of melted pillar candles with wax drips and flames", 'LIGHT_SUN', 42),
]

LABELS = {
    'POTION_BOTTLE': "PotionBottles",
    'SPELLBOOK': "Spellbook",
    'SCROLL': "ArcaneScroll",
    'STAFF': "CrystalStaff",
    'CANDLES': "RitualCandles",
}

FLAT_SHADED_TYPES = set()
UPRIGHT_PLANT_TYPES = {'POTION_BOTTLE', 'CANDLES'}


def _build_single_flask(bm, body_r, neck_h, offset_vec, tilt_euler):
    prev_verts = set(bm.verts)
    # Bulbous round-bottom flask body flattened slightly at base
    body = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=body_r)
    for v in body["verts"]:
        if v.co.z < -body_r * 0.65:
            v.co.z = -body_r * 0.65
    bmesh.ops.translate(bm, vec=(0.0, 0.0, body_r * 0.65), verts=body["verts"])

    # Narrow bottleneck
    neck_r = body_r * 0.34
    neck = bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=12,
        radius1=neck_r * 1.15, radius2=neck_r, depth=neck_h
    )
    bmesh.ops.translate(bm, vec=(0.0, 0.0, body_r * 1.55 + neck_h * 0.45), verts=neck["verts"])

    # Rolled glass lip collar
    lip = bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=12,
        radius1=neck_r * 1.38, radius2=neck_r * 1.38, depth=neck_h * 0.25
    )
    bmesh.ops.translate(bm, vec=(0.0, 0.0, body_r * 1.55 + neck_h * 0.88), verts=lip["verts"])

    # Tapered cork stopper
    cork = bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=10,
        radius1=neck_r * 0.78, radius2=neck_r * 1.05, depth=neck_h * 0.48
    )
    bmesh.ops.translate(bm, vec=(0.0, 0.0, body_r * 1.55 + neck_h * 1.15), verts=cork["verts"])

    flask_verts = [v for v in bm.verts if v not in prev_verts]
    bmesh.ops.rotate(bm, cent=(0.0, 0.0, 0.0), matrix=tilt_euler.to_matrix(), verts=flask_verts)
    bmesh.ops.translate(bm, vec=offset_vec, verts=flask_verts)


def build(bm, item_type, s, damage):
    if item_type == 'POTION_BOTTLE':
        flask_count = random.randint(2, 3)
        offsets = [(0.0, 0.0), (1.85 * s, 0.85 * s), (-1.65 * s, 1.1 * s)]
        for i in range(flask_count):
            ox, oy = offsets[i]
            f_scale = 1.0 if i == 0 else random.uniform(0.68, 0.88)
            body_r = random.uniform(1.15, 1.55) * s * f_scale
            neck_h = random.uniform(1.1, 1.5) * s * f_scale
            tilt = Euler((random.uniform(-0.12, 0.12), random.uniform(-0.12, 0.12), random.uniform(0.0, 6.28)))
            _build_single_flask(bm, body_r, neck_h, Vector((ox, oy, -0.05 * s)), tilt)

    elif item_type == 'SPELLBOOK':
        w = random.uniform(4.4, 5.8) * s
        d = random.uniform(5.6, 7.2) * s
        h = random.uniform(1.3, 1.85) * s
        cover_t = h * 0.16

        # Bottom and top leather boards
        for z_pos in (cover_t * 0.5, h - cover_t * 0.5):
            board = bmesh.ops.create_cube(bm, size=1.0)
            b_verts = board["verts"]
            bmesh.ops.scale(bm, vec=(w, d, cover_t), verts=b_verts)
            bmesh.ops.translate(bm, vec=(0.0, 0.0, z_pos), verts=b_verts)
            b_edges = [e for e in bm.edges if e.verts[0] in b_verts and e.verts[1] in b_verts]
            bmesh.ops.bevel(bm, geom=b_edges, offset=cover_t * 0.35, segments=1, affect='EDGES')

        # Rounded spine on -X edge with raised ribs
        spine = bmesh.ops.create_cone(
            bm, cap_ends=True, cap_tris=False, segments=12,
            radius1=h * 0.52, radius2=h * 0.52, depth=d
        )
        bmesh.ops.rotate(bm, cent=(0.0, 0.0, 0.0), matrix=Euler((math.pi * 0.5, 0.0, 0.0)).to_matrix(), verts=spine["verts"])
        bmesh.ops.translate(bm, vec=(-w * 0.48, 0.0, h * 0.5), verts=spine["verts"])

        for rib_t in (-0.32, 0.0, 0.32):
            rib = bmesh.ops.create_cone(
                bm, cap_ends=True, cap_tris=False, segments=12,
                radius1=h * 0.58, radius2=h * 0.58, depth=d * 0.08
            )
            bmesh.ops.rotate(bm, cent=(0.0, 0.0, 0.0), matrix=Euler((math.pi * 0.5, 0.0, 0.0)).to_matrix(), verts=rib["verts"])
            bmesh.ops.translate(bm, vec=(-w * 0.48, rib_t * d, h * 0.5), verts=rib["verts"])

        # Recessed parchment page block
        pages = bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=(w * 0.88, d * 0.9, h - cover_t * 1.8), verts=pages["verts"])
        bmesh.ops.translate(bm, vec=(w * 0.03, 0.0, h * 0.5), verts=pages["verts"])

        # Front metallic clasp on +X edge
        clasp = bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=(0.35 * s, d * 0.18, h * 1.04), verts=clasp["verts"])
        bmesh.ops.translate(bm, vec=(w * 0.49, 0.0, h * 0.5), verts=clasp["verts"])

    elif item_type == 'SCROLL':
        radius = random.uniform(0.65, 0.9) * s
        length = random.uniform(5.2, 7.2) * s

        # Rolled parchment cylinder
        roll = bmesh.ops.create_cone(
            bm, cap_ends=True, cap_tris=False, segments=16,
            radius1=radius, radius2=radius * 0.96, depth=length
        )
        bmesh.ops.rotate(bm, cent=(0.0, 0.0, 0.0), matrix=Euler((0.0, math.pi * 0.5, 0.0)).to_matrix(), verts=roll["verts"])
        bmesh.ops.translate(bm, vec=(0.0, 0.0, radius * 0.92), verts=roll["verts"])

        # Wooden roller rod + turned finials protruding at both ends
        rod = bmesh.ops.create_cone(
            bm, cap_ends=True, cap_tris=False, segments=10,
            radius1=radius * 0.28, radius2=radius * 0.28, depth=length * 1.24
        )
        bmesh.ops.rotate(bm, cent=(0.0, 0.0, 0.0), matrix=Euler((0.0, math.pi * 0.5, 0.0)).to_matrix(), verts=rod["verts"])
        bmesh.ops.translate(bm, vec=(0.0, 0.0, radius * 0.92), verts=rod["verts"])

        for end_sign in (-1.0, 1.0):
            finial = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=radius * 0.45)
            bmesh.ops.translate(bm, vec=(end_sign * length * 0.62, 0.0, radius * 0.92), verts=finial["verts"])

        # Ribbon band & wax seal in center
        band = bmesh.ops.create_cone(
            bm, cap_ends=True, cap_tris=False, segments=16,
            radius1=radius * 1.08, radius2=radius * 1.08, depth=length * 0.14
        )
        bmesh.ops.rotate(bm, cent=(0.0, 0.0, 0.0), matrix=Euler((0.0, math.pi * 0.5, 0.0)).to_matrix(), verts=band["verts"])
        bmesh.ops.translate(bm, vec=(0.0, 0.0, radius * 0.92), verts=band["verts"])

        seal = bmesh.ops.create_cone(
            bm, cap_ends=True, cap_tris=False, segments=12,
            radius1=radius * 0.48, radius2=radius * 0.44, depth=radius * 0.25
        )
        bmesh.ops.translate(bm, vec=(0.0, 0.0, radius * 1.98), verts=seal["verts"])

    elif item_type == 'STAFF':
        length = random.uniform(8.5, 11.5) * s
        shaft_r = 0.28 * s
        segs = 12
        prev_ring = None

        # Slightly gnarled wooden shaft lying along X
        for i in range(segs + 1):
            t = i / segs
            px = (t - 0.5) * length
            py = math.sin(t * math.pi * 1.6) * (0.45 * s)
            cur_r = shaft_r * (0.85 + 0.35 * t)
            pz = cur_r * 1.05
            ring = []
            for k in range(8):
                ang = (2.0 * math.pi * k) / 8
                ring.append(bm.verts.new((px, py + math.cos(ang) * cur_r, pz + math.sin(ang) * cur_r)))
            if prev_ring is not None:
                for k in range(8):
                    kn = (k + 1) % 8
                    bm.faces.new((prev_ring[k], prev_ring[kn], ring[kn], ring[k]))
            else:
                bm.faces.new(list(reversed(ring)))
            if i == segs:
                bm.faces.new(ring)
            prev_ring = ring

        # Crystal head at +X tip
        tip_x = length * 0.5 + 0.65 * s
        tip_y = math.sin(math.pi * 1.6) * (0.45 * s)
        tip_z = shaft_r * 1.25
        build_crystal_spike(
            bm,
            radius=0.72 * s,
            height=2.2 * s,
            tilt_euler=Euler((0.0, math.pi * 0.5, 0.0)),
            offset_vec=Vector((tip_x - 0.5 * s, tip_y, tip_z)),
        )

    elif item_type == 'CANDLES':
        candle_specs = [
            (0.0, 0.0, 0.58 * s, 3.4 * s),
            (1.15 * s, 0.55 * s, 0.48 * s, 2.3 * s),
            (-1.05 * s, 0.72 * s, 0.52 * s, 2.8 * s),
        ]
        for cx, cy, cr, ch in candle_specs:
            # Wax pillar
            pillar = bmesh.ops.create_cone(
                bm, cap_ends=True, cap_tris=False, segments=12,
                radius1=cr * 1.06, radius2=cr * 0.94, depth=ch
            )
            bmesh.ops.translate(bm, vec=(cx, cy, ch * 0.48), verts=pillar["verts"])

            # Dripping wax beads down the side
            for d_idx in range(2):
                ang = random.uniform(0.0, 2.0 * math.pi)
                drip_h = ch * random.uniform(0.35, 0.65)
                drip = bmesh.ops.create_cone(
                    bm, cap_ends=True, cap_tris=False, segments=6,
                    radius1=cr * 0.22, radius2=cr * 0.14, depth=drip_h
                )
                bmesh.ops.translate(
                    bm,
                    vec=(cx + math.cos(ang) * cr * 0.96, cy + math.sin(ang) * cr * 0.96, ch - drip_h * 0.5),
                    verts=drip["verts"],
                )

            # Teardrop flame on top
            flame = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=cr * 0.42)
            for v in flame["verts"]:
                if v.co.z > 0.0:
                    v.co.z *= 2.1
                    v.co.x *= 0.65
                    v.co.y *= 0.65
            bmesh.ops.translate(bm, vec=(cx, cy, ch + cr * 0.65), verts=flame["verts"])

# End of file: themes/magical.py
