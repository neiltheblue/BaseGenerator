import math
import bmesh


def build_direct_clipped_grid_cap(bm, top_ring, height, top_span, grid_divisions, is_round):
    n_ring = len(top_ring)
    if n_ring < 3 or grid_divisions < 2 or top_span <= 1e-6:
        bm.faces.new(top_ring)
        return

    half = top_span * 0.5
    step = top_span / grid_divisions
    r_top = half

    if not is_round:
        verts_grid = [[None] * (grid_divisions + 1) for _ in range(grid_divisions + 1)]
        verts_grid[0][0] = top_ring[0]
        verts_grid[grid_divisions][0] = top_ring[1]
        verts_grid[grid_divisions][grid_divisions] = top_ring[2]
        verts_grid[0][grid_divisions] = top_ring[3]

        for ix in range(grid_divisions + 1):
            x = -half + ix * step
            for iy in range(grid_divisions + 1):
                if verts_grid[ix][iy] is None:
                    y = -half + iy * step
                    verts_grid[ix][iy] = bm.verts.new((x, y, height))

        for ix in range(grid_divisions):
            for iy in range(grid_divisions):
                v00 = verts_grid[ix][iy]
                v10 = verts_grid[ix + 1][iy]
                v11 = verts_grid[ix + 1][iy + 1]
                v01 = verts_grid[ix][iy + 1]
                bm.faces.new((v00, v10, v11, v01))
        return

    margin = min(step * 0.35, r_top * 0.02)
    r_inner = max(0.0, r_top - margin)
    r_inner_sq = r_inner * r_inner

    coords = [-half + i * step for i in range(grid_divisions + 1)]
    verts_grid = [[None] * (grid_divisions + 1) for _ in range(grid_divisions + 1)]

    for ix, x in enumerate(coords):
        x2 = x * x
        if x2 >= r_inner_sq:
            continue
        for iy, y in enumerate(coords):
            if x2 + y * y < r_inner_sq:
                verts_grid[ix][iy] = bm.verts.new((x, y, height))

    has_any_quad = False
    for ix in range(grid_divisions):
        for iy in range(grid_divisions):
            v00 = verts_grid[ix][iy]
            v10 = verts_grid[ix + 1][iy]
            v11 = verts_grid[ix + 1][iy + 1]
            v01 = verts_grid[ix][iy + 1]
            if v00 is not None and v10 is not None and v11 is not None and v01 is not None:
                bm.faces.new((v00, v10, v11, v01))
                has_any_quad = True

    if not has_any_quad:
        bm.faces.new(top_ring)
        return

    boundary_next = {}
    for f in bm.faces:
        if len(f.verts) == 4 and all(abs(v.co.z - height) < 1e-7 for v in f.verts):
            if f.normal.z < 0:
                f.normal_flip()
            fverts = f.verts
            for k in range(4):
                va = fverts[k]
                vb = fverts[(k + 1) % 4]
                edge = bm.edges.get((va, vb))
                if edge is not None and len(edge.link_faces) == 1:
                    boundary_next[va] = vb

    if not boundary_next:
        return

    start_v = next(iter(boundary_next))
    inner_loop = []
    curr = start_v
    visited = set()
    while curr not in visited and curr in boundary_next:
        visited.add(curr)
        inner_loop.append(curr)
        curr = boundary_next[curr]

    if len(inner_loop) < 3:
        return

    def angle_of(v):
        return math.atan2(v.co.y, v.co.x)

    n_out = len(top_ring)
    n_in = len(inner_loop)

    a0_out = angle_of(top_ring[0])
    best_in = min(
        range(n_in),
        key=lambda idx: abs(math.atan2(math.sin(angle_of(inner_loop[idx]) - a0_out), math.cos(angle_of(inner_loop[idx]) - a0_out)))
    )
    inner_loop = inner_loop[best_in:] + inner_loop[:best_in]

    def unwrapped_angles(v_list):
        angs = [angle_of(v_list[0])]
        for idx in range(1, len(v_list)):
            da = angle_of(v_list[idx]) - angle_of(v_list[idx - 1])
            while da <= -math.pi:
                da += 2.0 * math.pi
            while da > math.pi:
                da -= 2.0 * math.pi
            angs.append(angs[-1] + da)
        return angs

    ang_out = unwrapped_angles(top_ring)
    ang_in = unwrapped_angles(inner_loop)
    shift = round((ang_out[0] - ang_in[0]) / (2.0 * math.pi)) * (2.0 * math.pi)
    ang_in = [a + shift for a in ang_in]

    i_out = 0
    i_in = 0
    while i_out < n_out or i_in < n_in:
        v_o0 = top_ring[i_out % n_out]
        v_i0 = inner_loop[i_in % n_in]
        if i_out == n_out:
            v_i1 = inner_loop[(i_in + 1) % n_in]
            if v_o0 != v_i0 and v_i0 != v_i1 and v_o0 != v_i1:
                bm.faces.new((v_o0, v_i1, v_i0))
            i_in += 1
        elif i_in == n_in:
            v_o1 = top_ring[(i_out + 1) % n_out]
            if v_o0 != v_o1 and v_o1 != v_i0 and v_o0 != v_i0:
                bm.faces.new((v_o0, v_o1, v_i0))
            i_out += 1
        else:
            next_out_ang = ang_out[i_out] if i_out < n_out else ang_out[0] + 2.0 * math.pi
            next_in_ang = ang_in[i_in] if i_in < n_in else ang_in[0] + 2.0 * math.pi
            if next_out_ang <= next_in_ang:
                v_o1 = top_ring[(i_out + 1) % n_out]
                if v_o0 != v_o1 and v_o1 != v_i0 and v_o0 != v_i0:
                    bm.faces.new((v_o0, v_o1, v_i0))
                i_out += 1
            else:
                v_i1 = inner_loop[(i_in + 1) % n_in]
                if v_o0 != v_i0 and v_i0 != v_i1 and v_o0 != v_i1:
                    bm.faces.new((v_o0, v_i1, v_i0))
                i_in += 1


