import math
import random
import bmesh
from mathutils import Vector, Euler
from .common import subdivide_for_damage, build_crystal_spike

THEME_ID = 'CAVERN'
THEME_LABEL = "Caverns & Crystals"
THEME_DESC = "Crystal clusters, stalagmites, jagged boulders, and runestones"

ITEMS = [
    ('CRYSTAL', "Crystal Cluster", "Cluster of faceted hexagonal quartz spires", 'PMARKER_ACT', 15),
    ('STALAGMITE', "Stalagmite", "Tapered, ribbed cavern mineral spire", 'CONE', 16),
    ('BOULDER', "Jagged Boulder", "Faceted rock outcrop with fracture planes", 'MESH_ICOSPHERE', 17),
    ('RUNESTONE', "Runestone", "Weathered monolith slab with carved rune groove", 'MESH_CUBE', 18),
]

LABELS = {
    'CRYSTAL': "CrystalCluster",
    'STALAGMITE': "Stalagmite",
    'BOULDER': "Boulder",
    'RUNESTONE': "Runestone",
}

FLAT_SHADED_TYPES = {'CRYSTAL', 'BOULDER'}


def build(bm, item_type, s, damage):
    if item_type == 'CRYSTAL':
        main_r = random.uniform(0.85, 1.35) * s
        main_h = random.uniform(4.8, 7.8) * s
        build_crystal_spike(
            bm,
            radius=main_r,
            height=main_h,
            tilt_euler=Euler((random.uniform(-0.18, 0.18), random.uniform(-0.18, 0.18), random.uniform(0.0, 6.28))),
            offset_vec=Vector((0.0, 0.0, -0.15 * s)),
        )
        sub_count = random.randint(3, 5)
        for i in range(sub_count):
            ang = (2.0 * math.pi * i) / sub_count + random.uniform(-0.35, 0.35)
            dist = main_r * random.uniform(0.85, 1.45)
            ox = math.cos(ang) * dist
            oy = math.sin(ang) * dist
            tilt_x = math.sin(ang) * random.uniform(0.35, 0.72)
            tilt_y = -math.cos(ang) * random.uniform(0.35, 0.72)
            build_crystal_spike(
                bm,
                radius=main_r * random.uniform(0.45, 0.72),
                height=main_h * random.uniform(0.42, 0.72),
                tilt_euler=Euler((tilt_x, tilt_y, random.uniform(0.0, 6.28))),
                offset_vec=Vector((ox, oy, -0.15 * s)),
            )

    elif item_type == 'STALAGMITE':
        radius = random.uniform(1.6, 2.5) * s
        height = random.uniform(5.0, 8.5) * s
        rings = 10
        segs = 14
        ring_verts_list = []
        for r_idx in range(rings + 1):
            t = r_idx / rings
            z = t * height - 0.1 * s
            ring_r = radius * ((1.0 - t) ** 0.85) * (1.0 + 0.12 * math.sin(t * math.pi * 5.0))
            ring_r = max(0.08 * s, ring_r)
            ring = []
            for k in range(segs):
                ang = (2.0 * math.pi * k) / segs
                lobe = 1.0 + 0.16 * math.sin(ang * 4.0 + t * 2.0) + random.uniform(-0.06, 0.06)
                ring.append(bm.verts.new((math.cos(ang) * ring_r * lobe, math.sin(ang) * ring_r * lobe, z)))
            ring_verts_list.append(ring)

        bm.faces.new(list(reversed(ring_verts_list[0])))
        for r_idx in range(rings):
            r0 = ring_verts_list[r_idx]
            r1 = ring_verts_list[r_idx + 1]
            for k in range(segs):
                kn = (k + 1) % segs
                bm.faces.new((r0[k], r0[kn], r1[kn], r1[k]))
        bm.faces.new(ring_verts_list[-1])

    elif item_type == 'BOULDER':
        bmesh.ops.create_icosphere(bm, subdivisions=2, radius=2.6 * s)
        sx = random.uniform(0.85, 1.55)
        sy = random.uniform(0.85, 1.55)
        sz = random.uniform(0.55, 0.95)
        for v in bm.verts:
            v.co.x *= sx
            v.co.y *= sy
            v.co.z *= sz
            if v.co.z < -0.6 * s * sz:
                v.co.z = -0.6 * s * sz
        bmesh.ops.translate(bm, vec=(0.0, 0.0, 0.55 * s * sz), verts=bm.verts)

    elif item_type == 'RUNESTONE':
        w = random.uniform(3.2, 4.6) * s
        d = random.uniform(1.2, 1.9) * s
        h = random.uniform(5.2, 8.0) * s
        bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=(w, d, h), verts=bm.verts)
        bmesh.ops.translate(bm, vec=(0.0, 0.0, h * 0.48), verts=bm.verts)
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=min(w, d) * 0.16, segments=1, affect='EDGES')
        subdivide_for_damage(bm, cuts=3)
        for v in bm.verts:
            if v.co.z > h * 0.65:
                t = (v.co.z - h * 0.65) / (h * 0.35)
                v.co.x *= max(0.35, 1.0 - t * 0.45)
                v.co.y *= max(0.5, 1.0 - t * 0.25)
            if v.co.y < -d * 0.25 and h * 0.2 < v.co.z < h * 0.72:
                if abs(v.co.x) < 0.28 * s or abs(v.co.z - h * 0.48) < 0.24 * s:
                    v.co.y += 0.32 * s

# End of file: themes/cavern.py
