import math
import random
import bmesh
from mathutils import Euler


def subdivide_for_damage(bm, cuts=3):
    """Subdivides edges so bullet craters, twisting, gouges, and tears deform cleanly."""
    if cuts <= 0 or not bm.edges:
        return
    bmesh.ops.subdivide_edges(
        bm,
        edges=list(bm.edges),
        cuts=cuts,
        use_grid_fill=True,
    )


def apply_bullet_holes(bm, scale_mult, damage, min_z, max_z, is_riddled=False):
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


def apply_battle_damage(bm, debris_type, scale_mult, damage):
    """Applies varied procedural battle damage and weathering across all theme items."""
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

    if debris_type in {'PANEL', 'RIDDLED_PLATE', 'TORN_HULL', 'CRATE', 'VENT', 'BARREL'}:
        apply_bullet_holes(
            bm,
            scale_mult,
            damage,
            min_z,
            max_z,
            is_riddled=(debris_type == 'RIDDLED_PLATE'),
        )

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


def build_crystal_spike(bm, radius, height, tilt_euler, offset_vec):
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


def build_single_bone(bm, length, radius, offset_vec, rot_euler):
    """Builds a single stylized bone with a shaft and rounded condyle knobs at both ends."""
    shaft = bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=10,
        radius1=radius * 0.68, radius2=radius * 0.68, depth=length
    )
    bmesh.ops.rotate(bm, cent=(0.0, 0.0, 0.0), matrix=Euler((0.0, math.pi * 0.5, 0.0)).to_matrix(), verts=shaft["verts"])
    created = list(shaft["verts"])
    for end_x in (-length * 0.48, length * 0.48):
        for knob_y in (-radius * 0.45, radius * 0.45):
            knob = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=radius * 0.82)
            bmesh.ops.translate(bm, vec=(end_x, knob_y, 0.0), verts=knob["verts"])
            created.extend(knob["verts"])
    bmesh.ops.rotate(bm, cent=(0.0, 0.0, 0.0), matrix=rot_euler.to_matrix(), verts=created)
    bmesh.ops.translate(bm, vec=offset_vec, verts=created)

# End of file: themes/common.py
