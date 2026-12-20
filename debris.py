import math
import random
import bmesh
from mathutils import Vector, Euler

def _subdivide_for_damage(bm, cuts=3):
    """Subdivides edges so bullet craters, twisting, gouges, and tears deform cleanly."""
    if cuts <= 0 or not bm.edges:
        return
    bmesh.ops.subdivide_edges(
        bm,
        edges=list(bm.edges),
        cuts=cuts,
        use_grid_fill=True,
    )

def _apply_bullet_holes(bm, scale_mult, damage, min_z, max_z, is_riddled=False):
    """
    Creates distinct bullet/plasma impact craters with raised splash rims.
    Snaps the nearest vertex to the impact center so every shot leaves a crisp,
    guaranteed bowl indentation regardless of grid spacing.
    """
    if not bm.faces:
        return
    if not is_riddled and damage < 0.15:
        return

    bm.normal_update()
    s = 0.001 * scale_mult
    eff_damage = max(0.75, damage) if is_riddled else damage

    candidate_faces = [
        f for f in bm.faces
        if f.calc_center_median().z > min_z + (max_z - min_z) * 0.35
        and f.normal.z > -0.1
        and f.calc_area() > 1e-10
    ]
    if not candidate_faces:
        return

    if is_riddled:
        num_holes = random.randint(5, 9)
    else:
        num_holes = random.randint(2, max(2, int(round(eff_damage * 5))))

    chosen_faces = random.sample(candidate_faces, min(num_holes, len(candidate_faces)))

    for face in chosen_faces:
        impact_pt = face.calc_center_median().copy()
        impact_norm = face.normal.copy()
        if impact_norm.length < 1e-6:
            continue
        impact_norm.normalize()

        caliber = random.uniform(0.45, 1.15) if is_riddled else random.uniform(0.65, 1.15)
        hole_radius = caliber * s * (0.75 + 0.45 * eff_damage)
        rim_radius = hole_radius * 1.55
        crater_depth = hole_radius * random.uniform(0.7, 1.1)
        rim_height = crater_depth * random.uniform(0.35, 0.58)

        closest_v = None
        closest_r = float("inf")
        for v in bm.verts:
            if v.co.z <= min_z + 1e-6:
                continue
            delta = v.co - impact_pt
            if abs(delta.dot(impact_norm)) > hole_radius * 1.4:
                continue
            tangent_vec = delta - impact_norm * delta.dot(impact_norm)
            r = tangent_vec.length
            if r < closest_r:
                closest_r = r
                closest_v = v

        if closest_v is not None and closest_r < hole_radius * 0.85:
            proj = (closest_v.co - impact_pt).dot(impact_norm)
            closest_v.co = impact_pt + impact_norm * proj

        for v in bm.verts:
            if v.co.z <= min_z + 1e-6:
                continue

            delta = v.co - impact_pt
            normal_dist = abs(delta.dot(impact_norm))
            if normal_dist > hole_radius * 1.5:
                continue

            tangent_vec = delta - impact_norm * delta.dot(impact_norm)
            r = tangent_vec.length

            if r < hole_radius:
                t = r / hole_radius
                depth_factor = math.cos(t * math.pi * 0.5) ** 1.2
                v.co -= impact_norm * (crater_depth * depth_factor)
            elif r < rim_radius:
                t = (r - hole_radius) / (rim_radius - hole_radius)
                lip_factor = math.sin(t * math.pi)
                v.co += impact_norm * (rim_height * lip_factor)

