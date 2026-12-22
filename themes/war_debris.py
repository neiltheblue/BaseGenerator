import math
import random
import bmesh
from mathutils import Vector, Euler
from .common import subdivide_for_damage

THEME_ID = 'WAR_DEBRIS'
THEME_LABEL = "Battlefield & War Debris"
THEME_DESC = "Barbed wire coils, landmines, sandbags, Czech hedgehogs, and shell casings"

ITEMS = [
    ('BARBED_WIRE', "Barbed Wire Coil", "Helical coil of thick wire studded with sharp barbs", 'MOD_SCREW', 33),
    ('LANDMINE', "Landmine", "Ribbed circular mine with central pressure-plate detonator", 'RADIOBUT_ON', 34),
    ('SANDBAGS', "Sandbag Stack", "Staggered stack of plump battlefield sandbags", 'MOD_CLOTH', 35),
    ('HEDGEHOG', "Czech Hedgehog", "Three intersecting steel girders forming an anti-tank obstacle", 'AXIS_XYZ', 36),
    ('SHELL_CASINGS', "Shells & Mortar", "Cluster of spent artillery casings and an unexploded mortar shell", 'MESH_CYLINDER', 37),
]

LABELS = {
    'BARBED_WIRE': "BarbedWire",
    'LANDMINE': "Landmine",
    'SANDBAGS': "Sandbags",
    'HEDGEHOG': "CzechHedgehog",
    'SHELL_CASINGS': "ShellCasings",
}

FLAT_SHADED_TYPES = {'HEDGEHOG'}


