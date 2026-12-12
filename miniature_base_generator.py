bl_info = {
    "name": "Figure Base Generator",
    "author": "AI Assistant",
    "version": (2, 8),
    "blender": (3, 0, 0),
    "location": "View3D > Sidebar (N) > Base Gen",
    "description": "Generates round or square miniature bases (25mm default width, 3mm default height) with fast direct grid generation up to 400x400 (level 10), live grid/vertex readout, height-matched 90-degree rounded edges or angled chamfers, smoothing, heightmap displacement with UV offset/rotation, dependency-free one-click binary STL export with custom filename suffix, working progress indicator, Clear & Create action, scene clearing, and reset defaults",
    "category": "Add Mesh",
}

import os
import math
import struct
import bpy
import bmesh
from mathutils import Vector
from bpy.props import BoolProperty, EnumProperty, FloatProperty, IntProperty, PointerProperty, StringProperty
from bpy.types import Operator, Panel, PropertyGroup


def update_height_sync_radius(self, context):
    if getattr(self, "_syncing", False):
        return
    self._syncing = True
    try:
        self.round_radius_mm = self.height_mm
    finally:
        self._syncing = False


def get_grid_stats(props):
    divs = int(round(16.0 * math.pow(25.0, (props.resolution - 1) / 9.0)))
    divs = max(16, min(400, divs))
    if props.shape == 'ROUND':
        approx_verts = int(math.pi * 0.25 * (divs + 1) * (divs + 1))
    else:
        approx_verts = (divs + 1) * (divs + 1)
    return divs, approx_verts


class BaseGenProperties(PropertyGroup):
    is_generating: BoolProperty(
        name="Is Generating",
        description="Internal state flag indicating base generation is currently running",
        default=False,
        options={'SKIP_SAVE'},
    )

    generation_status: StringProperty(
        name="Generation Status",
        description="Current generation step description",
        default="",
        options={'SKIP_SAVE'},
    )

    generation_progress: FloatProperty(
        name="Generation Progress",
        description="Progress percentage of the current base build",
        default=0.0,
        min=0.0,
        max=100.0,
        subtype='PERCENTAGE',
        options={'SKIP_SAVE'},
    )

    shape: EnumProperty(
        name="Shape",
        description="Choose the base footprint",
        items=[
            ('ROUND', "Round", "Circular miniature base"),
            ('SQUARE', "Square", "Square miniature base"),
        ],
        default='ROUND',
    )
    
    size_mm: FloatProperty(
        name="Diameter / Width (mm)",
        description="Base diameter or width in millimeters",
        default=25.0,
        min=5.0,
        max=500.0,
    )
    
    height_mm: FloatProperty(
        name="Height (mm)",
        description="Total height of the base in millimeters",
        default=3.0,
        min=1.0,
        max=50.0,
        update=update_height_sync_radius,
    )
    
    edge_style: EnumProperty(
        name="Edge Profile",
        description="Choose between a 90-degree rounded quarter-circle arc or a flat angled chamfer",
        items=[
            ('ROUNDED', "Rounded (90° Arc)", "Smooth 90-degree quarter-circle rounded rim"),
            ('CHAMFER', "Chamfer (Angled)", "Straight beveled rim"),
        ],
        default='ROUNDED',
    )
    
    bevel_mm: FloatProperty(
        name="Chamfer Width (mm)",
        description="Top edge chamfer width in millimeters",
        default=1.0,
        min=0.0,
        max=50.0,
    )
    
    round_radius_mm: FloatProperty(
        name="Edge Radius (mm)",
        description="Radius of the 90-degree quarter-circle rounded edge in millimeters (defaults to match Height)",
        default=3.0,
        min=0.1,
        max=50.0,
    )
    
    round_segments: IntProperty(
        name="Arc Segments",
        description="Number of segments along the 90-degree rounded arc",
        default=16,
        min=4,
        max=64,
    )

    smooth_base: BoolProperty(
        name="Smooth Base",
        description="Apply smooth shading to the rim/top (keeping the bottom edge crisp) and soften heightmap displacement peaks",
        default=True,
    )

    smooth_iterations: IntProperty(
        name="Smooth Strength",
        description="Number of smoothing iterations applied to the displaced top surface (0 = shading only)",
        default=2,
        min=0,
        max=25,
    )
    
    texture_image_path: StringProperty(
        name="Heightmap Image",
        description="Select a grayscale heightmap or texture image (leave blank for a smooth base)",
        default="",
        subtype='FILE_PATH',
    )
    
    texture_strength: FloatProperty(
        name="Texture Depth (mm)",
        description="Displacement height of the image texture",
        default=0.4,
        min=-5.0,
        max=5.0,
    )
    
    texture_repeat: FloatProperty(
        name="Texture Tiling",
        description="Scale factor for the image across the top surface (1.0 = full image, 0.01 = 1% zoomed crop, >1.0 = repeated tiles)",
        default=1.0,
        min=0.01,
        max=20.0,
        precision=3,
    )

    uv_offset_x: FloatProperty(
        name="Offset X",
        description="Horizontal UV shift across the heightmap image",
        default=0.0,
        min=-5.0,
        max=5.0,
        precision=3,
    )

    uv_offset_y: FloatProperty(
        name="Offset Y",
        description="Vertical UV shift across the heightmap image",
        default=0.0,
        min=-5.0,
        max=5.0,
        precision=3,
    )

    uv_rotation_deg: FloatProperty(
        name="Rotation (°)",
        description="Rotate the heightmap texture around the center of the base",
        default=0.0,
        min=-180.0,
        max=180.0,
    )
    
    resolution: IntProperty(
        name="Mesh Detail",
        description="Grid resolution for the top surface (1 = 16x16 up to 10 = 400x400)",
        default=6,
        min=1,
        max=10,
    )

    stl_export_dir: StringProperty(
        name="STL Export Folder",
        description="Folder where one-click STL files will be saved (defaults to Desktop or blend file folder)",
        default="",
        subtype='DIR_PATH',
    )

    stl_export_suffix: StringProperty(
        name="Filename Suffix",
        description="Optional suffix appended to the exported STL filename (e.g., cobble, v1, presupported)",
        default="",
    )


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