def build_round_base(bm, size, height, edge_style, bevel, round_radius, round_segments, circle_segments, build_cap=True):
    r_outer = size / 2.0
    profile = [(0.0, 0.0), (r_outer, 0.0)]

    if edge_style == 'CHAMFER':
        eff_bevel = min(bevel, r_outer * 0.9, height * 0.95)
        r_top = max(0.0002, r_outer - eff_bevel)
        if eff_bevel > 1e-6:
            profile.append((r_top, height))
        else:
            profile.append((r_outer, height))
    else:
        eff_r = min(round_radius, r_outer * 0.9, height)
        r_top = max(0.0002, r_outer - eff_r)
        if eff_r > 1e-6:
            z_arc_start = height - eff_r
            if z_arc_start > 1e-6:
                profile.append((r_outer, z_arc_start))
            cx = r_outer - eff_r
            cz = height - eff_r
            for k in range(1, round_segments + 1):
                theta = (math.pi * 0.5) * (k / round_segments)
                px = cx + eff_r * math.cos(theta)
                pz = cz + eff_r * math.sin(theta)
                profile.append((px, pz))
        else:
            profile.append((r_outer, height))

    rings = []
    for (r, z) in profile:
        if r <= 1e-7:
            v = bm.verts.new((0.0, 0.0, z))
            rings.append([v])
        else:
            ring_verts = []
            for s in range(circle_segments):
                ang = (2.0 * math.pi * s) / circle_segments
                ring_verts.append(bm.verts.new((r * math.cos(ang), r * math.sin(ang), z)))
            rings.append(ring_verts)

    for idx in range(len(rings) - 1):
        r0 = rings[idx]
        r1 = rings[idx + 1]
        if len(r0) == 1 and len(r1) > 1:
            c = r0[0]
            for s in range(circle_segments):
                s_next = (s + 1) % circle_segments
                bm.faces.new((c, r1[s_next], r1[s]))
        elif len(r0) > 1 and len(r1) > 1:
            for s in range(circle_segments):
                s_next = (s + 1) % circle_segments
                bm.faces.new((r0[s], r0[s_next], r1[s_next], r1[s]))

    top_ring = rings[-1]
    if build_cap and len(top_ring) > 2:
        bm.faces.new(top_ring)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return r_top * 2.0, top_ring


