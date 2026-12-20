import math
import random
import bmesh
from mathutils import Euler

THEME_ID = 'WEAPONS_TOOLS'
THEME_LABEL = "Tools & Weapons"
THEME_DESC = "Broken swords, battle axes, shields, warhammers, and pickaxes"

ITEMS = [
    ('SWORD', "Broken Sword", "Broadsword with jagged snapped blade, crossguard, and pommel", 'FIXED_SIZE', 28),
    ('AXE', "Battle Axe", "Bearded war axe head on a stout haft", 'TOOL_SETTINGS', 29),
    ('SHIELD', "Battered Shield", "Domed round shield with central boss and rim", 'MESH_CIRCLE', 30),
    ('HAMMER', "Warhammer / Mallet", "Heavy chamfered hammer head on a shaft", 'MOD_BUILD', 31),
    ('PICKAXE', "Pickaxe", "Curved dual-pointed mining pickaxe", 'CON_TRACKTO', 32),
]

LABELS = {
    'SWORD': "BrokenSword",
    'AXE': "BattleAxe",
    'SHIELD': "Shield",
    'HAMMER': "Warhammer",
    'PICKAXE': "Pickaxe",
}

FLAT_SHADED_TYPES = {'SWORD', 'AXE', 'HAMMER', 'PICKAXE'}