def _apply_battle_damage(bm, debris_type, scale_mult, damage):
    """Applies varied procedural battle damage and weathering across Sci-Fi, Fantasy, and Cavern items."""
    if not bm.verts:
        return
    if damage <= 0.01 and debris_type != 'RIDDLED_PLATE':
        return

    s = 0.001 * scale_mult
    xs = [v.co.x for v in bm.verts]
    ys = [v.co.y for v in bm.verts]
    zs = [v.co.z for v in bm.verts]
    min_x, max_x = min(xs), max(xs)
    min_y, max_y = min(ys), max(ys)
    min_z, max_z = min(zs), max(zs)

    span_x = max(max_x - min_x, 1e-5)
    span_y = max(max_y - min_y, 1e-5)
    span_z = max(max_z - min_z, 1e-5)
    cx = (min_x + max_x) * 0.5
    cy = (min_y + max_y) * 0.5
    cz = (min_z + max_z) * 0.5

    damage_modes = random.sample(
        ['BEND', 'TWIST', 'GOUGE', 'CHIP', 'CRUSH', 'JAGGED'],
        k=random.randint(3, 5)
    )

    if damage > 0.01:
        # 1. Parabolic Bend / Warped Plates & Beams
        if 'BEND' in damage_modes and debris_type in {'PANEL', 'RIDDLED_PLATE', 'TORN_HULL', 'IBEAM', 'VENT'}:
            bend_angle = random.uniform(-0.55, 0.55) * damage
            bend_axis = random.choice(['X', 'Y'])
            for v in bm.verts:
                if bend_axis == 'X':
                    t = (v.co.x - cx) / span_x
                    v.co.z += (t * t) * span_x * bend_angle
                else:
                    t = (v.co.y - cy) / span_y
                    v.co.z += (t * t) * span_y * bend_angle

        # 2. Axial Twist / Torque Deformation
        if 'TWIST' in damage_modes and debris_type in {'IBEAM', 'TORN_HULL', 'PANEL', 'PIPE'}:
            twist_rate = random.uniform(-0.85, 0.85) * damage
            for v in bm.verts:
                if v.co.z <= min_z + 1e-6:
                    continue
                t = (v.co.x - cx) / span_x
                ang = t * twist_rate
                ly = v.co.y - cy
                lz = v.co.z - cz
                ca, sa = math.cos(ang), math.sin(ang)
                v.co.y = cy + ly * ca - lz * sa
                v.co.z = max(min_z, cz + ly * sa + lz * ca)

        # 3. Diagonal Blast Gouge / Stone Crack
        if 'GOUGE' in damage_modes and debris_type in {'PANEL', 'TORN_HULL', 'CRATE', 'VENT', 'BARREL', 'FLAGSTONE', 'RUNESTONE'}:
            gouge_ang = random.uniform(0.0, math.pi)
            gx, gy = math.cos(gouge_ang), math.sin(gouge_ang)
            offset = random.uniform(-0.25, 0.25) * min(span_x, span_y)
            gouge_width = random.uniform(0.4, 0.8) * s
            gouge_depth = random.uniform(0.28, 0.6) * s * damage
            for v in bm.verts:
                if v.co.z <= min_z + span_z * 0.35:
                    continue
                dist_line = abs((v.co.x - cx) * (-gy) + (v.co.y - cy) * gx - offset)
                if dist_line < gouge_width:
                    t = 1.0 - (dist_line / gouge_width)
                    v.co.z -= gouge_depth * (t ** 1.4)

        # 4. Asymmetric Crushed / Buckled Ends & Mid-sections on Cylindrical Parts
        if 'CRUSH' in damage_modes and debris_type in {'PIPE', 'BARREL', 'CABLE'}:
            crush_target = random.choice([-1.0, 0.0, 1.0])
            crush_amount = random.uniform(0.28, 0.72) * damage
            crush_angle = random.uniform(0.0, math.pi)
            ca, sa = math.cos(crush_angle), math.sin(crush_angle)
            for v in bm.verts:
                coord_t = ((v.co.z - min_z) / span_z) if debris_type == 'BARREL' else ((v.co.x - min_x) / span_x)
                if crush_target > 0:
                    weight = max(0.0, (coord_t - 0.5) / 0.5)
                elif crush_target < 0:
                    weight = max(0.0, (0.5 - coord_t) / 0.5)
                else:
                    weight = max(0.0, 1.0 - abs(coord_t - 0.5) * 3.2)

                if weight > 0.0:
                    w = (weight ** 1.5) * crush_amount
                    if debris_type == 'BARREL':
                        lx, ly = v.co.x - cx, v.co.y - cy
                        rx = lx * ca - ly * sa
                        ry = (lx * sa + ly * ca) * (1.0 - w)
                        v.co.x = cx + rx * ca + ry * sa
                        v.co.y = cy - rx * sa + ry * ca
                    else:
                        v.co.z = max(min_z, v.co.z * max(0.22, 1.0 - w))
                        v.co.y *= (1.0 + w * 0.4)

        # 5. Multi-Corner Chipping / Shearing on Boxy & Stone Parts
        if 'CHIP' in damage_modes and debris_type in {
            'CRATE', 'PANEL', 'RIDDLED_PLATE', 'HEXNUT', 'VENT', 'TORN_HULL', 'FLAGSTONE', 'RUNESTONE'
        }:
            num_corners = random.randint(1, 2)
            corners = [(min_x, min_y), (max_x, min_y), (max_x, max_y), (min_x, max_y)]
            for corner_x, corner_y in random.sample(corners, num_corners):
                chip_radius = max(span_x, span_y) * random.uniform(0.2, 0.5) * damage
                for v in bm.verts:
                    dist = math.hypot(v.co.x - corner_x, v.co.y - corner_y)
                    if dist < chip_radius:
                        falloff = 1.0 - (dist / chip_radius)
                        v.co.x += (cx - corner_x) * random.uniform(0.35, 0.6) * falloff
                        v.co.y += (cy - corner_y) * random.uniform(0.35, 0.6) * falloff
                        if v.co.z > min_z + span_z * 0.25:
                            v.co.z -= span_z * random.uniform(0.18, 0.55) * falloff

    # 6. Bullet Holes / Plasma Craters on Sci-Fi Armor & Containers
    if debris_type in {'PANEL', 'RIDDLED_PLATE', 'TORN_HULL', 'CRATE', 'VENT', 'BARREL'}:
        _apply_bullet_holes(
            bm,
            scale_mult,
            damage,
            min_z,
            max_z,
            is_riddled=(debris_type == 'RIDDLED_PLATE'),
        )

    # 7. Jagged Fracture / Weathering Jitter
    if damage > 0.01 and ('JAGGED' in damage_modes or debris_type in {'SHRAPNEL', 'TORN_HULL', 'BOULDER', 'FLAGSTONE', 'RUNESTONE'}):
        jitter_amp = (0.38 if debris_type in {'SHRAPNEL', 'TORN_HULL', 'BOULDER'} else 0.14) * s * damage
        for v in bm.verts:
            if v.co.z <= min_z + 1e-6:
                continue
            edge_factor = max(abs(v.co.x - cx) / (span_x * 0.5), abs(v.co.y - cy) / (span_y * 0.5))
            if edge_factor > 0.6 or debris_type in {'SHRAPNEL', 'BOULDER'}:
                v.co.x += random.uniform(-jitter_amp, jitter_amp)
                v.co.y += random.uniform(-jitter_amp, jitter_amp)
                v.co.z += random.uniform(-jitter_amp * 0.65, jitter_amp * 0.65)

