import math
import random
import bmesh
from mathutils import Euler
from .common import subdivide_for_damage

THEME_ID = 'FANTASY'
THEME_LABEL = "Fantasy Dungeon"
THEME_DESC = "Cobblestones, ruined pillars, and cracked dungeon flagstones"

ITEMS = [
    ('COBBLESTONE', "Cobblestones", "Cluster of weathered beveled flagstones", 'MESH_GRID', 12),
    ('PILLAR', "Ruined Pillar", "Fluted column stump with a sheared diagonal break", 'MESH_CYLINDER', 13),
    ('FLAGSTONE', "Flagstone Slab", "Cracked dungeon floor slab with chipped edges", 'MESH_PLANE', 14),
]

LABELS = {
    'COBBLESTONE': "Cobblestone",
    'PILLAR': "RuinedPillar",
    'FLAGSTONE': "Flagstone",
}

FLAT_SHADED_TYPES = set()


def build(bm, item_type, s, damage):
    if item_type == 'COBBLESTONE':
        stone_count = random.randint(3, 5)
        offsets = [
            (-1.8 * s, -1.4 * s),
            (1.9 * s, -1.2 * s),
            (-1.5 * s, 1.7 * s),
            (1.7 * s, 1.6 * s),
            (0.0, 0.1 * s),
        ]
        random.shuffle(offsets)
        for i in range(stone_count):
            ox, oy = offsets[i]
            sw = random.uniform(2.4, 3.8) * s
            sd = random.uniform(2.0, 3.4) * s
            sh = random.uniform(0.7, 1.35) * s
            prev_verts = set(bm.verts)
            res = bmesh.ops.create_cube(bm, size=1.0)
            s_verts = res["verts"]
            bmesh.ops.scale(bm, vec=(sw, sd, sh), verts=s_verts)
            bmesh.ops.translate(bm, vec=(0.0, 0.0, sh * 0.45), verts=s_verts)
            stone_edges = [e for e in bm.edges if e.verts[0] in s_verts and e.verts[1] in s_verts]
            bmesh.ops.bevel(bm, geom=stone_edges, offset=min(sw, sd, sh) * 0.22, segments=2, affect='EDGES')
            new_stone_verts = [v for v in bm.verts if v not in prev_verts]
            yaw = random.uniform(-0.35, 0.35)
            bmesh.ops.rotate(bm, cent=(0.0, 0.0, 0.0), matrix=Euler((0.0, 0.0, yaw)).to_matrix(), verts=new_stone_verts)
            bmesh.ops.translate(bm, vec=(ox, oy, 0.0), verts=new_stone_verts)

    elif item_type == 'PILLAR':
        radius = random.uniform(2.2, 3.2) * s
        height = random.uniform(4.5, 7.5) * s
        segs = 24
        bmesh.ops.create_cone(
            bm, cap_ends=True, cap_tris=False, segments=segs,
            radius1=radius * 1.15, radius2=radius * 1.15, depth=height * 0.22
        )
        bmesh.ops.translate(bm, vec=(0.0, 0.0, height * 0.1), verts=bm.verts)
        shaft = bmesh.ops.create_cone(
            bm, cap_ends=True, cap_tris=False, segments=segs,
            radius1=radius, radius2=radius * 0.94, depth=height * 0.85
        )
        shaft_verts = shaft["verts"]
        bmesh.ops.translate(bm, vec=(0.0, 0.0, height * 0.55), verts=shaft_verts)
        for v in shaft_verts:
            if v.co.z > height * 0.2:
                ang = math.atan2(v.co.y, v.co.x)
                flute = 1.0 - 0.07 * max(0.0, math.cos(ang * 12.0))
                v.co.x *= flute
                v.co.y *= flute
        break_tilt = random.uniform(0.35, 0.75)
        break_dir = random.uniform(0.0, 2.0 * math.pi)
        bx, by = math.cos(break_dir), math.sin(break_dir)
        for v in bm.verts:
            if v.co.z > height * 0.55:
                proj = (v.co.x * bx + v.co.y * by) / radius
                v.co.z += proj * radius * break_tilt + random.uniform(-0.2, 0.2) * s

    elif item_type == 'FLAGSTONE':
        w = random.uniform(5.5, 9.0) * s
        d = random.uniform(4.5, 8.0) * s
        h = random.uniform(0.85, 1.4) * s
        bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=(w, d, h), verts=bm.verts)
        bmesh.ops.translate(bm, vec=(0.0, 0.0, h * 0.48), verts=bm.verts)
        top_edges = [e for e in bm.edges if all(v.co.z > h * 0.5 for v in e.verts)]
        if top_edges:
            bmesh.ops.bevel(bm, geom=top_edges, offset=min(w, d) * 0.1, segments=1, affect='EDGES')
        subdivide_for_damage(bm, cuts=3)

# End of file: themes/fantasy.py
