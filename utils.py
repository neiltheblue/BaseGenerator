import math
import random
import struct
import bpy
import bmesh
from mathutils import Vector

def get_grid_stats(props):
    divs = int(round(16.0 * math.pow(25.0, (props.resolution - 1) / 9.0)))
    divs = max(16, min(400, divs))
    if props.shape == 'ROUND':
        approx_verts = int(math.pi * 0.25 * (divs + 1) * (divs + 1))
    else:
        approx_verts = (divs + 1) * (divs + 1)
    return divs, approx_verts

def apply_blender4_smooth_shading(mesh, smooth_enabled, angle_deg=60.0):
    """
    Handles smooth/sharp shading across Blender 4.0 and 4.1+ seamlessly.
    In Blender 4.1+, Mesh.use_auto_smooth and auto_smooth_angle were removed;
    mixed smooth/sharp shading works natively via sharp edges and face smooth tags.
    """
    if hasattr(mesh, "use_auto_smooth"):
        mesh.use_auto_smooth = smooth_enabled
        if smooth_enabled and hasattr(mesh, "auto_smooth_angle"):
            mesh.auto_smooth_angle = math.radians(angle_deg)
    elif smooth_enabled:
        angle_rad = math.radians(angle_deg)
        bm = bmesh.new()
        try:
            bm.from_mesh(mesh)
            bm.edges.ensure_lookup_table()
            for e in bm.edges:
                if len(e.link_faces) == 2:
                    if e.calc_face_angle(0.0) > angle_rad:
                        e.smooth = False
            bm.normal_update()
            bm.to_mesh(mesh)
        finally:
            bm.free()
    mesh.update()

def clear_scene_objects():
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    for mesh in list(bpy.data.meshes):
        if mesh.users == 0:
            bpy.data.meshes.remove(mesh)

def frame_object_in_viewport(context, obj, size_meters, height_meters, padding_factor=1.6):
    for area in context.screen.areas:
        if area.type == 'VIEW_3D':
            for space in area.spaces:
                if space.type == 'VIEW_3D':
                    space.clip_start = min(space.clip_start, 0.0005)
                    rv3d = space.region_3d
                    if rv3d:
                        rv3d.view_location = obj.location + Vector((0.0, 0.0, height_meters * 0.5))
                        rv3d.view_distance = max(size_meters, height_meters) * padding_factor
                        rv3d.view_perspective = 'PERSP'

def find_target_base(context):
    active = context.active_object
    if active:
        if active.get("is_figure_base"):
            return active
        if active.parent and active.parent.get("is_figure_base"):
            return active.parent
        if active.type == 'MESH' and active.name.startswith("Base_"):
            return active
        if active.parent and active.parent.type == 'MESH' and active.parent.name.startswith("Base_"):
            return active.parent

    for obj in context.selected_objects:
        if obj.get("is_figure_base") or (obj.type == 'MESH' and obj.name.startswith("Base_")):
            return obj
        if obj.parent and (obj.parent.get("is_figure_base") or obj.parent.name.startswith("Base_")):
            return obj.parent

    for obj in context.scene.objects:
        if obj.get("is_figure_base") or (obj.type == 'MESH' and obj.name.startswith("Base_")):
            return obj

    if active and active.type == 'MESH':
        return active
    mesh_objs = [o for o in context.scene.objects if o.type == 'MESH']
    return mesh_objs[0] if mesh_objs else None