def build_square_base(bm, size, height, edge_style, bevel, round_radius, round_segments, build_cap=True):
    half_w = size / 2.0
    profile = [(0.0, 0.0), (half_w, 0.0)]

    if edge_style == 'CHAMFER':
        eff_bevel = min(bevel, half_w * 0.9, height * 0.95)
        top_half = max(0.0002, half_w - eff_bevel)
        if eff_bevel > 1e-6:
            profile.append((top_half, height))
        else:
            profile.append((half_w, height))
    else:
        eff_r = min(round_radius, half_w * 0.9, height)
        top_half = max(0.0002, half_w - eff_r)
        if eff_r > 1e-6:
            z_arc_start = height - eff_r
            if z_arc_start > 1e-6:
                profile.append((half_w, z_arc_start))
            cx = half_w - eff_r
            cz = height - eff_r
            for k in range(1, round_segments + 1):
                theta = (math.pi * 0.5) * (k / round_segments)
                px = cx + eff_r * math.cos(theta)
                pz = cz + eff_r * math.sin(theta)
                profile.append((px, pz))
        else:
            profile.append((half_w, height))

    rings = []
    for (hw, z) in profile:
        if hw <= 1e-7:
            v = bm.verts.new((0.0, 0.0, z))
            rings.append([v])
        else:
            v0 = bm.verts.new((-hw, -hw, z))
            v1 = bm.verts.new((hw, -hw, z))
            v2 = bm.verts.new((hw, hw, z))
            v3 = bm.verts.new((-hw, hw, z))
            rings.append([v0, v1, v2, v3])

    for idx in range(len(rings) - 1):
        r0 = rings[idx]
        r1 = rings[idx + 1]
        if len(r0) == 1 and len(r1) == 4:
            c = r0[0]
            for s in range(4):
                s_next = (s + 1) % 4
                bm.faces.new((c, r1[s_next], r1[s]))
        elif len(r0) == 4 and len(r1) == 4:
            for s in range(4):
                s_next = (s + 1) % 4
                bm.faces.new((r0[s], r0[s_next], r1[s_next], r1[s]))

    top_ring = rings[-1]
    if build_cap and len(top_ring) == 4:
        bm.faces.new(top_ring)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return top_half * 2.0, top_ring
import math
import bmesh