def write_evaluated_binary_stl(context, obj, filepath, scale_factor=1000.0):
    """
    Evaluates all modifiers on `obj` via the dependency graph, triangulates via BMesh,
    and writes a standard binary STL file directly—completely independent of Blender's
    internal STL add-on/operator version differences.
    """
    depsgraph = context.evaluated_depsgraph_get()
    eval_obj = obj.evaluated_get(depsgraph)
    eval_mesh = eval_obj.to_mesh()

    bm = bmesh.new()
    try:
        bm.from_mesh(eval_mesh)
        bmesh.ops.transform(bm, matrix=obj.matrix_world, verts=bm.verts)
        bmesh.ops.triangulate(bm, faces=bm.faces)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

        tri_faces = [f for f in bm.faces if len(f.verts) == 3]
        header_bytes = f"Binary STL exported by Figure Base Generator ({obj.name})".encode("ascii", "ignore")[:80]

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
        eval_obj.to_mesh_clear()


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
    best_in = min(range(n_in), key=lambda idx: abs(math.atan2(math.sin(angle_of(inner_loop[idx]) - a0_out), math.cos(angle_of(inner_loop[idx]) - a0_out))))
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


class SCENE_OT_clear_base_scene(Operator):
    """Delete all objects in the scene and purge unused meshes"""
    bl_idname = "scene.clear_base_scene"
    bl_label = "Clear Scene"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        clear_scene_objects()
        return {'FINISHED'}


class SCENE_OT_reset_base_defaults(Operator):
    """Reset all Figure Base Generator properties back to their default values"""
    bl_idname = "scene.reset_base_defaults"
    bl_label = "Reset Defaults"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        props = context.scene.base_gen_props
        for prop_name in props.bl_rna.properties.keys():
            if prop_name not in {"rna_type", "name"}:
                props.property_unset(prop_name)
        return {'FINISHED'}