def _build_crystal_spike(bm, radius, height, tilt_euler, offset_vec):
    """Creates a single faceted hexagonal quartz crystal spire with a pointed termination."""
    sides = 6
    shaft_h = height * 0.68
    base_ring = []
    shoulder_ring = []
    for k in range(sides):
        ang = (2.0 * math.pi * k) / sides
        r_var = radius * random.uniform(0.88, 1.12)
        px = math.cos(ang) * r_var
        py = math.sin(ang) * r_var
        base_ring.append(bm.verts.new((px, py, 0.0)))
        shoulder_ring.append(bm.verts.new((px * 0.92, py * 0.92, shaft_h)))

    tip_v = bm.verts.new((random.uniform(-0.1, 0.1) * radius, random.uniform(-0.1, 0.1) * radius, height))
    bm.faces.new(list(reversed(base_ring)))
    for k in range(sides):
        kn = (k + 1) % sides
        bm.faces.new((base_ring[k], base_ring[kn], shoulder_ring[kn], shoulder_ring[k]))
        bm.faces.new((shoulder_ring[k], shoulder_ring[kn], tip_v))

    created_verts = base_ring + shoulder_ring + [tip_v]
    bmesh.ops.rotate(bm, cent=(0.0, 0.0, 0.0), matrix=tilt_euler.to_matrix(), verts=created_verts)
    bmesh.ops.translate(bm, vec=offset_vec, verts=created_verts)