def build_direct_clipped_grid_cap(bm, top_ring, height, top_span, grid_divisions, is_round):
    n_ring = len(top_ring)
    if n_ring < 3 or grid_divisions < 2 or top_span <= 1e-6:
        bm.faces.new(top_ring)
        return

    half = top_span * 0.5
    step = top_span / grid_divisions
    r_top = half

    if not is_round:
        verts_grid = [[None] * (grid_divisions + 1) for _ in range(grid_divisions + 1)]
        verts_grid[0][0] = top_ring[0]
        verts_grid[grid_divisions][0] = top_ring[1]
        verts_grid[grid_divisions][grid_divisions] = top_ring[2]
        verts_grid[0][grid_divisions] = top_ring[3]

        for ix in range(grid_divisions + 1):
            x = -half + ix * step
            for iy in range(grid_divisions + 1):
                if verts_grid[ix][iy] is None:
                    y = -half + iy * step
                    verts_grid[ix][iy] = bm.verts.new((x, y, height))

        for ix in range(grid_divisions):
            for iy in range(grid_divisions):
                v00 = verts_grid[ix][iy]
                v10 = verts_grid[ix + 1][iy]
                v11 = verts_grid[ix + 1][iy + 1]
                v01 = verts_grid[ix][iy + 1]
                bm.faces.new((v00, v10, v11, v01))
        return

    margin = min(step * 0.35, r_top * 0.02)
    r_inner = max(0.0, r_top - margin)
    r_inner_sq = r_inner * r_inner

    coords = [-half + i * step for i in range(grid_divisions + 1)]
    verts_grid = [[None] * (grid_divisions + 1) for _ in range(grid_divisions + 1)]

    for ix, x in enumerate(coords):
        x2 = x * x
        if x2 >= r_inner_sq:
            continue
        for iy, y in enumerate(coords):
            if x2 + y * y < r_inner_sq:
                verts_grid[ix][iy] = bm.verts.new((x, y, height))

    has_any_quad = False
    for ix in range(grid_divisions):
        for iy in range(grid_divisions):
            v00 = verts_grid[ix][iy]
            v10 = verts_grid[ix + 1][iy]
            v11 = verts_grid[ix + 1][iy + 1]
            v01 = verts_grid[ix][iy + 1]
            if v00 is not None and v10 is not None and v11 is not None and v01 is not None:
                bm.faces.new((v00, v10, v11, v01))
                has_any_quad = True

    if not has_any_quad:
        bm.faces.new(top_ring)
        return

    boundary_next = {}
    for f in bm.faces:
        if len(f.verts) == 4 and all(abs(v.co.z - height) < 1e-7 for v in f.verts):
            if f.normal.z < 0:
                f.normal_flip()
            fverts = f.verts
            for k in range(4):
                va = fverts[k]
                vb = fverts[(k + 1) % 4]
                edge = bm.edges.get((va, vb))
                if edge is not None and len(edge.link_faces) == 1:
                    boundary_next[va] = vb

    if not boundary_next:
        return

    start_v = next(iter(boundary_next))
    inner_loop = []
    curr = start_v
    visited = set()
    while curr not in visited and curr in boundary_next:
        visited.add(curr)
        inner_loop.append(curr)
        curr = boundary_next[curr]

    if len(inner_loop) < 3:
        return

    def angle_of(v):
        return math.atan2(v.co.y, v.co.x)

    n_out = len(top_ring)
    n_in = len(inner_loop)

    a0_out = angle_of(top_ring[0])
    best_in = min(
        range(n_in),
        key=lambda idx: abs(math.atan2(math.sin(angle_of(inner_loop[idx]) - a0_out), math.cos(angle_of(inner_loop[idx]) - a0_out)))
    )
    inner_loop = inner_loop[best_in:] + inner_loop[:best_in]

    def unwrapped_angles(v_list):
        angs = [angle_of(v_list[0])]
        for idx in range(1, len(v_list)):
            da = angle_of(v_list[idx]) - angle_of(v_list[idx - 1])
            while da <= -math.pi:
                da += 2.0 * math.pi
            while da > math.pi:
                da -= 2.0 * math.pi
            angs.append(angs[-1] + da)
        return angs

    ang_out = unwrapped_angles(top_ring)
    ang_in = unwrapped_angles(inner_loop)
    shift = round((ang_out[0] - ang_in[0]) / (2.0 * math.pi)) * (2.0 * math.pi)
    ang_in = [a + shift for a in ang_in]

    i_out = 0
    i_in = 0
    while i_out < n_out or i_in < n_in:
        v_o0 = top_ring[i_out % n_out]
        v_i0 = inner_loop[i_in % n_in]
        if i_out == n_out:
            v_i1 = inner_loop[(i_in + 1) % n_in]
            if v_o0 != v_i0 and v_i0 != v_i1 and v_o0 != v_i1:
                bm.faces.new((v_o0, v_i1, v_i0))
            i_in += 1
        elif i_in == n_in:
            v_o1 = top_ring[(i_out + 1) % n_out]
            if v_o0 != v_o1 and v_o1 != v_i0 and v_o0 != v_i0:
                bm.faces.new((v_o0, v_o1, v_i0))
            i_out += 1
        else:
            next_out_ang = ang_out[i_out] if i_out < n_out else ang_out[0] + 2.0 * math.pi
            next_in_ang = ang_in[i_in] if i_in < n_in else ang_in[0] + 2.0 * math.pi
            if next_out_ang <= next_in_ang:
                v_o1 = top_ring[(i_out + 1) % n_out]
                if v_o0 != v_o1 and v_o1 != v_i0 and v_o0 != v_i0:
                    bm.faces.new((v_o0, v_o1, v_i0))
                i_out += 1
            else:
                v_i1 = inner_loop[(i_in + 1) % n_in]
                if v_o0 != v_i0 and v_i0 != v_i1 and v_o0 != v_i1:
                    bm.faces.new((v_o0, v_i1, v_i0))
                i_in += 1