class EXPORT_OT_base_stl_one_click(Operator):
    """Export the active or selected base as a millimeter-scaled binary STL file with modifiers applied"""
    bl_idname = "export_mesh.base_stl_one_click"
    bl_label = "Export STL"
    bl_options = {'REGISTER'}

    def execute(self, context):
        props = context.scene.base_gen_props
        obj = context.active_object
        if not obj or obj.type != 'MESH':
            mesh_objs = [o for o in context.selected_objects if o.type == 'MESH']
            if not mesh_objs:
                mesh_objs = [o for o in context.scene.objects if o.type == 'MESH']
            if not mesh_objs:
                self.report({'WARNING'}, "No base mesh found to export. Create a base first.")
                return {'CANCELLED'}
            obj = mesh_objs[0]
            context.view_layer.objects.active = obj

        for o in context.selected_objects:
            o.select_set(False)
        obj.select_set(True)

        export_dir = bpy.path.abspath(props.stl_export_dir).strip()
        if not export_dir:
            if bpy.data.filepath:
                export_dir = os.path.dirname(bpy.data.filepath)
            else:
                desktop = os.path.join(os.path.expanduser("~"), "Desktop")
                export_dir = desktop if os.path.isdir(desktop) else os.path.expanduser("~")

        os.makedirs(export_dir, exist_ok=True)
        safe_name = bpy.path.clean_name(obj.name)

        raw_suffix = props.stl_export_suffix.strip()
        if raw_suffix:
            clean_suffix = bpy.path.clean_name(raw_suffix).lstrip("_-")
            if clean_suffix:
                separator = "" if raw_suffix.startswith(("_", "-")) else "_"
                safe_name = f"{safe_name}{separator}{clean_suffix}"

        stl_path = os.path.join(export_dir, f"{safe_name}.stl")

        try:
            write_evaluated_binary_stl(context, obj, stl_path, scale_factor=1000.0)
        except Exception as e:
            self.report({'ERROR'}, f"STL Export failed: {e}")
            return {'CANCELLED'}

        self.report({'INFO'}, f"Exported STL (in mm) to: {stl_path}")
        return {'FINISHED'}