def build(bm, item_type, s, damage):
    if item_type == 'BARBED_WIRE':
        coil_r = random.uniform(1.3, 1.85) * s
        length = random.uniform(5.5, 8.5) * s
        wire_r = 0.24 * s
        turns = random.uniform(3.2, 4.5)
        steps = 44
        prev_ring = None
        barb_points = []

        for i in range(steps + 1):
            t = i / steps
            ang = t * turns * 2.0 * math.pi
            cx = (t - 0.5) * length
            cy = math.cos(ang) * coil_r
            cz = coil_r * 0.92 + math.sin(ang) * coil_r

            # Tangent vector along helix for clean ring orientation
            tx = length
            ty = -math.sin(ang) * coil_r * turns * 2.0 * math.pi
            tz = math.cos(ang) * coil_r * turns * 2.0 * math.pi
            t_vec = Vector((tx, ty, tz)).normalized()
            ref_up = Vector((0.0, 0.0, 1.0)) if abs(t_vec.z) < 0.9 else Vector((0.0, 1.0, 0.0))
            n_vec = t_vec.cross(ref_up).normalized()
            b_vec = t_vec.cross(n_vec).normalized()

            ring = []
            for k in range(6):
                a = (2.0 * math.pi * k) / 6
                off = (n_vec * math.cos(a) + b_vec * math.sin(a)) * wire_r
                ring.append(bm.verts.new((cx + off.x, cy + off.y, cz + off.z)))

            if prev_ring is not None:
                for k in range(6):
                    kn = (k + 1) % 6
                    bm.faces.new((prev_ring[k], prev_ring[kn], ring[kn], ring[k]))
            else:
                bm.faces.new(list(reversed(ring)))
            if i == steps:
                bm.faces.new(ring)
            prev_ring = ring

            if i % 4 == 2 and i < steps - 1:
                barb_points.append((Vector((cx, cy, cz)), n_vec, b_vec))

        # Add chunky 4-point barbs along the coil
        for pt, n_vec, b_vec in barb_points:
            for d_vec in (n_vec, -n_vec, b_vec, -b_vec):
                barb = bmesh.ops.create_cone(
                    bm, cap_ends=True, cap_tris=True, segments=4,
                    radius1=wire_r * 0.72, radius2=wire_r * 0.12, depth=wire_r * 2.6
                )
                rot_q = Vector((0.0, 0.0, 1.0)).rotation_difference(d_vec)
                bmesh.ops.rotate(bm, cent=(0.0, 0.0, 0.0), matrix=rot_q.to_matrix(), verts=barb["verts"])
                bmesh.ops.translate(bm, vec=pt + d_vec * (wire_r * 1.15), verts=barb["verts"])

    elif item_type == 'LANDMINE':
        radius = random.uniform(2.2, 3.1) * s
        height = random.uniform(0.95, 1.35) * s
        body = bmesh.ops.create_cone(
            bm, cap_ends=True, cap_tris=False, segments=20,
            radius1=radius, radius2=radius * 0.9, depth=height
        )
        bmesh.ops.translate(bm, vec=(0.0, 0.0, height * 0.45), verts=body["verts"])
        top_edges = [e for e in bm.edges if all(v.co.z > height * 0.5 for v in e.verts)]
        if top_edges:
            bmesh.ops.bevel(bm, geom=top_edges, offset=radius * 0.08, segments=1, affect='EDGES')

        # Central pressure plate
        plate = bmesh.ops.create_cone(
            bm, cap_ends=True, cap_tris=False, segments=16,
            radius1=radius * 0.48, radius2=radius * 0.44, depth=height * 0.35
        )
        bmesh.ops.translate(bm, vec=(0.0, 0.0, height * 0.98), verts=plate["verts"])

        # Center fuse cap
        fuse = bmesh.ops.create_cone(
            bm, cap_ends=True, cap_tris=False, segments=10,
            radius1=radius * 0.15, radius2=radius * 0.15, depth=height * 0.3
        )
        bmesh.ops.translate(bm, vec=(0.0, 0.0, height * 1.18), verts=fuse["verts"])

        # Radial reinforcement ribs
        for i in range(6):
            ang = (2.0 * math.pi * i) / 6
            rib = bmesh.ops.create_cube(bm, size=1.0)
            bmesh.ops.scale(bm, vec=(radius * 0.42, radius * 0.11, height * 0.28), verts=rib["verts"])
            bmesh.ops.translate(bm, vec=(radius * 0.68, 0.0, height * 0.9), verts=rib["verts"])
            bmesh.ops.rotate(bm, cent=(0.0, 0.0, 0.0), matrix=Euler((0.0, 0.0, ang)).to_matrix(), verts=rib["verts"])

    elif item_type == 'SANDBAGS':
        bag_specs = [
            (-1.9 * s, 0.0, 0.45 * s, 0.05),
            (1.9 * s, 0.05 * s, 0.45 * s, -0.06),
            (0.0, 0.08 * s, 1.25 * s, 0.04),
        ]
        if random.random() < 0.6:
            bag_specs.append((-0.1 * s, -1.65 * s, 0.45 * s, 0.12))

        for bx, by, bz, yaw in bag_specs:
            bw = random.uniform(3.4, 4.2) * s
            bd = random.uniform(1.7, 2.2) * s
            bh = random.uniform(0.85, 1.1) * s
            prev_verts = set(bm.verts)
            bag = bmesh.ops.create_cube(bm, size=1.0)
            b_verts = bag["verts"]
            bmesh.ops.scale(bm, vec=(bw, bd, bh), verts=b_verts)
            subdivide_for_damage(bm, cuts=2)
            new_verts = [v for v in bm.verts if v not in prev_verts]
            for v in new_verts:
                nx = abs(v.co.x) / (bw * 0.5)
                ny = abs(v.co.y) / (bd * 0.5)
                # Plump pillow profile with pinched stitched ends
                bulge = math.cos(min(1.0, nx) * math.pi * 0.45) * math.cos(min(1.0, ny) * math.pi * 0.35)
                v.co.z *= (0.45 + 0.65 * bulge)
                if nx > 0.75:
                    v.co.y *= 0.65
            bmesh.ops.rotate(bm, cent=(0.0, 0.0, 0.0), matrix=Euler((0.0, 0.0, yaw)).to_matrix(), verts=new_verts)
            bmesh.ops.translate(bm, vec=(bx, by, bz), verts=new_verts)

    elif item_type == 'HEDGEHOG':
        beam_len = random.uniform(6.5, 8.5) * s
        beam_w = random.uniform(0.75, 1.0) * s
        rotations = [
            Euler((0.62, 0.35, 0.0)),
            Euler((-0.62, 0.35, 2.09)),
            Euler((0.0, -0.72, 4.18)),
        ]
        for rot in rotations:
            beam = bmesh.ops.create_cube(bm, size=1.0)
            b_verts = beam["verts"]
            bmesh.ops.scale(bm, vec=(beam_w, beam_w, beam_len), verts=b_verts)
            bmesh.ops.rotate(bm, cent=(0.0, 0.0, 0.0), matrix=rot.to_matrix(), verts=b_verts)
            bmesh.ops.translate(bm, vec=(0.0, 0.0, beam_len * 0.34), verts=b_verts)

    elif item_type == 'SHELL_CASINGS':
        # 2 to 3 spent brass artillery shell casings
        casing_count = random.randint(2, 3)
        for i in range(casing_count):
            c_rad = random.uniform(0.45, 0.62) * s
            c_len = random.uniform(2.6, 3.8) * s
            casing = bmesh.ops.create_cone(
                bm, cap_ends=True, cap_tris=False, segments=12,
                radius1=c_rad * 1.12, radius2=c_rad * 0.92, depth=c_len
            )
            c_verts = casing["verts"]
            bmesh.ops.rotate(bm, cent=(0.0, 0.0, 0.0), matrix=Euler((0.0, math.pi * 0.5, 0.0)).to_matrix(), verts=c_verts)
            yaw = random.uniform(0.0, 2.0 * math.pi)
            bmesh.ops.rotate(bm, cent=(0.0, 0.0, 0.0), matrix=Euler((0.0, 0.0, yaw)).to_matrix(), verts=c_verts)
            ox = random.uniform(-1.5, 1.5) * s
            oy = random.uniform(-1.5, 1.5) * s
            bmesh.ops.translate(bm, vec=(ox, oy, c_rad * 0.9), verts=c_verts)

        # Unexploded finned mortar round partially embedded at an angle
        m_rad = 0.72 * s
        m_len = 4.2 * s
        prev_verts = set(bm.verts)
        mortar = bmesh.ops.create_cone(
            bm, cap_ends=True, cap_tris=False, segments=14,
            radius1=m_rad * 0.45, radius2=m_rad, depth=m_len * 0.7
        )
        nose = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=m_rad)
        for v in nose["verts"]:
            if v.co.z < 0.0:
                v.co.z = 0.0
            else:
                v.co.z *= 1.45
        bmesh.ops.translate(bm, vec=(0.0, 0.0, m_len * 0.35), verts=nose["verts"])
        for f_idx in range(4):
            ang = (math.pi * 0.5) * f_idx
            fin = bmesh.ops.create_cube(bm, size=1.0)
            bmesh.ops.scale(bm, vec=(m_rad * 1.6, 0.14 * s, m_len * 0.28), verts=fin["verts"])
            bmesh.ops.translate(bm, vec=(0.0, 0.0, -m_len * 0.38), verts=fin["verts"])
            bmesh.ops.rotate(bm, cent=(0.0, 0.0, 0.0), matrix=Euler((0.0, 0.0, ang)).to_matrix(), verts=fin["verts"])

        mortar_verts = [v for v in bm.verts if v not in prev_verts]
        bmesh.ops.rotate(
            bm, cent=(0.0, 0.0, 0.0),
            matrix=Euler((random.uniform(0.45, 0.85), random.uniform(-0.35, 0.35), random.uniform(0.0, 6.28))).to_matrix(),
            verts=mortar_verts,
        )
        bmesh.ops.translate(bm, vec=(0.4 * s, -0.4 * s, m_len * 0.32), verts=mortar_verts)

# End of file: themes/war_debris.py