def get_base_surface_point(
    context,
    base_obj,
    clearance_ratio=0.0,
    clearance_shape='OVAL',
    clearance_rot_deg=0.0,
):
    depsgraph = context.evaluated_depsgraph_get()
    eval_obj = base_obj.evaluated_get(depsgraph)
    world_mat = base_obj.matrix_world
    inv_world_mat = world_mat.inverted()
    normal_mat = world_mat.to_3x3().inverted().transposed()

    bbox = [world_mat @ Vector(corner) for corner in base_obj.bound_box]
    min_x = min(v.x for v in bbox)
    max_x = max(v.x for v in bbox)
    min_y = min(v.y for v in bbox)
    max_y = max(v.y for v in bbox)
    min_z = min(v.z for v in bbox)
    max_z = max(v.z for v in bbox)

    cx = (min_x + max_x) * 0.5
    cy = (min_y + max_y) * 0.5
    rx = max(0.001, (max_x - min_x) * 0.34)
    ry = max(0.001, (max_y - min_y) * 0.34)
    uniform_r = min(rx, ry)
    is_round = base_obj.get("base_shape", "ROUND") == "ROUND"

    min_ratio = max(0.0, min(1.0, clearance_ratio))
    min_sq = min_ratio * min_ratio

    # True metric 2:1 length-to-width ellipse in world meters
    semi_major = uniform_r * min_ratio
    semi_minor = semi_major * 0.5
    rot_rad = math.radians(clearance_rot_deg)
    cos_r = math.cos(-rot_rad)
    sin_r = math.sin(-rot_rad)

    if clearance_shape != 'OVAL' and min_ratio >= 0.999:
        return Vector((cx + rx * 0.98, cy, max_z)), Vector((0.0, 0.0, 1.0))

    for _ in range(45):
        if is_round:
            angle = random.uniform(0.0, 2.0 * math.pi)
            if clearance_shape == 'OVAL':
                rad = math.sqrt(random.uniform(0.0, 1.0))
            else:
                rad = math.sqrt(random.uniform(min_sq, 1.0))
            nx = math.cos(angle) * rad
            ny = math.sin(angle) * rad
        else:
            nx = random.uniform(-1.0, 1.0)
            ny = random.uniform(-1.0, 1.0)
            if clearance_shape != 'OVAL' and max(abs(nx), abs(ny)) < min_ratio:
                continue

        dx = nx * rx
        dy = ny * ry

        if clearance_shape == 'OVAL' and semi_major > 1e-5:
            # Rotate metric world offset into the oval's local frame
            lx = dx * cos_r - dy * sin_r
            ly = dx * sin_r + dy * cos_r
            if ((lx / semi_major) ** 2 + (ly / semi_minor) ** 2) < 1.0:
                continue

        px = cx + dx
        py = cy + dy

        ray_origin_world = Vector((px, py, max_z + 0.02))
        ray_target_world = Vector((px, py, min_z - 0.02))
        local_origin = inv_world_mat @ ray_origin_world
        local_dir = (inv_world_mat @ ray_target_world) - local_origin

        res = eval_obj.ray_cast(local_origin, local_dir)
        hit, local_loc, local_normal = res[0], res[1], res[2]
        if hit:
            world_loc = world_mat @ local_loc
            world_normal = (normal_mat @ local_normal).normalized()
            if world_loc.z >= min_z - 0.001:
                return world_loc, world_normal

    fallback_offset = max(semi_minor, uniform_r * 0.5) if clearance_shape == 'OVAL' else max(uniform_r * min_ratio, uniform_r * 0.5)
    fallback_y = cy + min(ry * 0.95, fallback_offset)
    return Vector((cx, fallback_y, max_z)), Vector((0.0, 0.0, 1.0))

def write_evaluated_binary_stl(context, base_obj, filepath, scale_factor=1000.0):
    """
    Evaluates all modifiers on `base_obj` and any attached child debris objects via the
    dependency graph, triangulates via BMesh, and writes a single watertight-ready
    binary STL file without modifying the editable scene objects.
    """
    depsgraph = context.evaluated_depsgraph_get()
    export_objs = [base_obj] + [
        child for child in base_obj.children_recursive if child.type == 'MESH'
    ]

    bm = bmesh.new()
    try:
        for obj in export_objs:
            eval_obj = obj.evaluated_get(depsgraph)
            eval_mesh = eval_obj.to_mesh()
            if eval_mesh is None:
                continue
            temp_bm = bmesh.new()
            try:
                temp_bm.from_mesh(eval_mesh)
                bmesh.ops.transform(temp_bm, matrix=obj.matrix_world, verts=temp_bm.verts)
                temp_mesh = bpy.data.meshes.new("_temp_stl_merge")
                try:
                    temp_bm.to_mesh(temp_mesh)
                    bm.from_mesh(temp_mesh)
                finally:
                    bpy.data.meshes.remove(temp_mesh)
            finally:
                temp_bm.free()
                eval_obj.to_mesh_clear()

        bmesh.ops.triangulate(bm, faces=bm.faces)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

        tri_faces = [f for f in bm.faces if len(f.verts) == 3]
        header_bytes = f"Binary STL exported by Figure Base Generator ({base_obj.name})".encode("ascii", "ignore")[:80]

        record_struct = struct.Struct("<12fH")
        buf = bytearray(84 + len(tri_faces) * 50)
        buf[0:len(header_bytes)] = header_bytes
        struct.pack_into("<I", buf, 80, len(tri_faces))

        offset = 84
        for f in tri_faces:
            n = f.normal
            v0 = f.verts[0].co
            v1 = f.verts[1].co
            v2 = f.verts[2].co
            record_struct.pack_into(
                buf,
                offset,
                n.x, n.y, n.z,
                v0.x * scale_factor, v0.y * scale_factor, v0.z * scale_factor,
                v1.x * scale_factor, v1.y * scale_factor, v1.z * scale_factor,
                v2.x * scale_factor, v2.y * scale_factor, v2.z * scale_factor,
                0,
            )
            offset += 50

        with open(filepath, "wb") as out_f:
            out_f.write(buf)
    finally:
        bm.free()

# End of file: utils.py