class MESH_OT_generate_figure_base(Operator):
    """Generate a textured figure base using fast direct orthogonal grid generation and live progress indicator"""
    bl_idname = "mesh.generate_figure_base"
    bl_label = "Generate Figure Base"
    bl_options = {'REGISTER', 'UNDO'}

    clear_first: BoolProperty(
        name="Clear Scene First",
        description="Delete existing scene objects before generating the new base",
        default=False,
    )

    _timer = None
    _stage = 0
    _bm = None
    _mesh = None
    _obj = None
    _size = 0.0
    _height = 0.0
    _top_span = 0.0
    _top_ring = None
    _img_path = ""
    _has_valid_image = False
    _grid_divisions = 0

    def _cleanup_modal(self, context):
        props = context.scene.base_gen_props
        props.is_generating = False
        props.generation_status = ""
        props.generation_progress = 0.0
        if self._timer is not None:
            context.window_manager.event_timer_remove(self._timer)
            self._timer = None
        context.window.cursor_set('DEFAULT')
        context.workspace.status_text_set(None)
        if context.area:
            context.area.tag_redraw()

    def _abort_with_cleanup(self, context):
        if self._bm is not None:
            self._bm.free()
            self._bm = None
        if self._obj is not None and self._obj.name in bpy.data.objects:
            bpy.data.objects.remove(self._obj, do_unlink=True)
        if self._mesh is not None and self._mesh.name in bpy.data.meshes:
            bpy.data.meshes.remove(self._mesh)
        self._cleanup_modal(context)

    def invoke(self, context, event):
        props = context.scene.base_gen_props
        if props.is_generating:
            return {'CANCELLED'}

        props.is_generating = True
        props.generation_progress = 10.0
        props.generation_status = "Clearing scene..." if self.clear_first else "Building base rim..."

        context.window.cursor_set('WAIT')
        context.workspace.status_text_set("Generating Figure Base... (Esc to cancel)")

        self._stage = 0
        self._bm = None
        self._mesh = None
        self._obj = None
        self._top_ring = None

        self._timer = context.window_manager.event_timer_add(0.005, window=context.window)
        context.window_manager.modal_handler_add(self)
        if context.area:
            context.area.tag_redraw()
        return {'RUNNING_MODAL'}

    def modal(self, context, event):
        if event.type == 'ESC':
            self._abort_with_cleanup(context)
            self.report({'INFO'}, "Base generation cancelled.")
            return {'CANCELLED'}

        if event.type != 'TIMER':
            return {'PASS_THROUGH'}

        props = context.scene.base_gen_props

        try:
            if self._stage == 0:
                if self.clear_first:
                    clear_scene_objects()
                else:
                    for o in context.selected_objects:
                        o.select_set(False)

                self._size = props.size_mm * 0.001
                self._height = props.height_mm * 0.001
                bevel = props.bevel_mm * 0.001
                round_radius = props.round_radius_mm * 0.001

                self._mesh = bpy.data.meshes.new(name=f"Base_{int(props.size_mm)}mm_{props.shape}")
                self._obj = bpy.data.objects.new(self._mesh.name, self._mesh)
                context.collection.objects.link(self._obj)
                context.view_layer.objects.active = self._obj
                self._obj.select_set(True)

                self._bm = bmesh.new()
                self._img_path = bpy.path.abspath(props.texture_image_path).strip()
                self._has_valid_image = bool(self._img_path and os.path.isfile(self._img_path))
                self._grid_divisions, _ = get_grid_stats(props)

                use_direct_grid = self._has_valid_image
                if props.shape == 'ROUND':
                    circle_segs = max(128, min(360, self._grid_divisions)) if use_direct_grid else 64
                    self._top_span, self._top_ring = build_round_base(
                        bm=self._bm,
                        size=self._size,
                        height=self._height,
                        edge_style=props.edge_style,
                        bevel=bevel,
                        round_radius=round_radius,
                        round_segments=props.round_segments,
                        circle_segments=circle_segs,
                        build_cap=not use_direct_grid,
                    )
                else:
                    self._top_span, self._top_ring = build_square_base(
                        bm=self._bm,
                        size=self._size,
                        height=self._height,
                        edge_style=props.edge_style,
                        bevel=bevel,
                        round_radius=round_radius,
                        round_segments=props.round_segments,
                        build_cap=not use_direct_grid,
                    )

                if use_direct_grid and self._top_span > 0.0005:
                    self._stage = 1
                    props.generation_progress = 40.0
                    props.generation_status = f"Building {self._grid_divisions}×{self._grid_divisions} grid..."
                else:
                    self._stage = 2
                    props.generation_progress = 75.0
                    props.generation_status = "Finalizing base mesh..."

            elif self._stage == 1:
                build_direct_clipped_grid_cap(
                    bm=self._bm,
                    top_ring=self._top_ring,
                    height=self._height,
                    top_span=self._top_span,
                    grid_divisions=self._grid_divisions,
                    is_round=(props.shape == 'ROUND'),
                )
                self._stage = 2
                props.generation_progress = 75.0
                props.generation_status = "Mapping UVs & applying texture..."

            elif self._stage == 2:
                bmesh.ops.recalc_face_normals(self._bm, faces=self._bm.faces)

                if props.smooth_base:
                    for f in self._bm.faces:
                        f.smooth = True
                    for e in self._bm.edges:
                        if all(abs(v.co.z) < 1e-6 for v in e.verts):
                            e.smooth = False
                else:
                    for f in self._bm.faces:
                        f.smooth = False

                uv_layer = self._bm.loops.layers.uv.new("UVMap")
                uv_span = max(0.0005, self._top_span)
                tiling = props.texture_repeat
                rot_rad = math.radians(props.uv_rotation_deg)
                cos_r = math.cos(rot_rad)
                sin_r = math.sin(rot_rad)
                off_x = props.uv_offset_x
                off_y = props.uv_offset_y

                for face in self._bm.faces:
                    for loop in face.loops:
                        co = loop.vert.co
                        nx = co.x / uv_span
                        ny = co.y / uv_span
                        rx = nx * cos_r - ny * sin_r
                        ry = nx * sin_r + ny * cos_r
                        u = (rx * tiling) + 0.5 + off_x
                        v = (ry * tiling) + 0.5 + off_y
                        loop[uv_layer].uv = (u, v)

                self._bm.normal_update()
                self._bm.to_mesh(self._mesh)
                self._bm.free()
                self._bm = None

                if props.smooth_base and hasattr(self._mesh, "use_auto_smooth"):
                    self._mesh.use_auto_smooth = True
                    self._mesh.auto_smooth_angle = math.radians(60.0)

                vgroup = self._obj.vertex_groups.new(name="Top_Surface")
                top_radius_limit = (self._top_span / 2.0) - 0.00005
                top_verts = []
                for v in self._mesh.vertices:
                    if abs(v.co.z - self._height) < 1e-5:
                        if props.shape == 'ROUND':
                            if math.hypot(v.co.x, v.co.y) < top_radius_limit:
                                top_verts.append(v.index)
                        else:
                            if abs(v.co.x) < top_radius_limit and abs(v.co.y) < top_radius_limit:
                                top_verts.append(v.index)
                vgroup.add(top_verts, 1.0, 'REPLACE')

                if self._img_path:
                    if not self._has_valid_image:
                        self.report({'WARNING'}, f"Image file not found: {self._img_path}. Created smooth base.")
                    else:
                        try:
                            img = bpy.data.images.load(self._img_path, check_existing=True)

                            tex_name = f"BaseImgTex_{os.path.basename(self._img_path)}"
                            tex = bpy.data.textures.new(name=tex_name, type='IMAGE')
                            tex.image = img
                            tex.extension = 'REPEAT'
                            tex.repeat_x = 1
                            tex.repeat_y = 1

                            disp = self._obj.modifiers.new(name="Image_Displacement", type='DISPLACE')
                            disp.texture = tex
                            disp.texture_coords = 'UV'
                            disp.uv_layer = "UVMap"
                            disp.vertex_group = "Top_Surface"
                            disp.direction = 'Z'
                            disp.mid_level = 0.5
                            disp.strength = props.texture_strength * 0.001

                            if props.smooth_base and props.smooth_iterations > 0:
                                smooth_mod = self._obj.modifiers.new(name="Surface_Smooth", type='SMOOTH')
                                smooth_mod.factor = 0.5
                                smooth_mod.iterations = props.smooth_iterations
                                smooth_mod.vertex_group = "Top_Surface"
                        except Exception as e:
                            self.report({'ERROR'}, f"Failed to load image: {e}")

                frame_object_in_viewport(context, self._obj, self._size, self._height, padding_factor=1.6)
                self._cleanup_modal(context)
                return {'FINISHED'}

        except Exception as e:
            self._abort_with_cleanup(context)
            self.report({'ERROR'}, f"Base generation failed: {e}")
            return {'CANCELLED'}

        context.workspace.status_text_set(f"{props.generation_status} ({int(props.generation_progress)}%)")
        if context.area:
            context.area.tag_redraw()
        return {'RUNNING_MODAL'}