def build_debris_bmesh(debris_type, scale_mult, damage=0.65):
    bm = bmesh.new()
    s = 0.001 * scale_mult  # millimeters to meters

    # ==================== SCI-FI WRECKAGE ====================
    if debris_type == 'PANEL':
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
            _subdivide_for_damage(bm, cuts=5)

    elif debris_type == 'RIDDLED_PLATE':
        w = random.uniform(6.0, 9.5) * s
        d = random.uniform(4.5, 8.0) * s
        h = random.uniform(1.0, 1.6) * s
        bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=(w, d, h), verts=bm.verts)
        bmesh.ops.translate(bm, vec=(0.0, 0.0, h * 0.5), verts=bm.verts)
        top_edges = [e for e in bm.edges if all(v.co.z > h * 0.5 for v in e.verts)]
        if top_edges:
            bmesh.ops.bevel(bm, geom=top_edges, offset=min(w, d) * 0.1, segments=1, affect='EDGES')
        _subdivide_for_damage(bm, cuts=6)

    elif debris_type == 'PIPE':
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
            _subdivide_for_damage(bm, cuts=3)

    elif debris_type == 'IBEAM':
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
            _subdivide_for_damage(bm, cuts=3)

    elif debris_type == 'CRATE':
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
            _subdivide_for_damage(bm, cuts=4)

    elif debris_type == 'HEXNUT':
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

    elif debris_type == 'VENT':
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
            _subdivide_for_damage(bm, cuts=3)

    elif debris_type == 'CABLE':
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

    elif debris_type == 'BARREL':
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
            _subdivide_for_damage(bm, cuts=3)
        if random.random() < 0.55:
            bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Euler((0.0, math.pi * 0.5, 0.0)).to_matrix(), verts=bm.verts)
            bmesh.ops.translate(bm, vec=(0.0, 0.0, radius * 0.85), verts=bm.verts)

    elif debris_type == 'TORN_HULL':
        w = random.uniform(5.5, 9.5) * s
        d = random.uniform(4.5, 8.0) * s
        h = random.uniform(0.75, 1.3) * s
        bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=(w, d, h), verts=bm.verts)
        bmesh.ops.translate(bm, vec=(0.0, 0.0, h * 0.5), verts=bm.verts)
        _subdivide_for_damage(bm, cuts=5)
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

    elif debris_type == 'SHRAPNEL':
        bmesh.ops.create_icosphere(bm, subdivisions=2, radius=2.2 * s)
        for v in bm.verts:
            v.co.x *= random.uniform(0.65, 1.65)
            v.co.y *= random.uniform(0.65, 1.65)
            v.co.z *= random.uniform(0.28, 0.72)
        bmesh.ops.translate(bm, vec=(0.0, 0.0, 0.75 * s), verts=bm.verts)

    # ==================== FANTASY DUNGEON ====================
    elif debris_type == 'COBBLESTONE':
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

    elif debris_type == 'PILLAR':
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

    elif debris_type == 'SKULL':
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
        prev_verts = set(bm.verts)
        jaw = bmesh.ops.create_cube(bm, size=1.0)
        j_verts = jaw["verts"]
        bmesh.ops.scale(bm, vec=(1.35 * s, 1.45 * s, 1.1 * s), verts=j_verts)
        bmesh.ops.translate(bm, vec=(0.0, -1.25 * s, 0.85 * s), verts=j_verts)
        jaw_edges = [e for e in bm.edges if e.verts[0] in j_verts and e.verts[1] in j_verts]
        bmesh.ops.bevel(bm, geom=jaw_edges, offset=0.25 * s, segments=1, affect='EDGES')
        left_eye = Vector((-0.65 * s, -1.75 * s, 1.65 * s))
        right_eye = Vector((0.65 * s, -1.75 * s, 1.65 * s))
        nose_pt = Vector((0.0, -1.95 * s, 1.15 * s))
        for v in bm.verts:
            for eye_pt in (left_eye, right_eye):
                d_eye = (v.co - eye_pt).length
                if d_eye < 0.65 * s:
                    v.co.y += (1.0 - d_eye / (0.65 * s)) * 0.55 * s
            d_nose = (v.co - nose_pt).length
            if d_nose < 0.42 * s:
                v.co.y += (1.0 - d_nose / (0.42 * s)) * 0.45 * s
        bmesh.ops.rotate(
            bm, cent=(0.0, 0.0, 0.0),
            matrix=Euler((random.uniform(-0.25, 0.35), random.uniform(-0.35, 0.35), 0.0)).to_matrix(),
            verts=list(bm.verts)
        )

    elif debris_type == 'FLAGSTONE':
        w = random.uniform(5.5, 9.0) * s
        d = random.uniform(4.5, 8.0) * s
        h = random.uniform(0.85, 1.4) * s
        bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=(w, d, h), verts=bm.verts)
        bmesh.ops.translate(bm, vec=(0.0, 0.0, h * 0.48), verts=bm.verts)
        top_edges = [e for e in bm.edges if all(v.co.z > h * 0.5 for v in e.verts)]
        if top_edges:
            bmesh.ops.bevel(bm, geom=top_edges, offset=min(w, d) * 0.1, segments=1, affect='EDGES')
        _subdivide_for_damage(bm, cuts=3)

    # ==================== CAVERNS & CRYSTALS ====================
    elif debris_type == 'CRYSTAL':
        main_r = random.uniform(0.85, 1.35) * s
        main_h = random.uniform(4.8, 7.8) * s
        _build_crystal_spike(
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
            _build_crystal_spike(
                bm,
                radius=main_r * random.uniform(0.45, 0.72),
                height=main_h * random.uniform(0.42, 0.72),
                tilt_euler=Euler((tilt_x, tilt_y, random.uniform(0.0, 6.28))),
                offset_vec=Vector((ox, oy, -0.15 * s)),
            )

    elif debris_type == 'STALAGMITE':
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

    elif debris_type == 'BOULDER':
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

    elif debris_type == 'RUNESTONE':
        w = random.uniform(3.2, 4.6) * s
        d = random.uniform(1.2, 1.9) * s
        h = random.uniform(5.2, 8.0) * s
        bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=(w, d, h), verts=bm.verts)
        bmesh.ops.translate(bm, vec=(0.0, 0.0, h * 0.48), verts=bm.verts)
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=min(w, d) * 0.16, segments=1, affect='EDGES')
        _subdivide_for_damage(bm, cuts=3)
        for v in bm.verts:
            if v.co.z > h * 0.65:
                t = (v.co.z - h * 0.65) / (h * 0.35)
                v.co.x *= max(0.35, 1.0 - t * 0.45)
                v.co.y *= max(0.5, 1.0 - t * 0.25)
            if v.co.y < -d * 0.25 and h * 0.2 < v.co.z < h * 0.72:
                if abs(v.co.x) < 0.28 * s or abs(v.co.z - h * 0.48) < 0.24 * s:
                    v.co.y += 0.32 * s
    # ==================== VEGETATION & WOODLAND ====================
    elif debris_type == 'GRASS_TUFT':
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

    elif debris_type == 'FERN':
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

    elif debris_type in {'MUSHROOM', 'MUSHROOMS'}:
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
            tilt = Euler((random.uniform(-0.22, 0.22), random.uniform(-0.22, 0.22), 0.0)).to_matrix()
            bmesh.ops.rotate(bm, cent=(0.0, 0.0, 0.0), matrix=tilt, verts=cap["verts"])
            bmesh.ops.translate(bm, vec=(ox, oy, stem_h * 0.92), verts=cap["verts"])

    elif debris_type in {'FALLEN_LOG', 'LOG_STUMP'}:
        radius = random.uniform(1.1, 1.65) * s
        length = random.uniform(6.5, 10.5) * s
        log = bmesh.ops.create_cone(
            bm, cap_ends=True, cap_tris=False, segments=16,
            radius1=radius * 1.08, radius2=radius * 0.92, depth=length
        )
        bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Euler((0.0, math.pi * 0.5, 0.0)).to_matrix(), verts=log["verts"])
        bmesh.ops.translate(bm, vec=(0.0, 0.0, radius * 0.82), verts=log["verts"])
        _subdivide_for_damage(bm, cuts=3)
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

    elif debris_type in {'TREE_ROOTS', 'ROOTS'}:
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
                # Arch up near the trunk center, then hug the ground and dip at the tip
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

    elif debris_type == 'SHRUB':
        clump_count = random.randint(4, 6)
        for i in range(clump_count):
            ang = (2.0 * math.pi * i) / clump_count
            dist = random.uniform(0.4, 1.35) * s if i > 0 else 0.0
            c_rad = random.uniform(1.1, 1.75) * s
            clump = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=c_rad)
            for v in clump["verts"]:
                v.co.x *= random.uniform(0.8, 1.25)
                v.co.y *= random.uniform(0.8, 1.25)
                v.co.z *= random.uniform(0.7, 1.1)
            bmesh.ops.translate(
                bm,
                vec=(math.cos(ang) * dist, math.sin(ang) * dist, c_rad * 0.72),
                verts=clump["verts"]
            )

    _apply_battle_damage(bm, debris_type, scale_mult, damage)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    use_smooth = debris_type not in {'CRYSTAL', 'BOULDER', 'SHRAPNEL', 'SHRUB'}
    for f in bm.faces:
        f.smooth = use_smooth
    return bm

# End of file: debris.py