def build_round_base(bm, size, height, edge_style, bevel, round_radius, round_segments, circle_segments, build_cap=True):
    r_outer = size / 2.0
    profile = [(0.0, 0.0), (r_outer, 0.0)]

    if edge_style == 'CHAMFER':
        eff_bevel = min(bevel, r_outer * 0.9, height * 0.95)
        r_top = max(0.0002, r_outer - eff_bevel)
        if eff_bevel > 1e-6:
            profile.append((r_top, height))
        else:
            profile.append((r_outer, height))
    else:
        eff_r = min(round_radius, r_outer * 0.9, height)
        r_top = max(0.0002, r_outer - eff_r)
        if eff_r > 1e-6:
            z_arc_start = height - eff_r
            if z_arc_start > 1e-6:
                profile.append((r_outer, z_arc_start))
            cx = r_outer - eff_r
            cz = height - eff_r
            for k in range(1, round_segments + 1):
                theta = (math.pi * 0.5) * (k / round_segments)
                px = cx + eff_r * math.cos(theta)
                pz = cz + eff_r * math.sin(theta)
                profile.append((px, pz))
        else:
            profile.append((r_outer, height))

    rings = []
    for (r, z) in profile:
        if r <= 1e-7:
            v = bm.verts.new((0.0, 0.0, z))
            rings.append([v])
        else:
            ring_verts = []
            for s in range(circle_segments):
                ang = (2.0 * math.pi * s) / circle_segments
                ring_verts.append(bm.verts.new((r * math.cos(ang), r * math.sin(ang), z)))
            rings.append(ring_verts)

    for idx in range(len(rings) - 1):
        r0 = rings[idx]
        r1 = rings[idx + 1]
        if len(r0) == 1 and len(r1) > 1:
            c = r0[0]
            for s in range(circle_segments):
                s_next = (s + 1) % circle_segments
                bm.faces.new((c, r1[s_next], r1[s]))
        elif len(r0) > 1 and len(r1) > 1:
            for s in range(circle_segments):
                s_next = (s + 1) % circle_segments
                bm.faces.new((r0[s], r0[s_next], r1[s_next], r1[s]))

    top_ring = rings[-1]
    if build_cap and len(top_ring) > 2:
        bm.faces.new(top_ring)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return r_top * 2.0, top_ring


def build_square_base(bm, size, height, edge_style, bevel, round_radius, round_segments, build_cap=True):
    half_w = size / 2.0
    profile = [(0.0, 0.0), (half_w, 0.0)]

    if edge_style == 'CHAMFER':
        eff_bevel = min(bevel, half_w * 0.9, height * 0.95)
        top_half = max(0.0002, half_w - eff_bevel)
        if eff_bevel > 1e-6:
            profile.append((top_half, height))
        else:
            profile.append((half_w, height))
    else:
        eff_r = min(round_radius, half_w * 0.9, height)
        top_half = max(0.0002, half_w - eff_r)
        if eff_r > 1e-6:
            z_arc_start = height - eff_r
            if z_arc_start > 1e-6:
                profile.append((half_w, z_arc_start))
            cx = half_w - eff_r
            cz = height - eff_r
            for k in range(1, round_segments + 1):
                theta = (math.pi * 0.5) * (k / round_segments)
                px = cx + eff_r * math.cos(theta)
                pz = cz + eff_r * math.sin(theta)
                profile.append((px, pz))
        else:
            profile.append((half_w, height))

    rings = []
    for (hw, z) in profile:
        if hw <= 1e-7:
            v = bm.verts.new((0.0, 0.0, z))
            rings.append([v])
        else:
            v0 = bm.verts.new((-hw, -hw, z))
            v1 = bm.verts.new((hw, -hw, z))
            v2 = bm.verts.new((hw, hw, z))
            v3 = bm.verts.new((-hw, hw, z))
            rings.append([v0, v1, v2, v3])

    for idx in range(len(rings) - 1):
        r0 = rings[idx]
        r1 = rings[idx + 1]
        if len(r0) == 1 and len(r1) == 4:
            c = r0[0]
            for s in range(4):
                s_next = (s + 1) % 4
                bm.faces.new((c, r1[s_next], r1[s]))
        elif len(r0) == 4 and len(r1) == 4:
            for s in range(4):
                s_next = (s + 1) % 4
                bm.faces.new((r0[s], r0[s_next], r1[s_next], r1[s]))

    top_ring = rings[-1]
    if build_cap and len(top_ring) == 4:
        bm.faces.new(top_ring)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return top_half * 2.0, top_ring