class VIEW3D_PT_figure_base_panel(Panel):
    """Creates a Panel in the 3D Viewport Sidebar"""
    bl_label = "Figure Base Generator"
    bl_idname = "VIEW3D_PT_figure_base_panel"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = 'Base Gen'

    def draw(self, context):
        layout = self.layout
        props = context.scene.base_gen_props

        main_col = layout.column()
        main_col.enabled = not props.is_generating

        box = main_col.box()
        box.label(text="Dimensions", icon='MESH_CYLINDER')
        box.prop(props, "shape")
        box.prop(props, "size_mm")
        box.prop(props, "height_mm")
        
        box.separator()
        box.prop(props, "edge_style")
        if props.edge_style == 'CHAMFER':
            box.prop(props, "bevel_mm")
        else:
            box.prop(props, "round_radius_mm")
            box.prop(props, "round_segments")

        box.separator()
        box.prop(props, "smooth_base")
        if props.smooth_base:
            box.prop(props, "smooth_iterations")

        box = main_col.box()
        box.label(text="Image Texture", icon='IMAGE_DATA')
        box.prop(props, "texture_image_path", text="")
        box.prop(props, "texture_strength")
        box.prop(props, "texture_repeat")
        row = box.row(align=True)
        row.prop(props, "uv_offset_x")
        row.prop(props, "uv_offset_y")
        box.prop(props, "uv_rotation_deg")

        divs, approx_verts = get_grid_stats(props)
        detail_row = box.row(align=True)
        detail_row.prop(props, "resolution")
        detail_row.label(text=f"{divs}×{divs} (~{approx_verts:,} v)")

        box = main_col.box()
        box.label(text="3D Print Export", icon='EXPORT')
        box.prop(props, "stl_export_dir", text="Folder")
        box.prop(props, "stl_export_suffix", text="Suffix")
        box.operator("export_mesh.base_stl_one_click", icon='FILE_3D', text="Export STL (mm)")

        layout.separator()
        if props.is_generating:
            prog_box = layout.box()
            row = prog_box.row(align=True)
            row.label(text=props.generation_status or "Working...", icon='SORTTIME')
            prog_box.prop(props, "generation_progress", text="", slider=True)
        else:
            row = layout.row(align=True)
            op_create = row.operator("mesh.generate_figure_base", icon='ADD', text="Create Base")
            op_create.clear_first = False
            op_clear_create = row.operator("mesh.generate_figure_base", icon='FILE_REFRESH', text="Clear & Create")
            op_clear_create.clear_first = True

        row = layout.row(align=True)
        row.enabled = not props.is_generating
        row.operator("scene.clear_base_scene", icon='TRASH', text="Clear Scene")
        row.operator("scene.reset_base_defaults", icon='LOOP_BACK', text="Reset Defaults")


classes = (
    BaseGenProperties,
    SCENE_OT_clear_base_scene,
    SCENE_OT_reset_base_defaults,
    EXPORT_OT_base_stl_one_click,
    MESH_OT_generate_figure_base,
    VIEW3D_PT_figure_base_panel,
)


def register():
    for cls in classes:
        bpy.utils.register_class(cls)
    bpy.types.Scene.base_gen_props = PointerProperty(type=BaseGenProperties)


def unregister():
    for cls in reversed(classes):
        bpy.utils.unregister_class(cls)
    del bpy.types.Scene.base_gen_props


if __name__ == "__main__":
    register()