def build(bm, item_type, s, damage):
    if item_type == 'SWORD':
        blade_len = random.uniform(6.5, 9.5) * s
        blade_w = random.uniform(1.1, 1.55) * s
        blade_t = 0.28 * s
        bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=(blade_len, blade_w, blade_t), verts=bm.verts)
        bmesh.ops.translate(bm, vec=(blade_len * 0.35, 0.0, blade_t * 0.65), verts=bm.verts)
        max_bx = max(v.co.x for v in bm.verts)
        for v in bm.verts:
            if v.co.x > max_bx - blade_w * 0.6:
                v.co.x += (v.co.y / max(1e-5, blade_w)) * blade_w * 0.85
        guard = bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=(0.45 * s, blade_w * 2.5, blade_t * 1.9), verts=guard["verts"])
        bmesh.ops.translate(bm, vec=(-blade_len * 0.16, 0.0, blade_t * 0.85), verts=guard["verts"])
        grip = bmesh.ops.create_cone(
            bm, cap_ends=True, cap_tris=False, segments=10,
            radius1=0.26 * s, radius2=0.24 * s, depth=2.1 * s
        )
        bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Euler((0.0, math.pi * 0.5, 0.0)).to_matrix(), verts=grip["verts"])
        bmesh.ops.translate(bm, vec=(-blade_len * 0.16 - 1.25 * s, 0.0, blade_t * 0.85), verts=grip["verts"])
        pommel = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.45 * s)
        bmesh.ops.translate(bm, vec=(-blade_len * 0.16 - 2.4 * s, 0.0, blade_t * 0.85), verts=pommel["verts"])

    elif item_type == 'AXE':
        haft_len = random.uniform(7.5, 10.5) * s
        haft_r = 0.28 * s
        haft = bmesh.ops.create_cone(
            bm, cap_ends=True, cap_tris=False, segments=10,
            radius1=haft_r * 1.1, radius2=haft_r * 0.9, depth=haft_len
        )
        bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Euler((0.0, math.pi * 0.5, 0.0)).to_matrix(), verts=haft["verts"])
        bmesh.ops.translate(bm, vec=(0.0, 0.0, haft_r * 1.1), verts=haft["verts"])
        head = bmesh.ops.create_cube(bm, size=1.0)
        h_verts = head["verts"]
        bmesh.ops.scale(bm, vec=(2.1 * s, 2.8 * s, 0.42 * s), verts=h_verts)
        for v in h_verts:
            if v.co.y > 0.0:
                v.co.x *= 1.45
                v.co.z *= 0.25
        bmesh.ops.translate(bm, vec=(haft_len * 0.32, 1.15 * s, haft_r * 1.1), verts=h_verts)

    elif item_type == 'SHIELD':
        radius = random.uniform(3.2, 4.6) * s
        segs = 20
        rings = 4
        ring_verts_list = []
        for r_idx in range(rings + 1):
            t = r_idx / rings
            r_cur = max(0.05 * s, radius * t)
            dome_z = math.cos(t * math.pi * 0.5) * (0.95 * s) + 0.22 * s
            ring = []
            for k in range(segs):
                ang = (2.0 * math.pi * k) / segs
                ring.append(bm.verts.new((math.cos(ang) * r_cur, math.sin(ang) * r_cur, dome_z)))
            ring_verts_list.append(ring)
        for r_idx in range(rings):
            r0 = ring_verts_list[r_idx]
            r1 = ring_verts_list[r_idx + 1]
            for k in range(segs):
                kn = (k + 1) % segs
                bm.faces.new((r0[k], r0[kn], r1[kn], r1[k]))
        bmesh.ops.solidify(bm, geom=list(bm.faces), thickness=0.26 * s)
        boss = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=radius * 0.24)
        for v in boss["verts"]:
            if v.co.z < 0.0:
                v.co.z = 0.0
        bmesh.ops.translate(bm, vec=(0.0, 0.0, 1.1 * s), verts=boss["verts"])

    elif item_type == 'HAMMER':
        haft_len = random.uniform(7.0, 10.0) * s
        haft_r = 0.3 * s
        haft = bmesh.ops.create_cone(
            bm, cap_ends=True, cap_tris=False, segments=10,
            radius1=haft_r * 1.1, radius2=haft_r, depth=haft_len
        )
        bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Euler((0.0, math.pi * 0.5, 0.0)).to_matrix(), verts=haft["verts"])
        bmesh.ops.translate(bm, vec=(0.0, 0.0, 0.85 * s), verts=haft["verts"])
        head = bmesh.ops.create_cube(bm, size=1.0)
        h_verts = head["verts"]
        bmesh.ops.scale(bm, vec=(1.65 * s, 3.2 * s, 1.55 * s), verts=h_verts)
        bmesh.ops.translate(bm, vec=(haft_len * 0.34, 0.0, 0.85 * s), verts=h_verts)
        h_edges = [e for e in bm.edges if e.verts[0] in h_verts and e.verts[1] in h_verts]
        bmesh.ops.bevel(bm, geom=h_edges, offset=0.22 * s, segments=1, affect='EDGES')

    elif item_type == 'PICKAXE':
        haft_len = random.uniform(7.5, 10.5) * s
        haft_r = 0.28 * s
        haft = bmesh.ops.create_cone(
            bm, cap_ends=True, cap_tris=False, segments=10,
            radius1=haft_r * 1.1, radius2=haft_r, depth=haft_len
        )
        bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Euler((0.0, math.pi * 0.5, 0.0)).to_matrix(), verts=haft["verts"])
        bmesh.ops.translate(bm, vec=(0.0, 0.0, 0.55 * s), verts=haft["verts"])
        segs = 10
        pick_span = 5.4 * s
        prev_ring = None
        for k in range(segs + 1):
            t = (k / segs) - 0.5
            py = t * pick_span
            px = haft_len * 0.34 - (t * t) * 2.4 * s
            taper = max(0.06 * s, 0.42 * s * (1.0 - abs(t) * 1.85))
            ring = []
            for m in range(4):
                ang = (2.0 * math.pi * m) / 4 + math.pi * 0.25
                ring.append(bm.verts.new((px + math.cos(ang) * taper, py, 0.55 * s + math.sin(ang) * taper * 0.7)))
            if prev_ring is not None:
                for m in range(4):
                    mn = (m + 1) % 4
                    bm.faces.new((prev_ring[m], prev_ring[mn], ring[mn], ring[m]))
            else:
                bm.faces.new(list(reversed(ring)))
            if k == segs:
                bm.faces.new(ring)
            prev_ring = ring

# End of file: themes/weapons_tools.py
