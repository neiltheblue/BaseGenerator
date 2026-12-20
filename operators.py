import os
import math
import random
import bpy
import bmesh
from mathutils import Vector, Euler
from bpy.props import BoolProperty
from bpy.types import Operator

from .utils import (
    get_grid_stats,
    apply_blender4_smooth_shading,
    clear_scene_objects,
    frame_object_in_viewport,
    find_target_base,
    get_base_surface_point,
    write_evaluated_binary_stl,
)
from .geometry import (
    build_direct_clipped_grid_cap,
    build_round_base,
    build_square_base,
)
from .debris import build_debris_bmesh

THEME_POOLS = {
    'SCIFI': (
        'PANEL',
        'RIDDLED_PLATE',
        'TORN_HULL',
        'VENT',
        'PIPE',
        'CABLE',
        'IBEAM',
        'BARREL',
        'CRATE',
        'HEXNUT',
        'SHRAPNEL',
    ),
    'FANTASY': (
        'COBBLESTONE',
        'PILLAR',
        'SKULL',
        'FLAGSTONE',
    ),
    'CAVERN': (
        'CRYSTAL',
        'STALAGMITE',
        'BOULDER',
        'RUNESTONE',
    ),
    'VEGETATION': ('GRASS_TUFT', 'FERN', 'MUSHROOMS', 'LOG_STUMP', 'ROOTS', 'SHRUB'),
}

ALL_DEBRIS_TYPES = (
    THEME_POOLS['SCIFI'] + THEME_POOLS['FANTASY'] + THEME_POOLS['CAVERN'] + THEME_POOLS['VEGETATION'] + THEME_POOLS['VEGETATION']
)

DEBRIS_LABEL_MAP = {
    'PANEL': "TechPanel",
    'RIDDLED_PLATE': "RiddledPlate",
    'TORN_HULL': "TornHull",
    'VENT': "VentGrate",
    'PIPE': "Pipe",
    'CABLE': "Cable",
    'IBEAM': "IBeam",
    'BARREL': "Barrel",
    'CRATE': "Crate",
    'HEXNUT': "HexNut",
    'SHRAPNEL': "Shrapnel",
    'COBBLESTONE': "Cobblestone",
    'PILLAR': "RuinedPillar",
    'SKULL': "Skull",
    'FLAGSTONE': "Flagstone",
    'CRYSTAL': "CrystalCluster",
    'STALAGMITE': "Stalagmite",
    'BOULDER': "Boulder",
    'RUNESTONE': "Runestone",
    'GRASS_TUFT': "GrassTuft",
    'FERN': "Fern",
    'MUSHROOMS': "MushroomCluster",
    'LOG_STUMP': "FallenLog",
    'ROOTS': "TreeRoots",
    'SHRUB': "Shrub",
    'GRASS_TUFT': "GrassTuft",
    'FERN': "Fern",
    'MUSHROOMS': "MushroomCluster",
    'LOG_STUMP': "FallenLog",
    'SHRUB': "Shrub",
}

def _get_theme_pool(theme):
    if theme in THEME_POOLS:
        return THEME_POOLS[theme]
    return ALL_DEBRIS_TYPES

def _clip_debris_to_base_bottom(debris_obj, base_obj, use_smooth=True):
    """
    Slices off any geometry of `debris_obj` that protrudes below the bottom plane
    of `base_obj` (z = 0 in base local coordinates) and caps the cut face flush
    so the model remains flat on the print bed and manifold for STL export.
    """
    mesh = debris_obj.data
    if mesh is None or len(mesh.vertices) == 0:
        return

    base_inv = base_obj.matrix_world.inverted()
    to_base_local = base_inv @ debris_obj.matrix_world
    to_debris_local = to_base_local.inverted()

    bm = bmesh.new()
    try:
        bm.from_mesh(mesh)
        if not bm.verts:
            return

        bmesh.ops.transform(bm, matrix=to_base_local, verts=bm.verts)

        min_z = min(v.co.z for v in bm.verts)
        max_z = max(v.co.z for v in bm.verts)

        if max_z <= 1e-6:
            bmesh.ops.translate(bm, vec=(0.0, 0.0, -min_z), verts=bm.verts)
        elif min_z < -1e-6:
            geom = list(bm.verts) + list(bm.edges) + list(bm.faces)
            res = bmesh.ops.bisect_plane(
                bm,
                geom=geom,
                dist=1e-6,
                plane_co=(0.0, 0.0, 0.0),
                plane_no=(0.0, 0.0, 1.0),
                use_snap_center=False,
                clear_outer=False,
                clear_inner=True,
            )
            cut_edges = [ele for ele in res.get("geom_cut", []) if isinstance(ele, bmesh.types.BMEdge)]
            if cut_edges:
                bmesh.ops.holes_fill(bm, edges=cut_edges, sides=0)

            for v in bm.verts:
                if v.co.z < 0.0:
                    v.co.z = 0.0

        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        for f in bm.faces:
            if all(abs(v.co.z) < 1e-6 for v in f.verts):
                f.smooth = False
            else:
                f.smooth = use_smooth

        bmesh.ops.transform(bm, matrix=to_debris_local, verts=bm.verts)
        bm.normal_update()
        bm.to_mesh(mesh)
    finally:
        bm.free()

    apply_blender4_smooth_shading(mesh, use_smooth, angle_deg=45.0)

def _spawn_single_debris_piece(
    context,
    base_obj,
    debris_type,
    scale_mult,
    damage,
    existing_locs=None,
    min_spacing=0.0,
    clearance_ratio=0.0,
    clearance_shape='OVAL',
    clearance_rot_deg=0.0,
    theme='SCIFI',
):
    if debris_type == 'RANDOM':
        debris_type = random.choice(_get_theme_pool(theme))

    loc, normal = get_base_surface_point(
        context,
        base_obj,
        clearance_ratio=clearance_ratio,
        clearance_shape=clearance_shape,
        clearance_rot_deg=clearance_rot_deg,
    )
    if existing_locs and min_spacing > 0.0:
        for _ in range(20):
            if all((loc - prev).length >= min_spacing for prev in existing_locs):
                break
            loc, normal = get_base_surface_point(
                context,
                base_obj,
                clearance_ratio=clearance_ratio,
                clearance_shape=clearance_shape,
                clearance_rot_deg=clearance_rot_deg,
            )

    bm = build_debris_bmesh(debris_type, scale_mult, damage)
    base_label = f"Debris_{DEBRIS_LABEL_MAP.get(debris_type, 'Item')}"
    mesh = bpy.data.meshes.new(name=base_label)
    bm.to_mesh(mesh)
    bm.free()

    use_smooth = debris_type not in {'CRYSTAL', 'BOULDER', 'SHRAPNEL', 'SHRUB'}

    debris_obj = bpy.data.objects.new(base_label, mesh)
    debris_obj["is_scifi_debris"] = True
    if base_obj.users_collection:
        base_obj.users_collection[0].objects.link(debris_obj)
    else:
        context.collection.objects.link(debris_obj)

    debris_obj.parent = base_obj
    debris_obj.matrix_parent_inverse = base_obj.matrix_world.inverted()

    up_vec = Vector((0.0, 0.0, 1.0))
    align_normal = normal.normalized()
    if debris_type in {'GRASS_TUFT', 'MUSHROOMS', 'MUSHROOM', 'FERN', 'SHRUB'}:
        # Limit maximum lean to 45 degrees from vertical so plants never lay flat on their side
        max_tilt = math.radians(45.0)
        angle_from_up = up_vec.angle(align_normal)
        if angle_from_up > max_tilt:
            align_normal = up_vec.slerp(align_normal, max_tilt / angle_from_up).normalized()
        # Add a gentle natural sway up to ~18 degrees
        sway_quat = Euler((random.uniform(-0.22, 0.22), random.uniform(-0.22, 0.22), 0.0), 'XYZ').to_quaternion()
        align_normal = (sway_quat @ align_normal).normalized()
        angle_after_sway = up_vec.angle(align_normal)
        if angle_after_sway > max_tilt:
            align_normal = up_vec.slerp(align_normal, max_tilt / angle_after_sway).normalized()

    debris_obj.location = loc - (align_normal * 0.00008)
    rot_quat = up_vec.rotation_difference(align_normal)
    yaw_quat = Euler((0.0, 0.0, random.uniform(0.0, 2.0 * math.pi)), 'XYZ').to_quaternion()
    debris_obj.rotation_mode = 'XYZ'
    debris_obj.rotation_euler = (rot_quat @ yaw_quat).to_euler('XYZ')

    context.view_layer.update()
    _clip_debris_to_base_bottom(debris_obj, base_obj, use_smooth=use_smooth)

    return debris_obj, loc

def _create_bottom_dimension_stamp(context, base_obj, props):
    """
    Creates a recessed (inward-extruded) 3D text mesh on the underside (z = 0)
    of `base_obj` displaying its millimeter dimensions (e.g. Ø35x4mm or 35x35x4mm).
    Because it recesses upward into the base (+Z), the bottom remains 100% flat
    for 3D printing while being included automatically in binary STL exports.
    """
    if not getattr(props, "stamp_dimensions", False):
        return None

    size_str = f"{props.size_mm:g}"
    height_str = f"{props.height_mm:g}"
    if props.shape == 'ROUND':
        label_text = f"Ø{size_str}×{height_str}mm"
    else:
        label_text = f"{size_str}×{size_str}×{height_str}mm"

    recess_depth = min(props.stamp_depth_mm * 0.001, (props.height_mm * 0.001) * 0.45)
    if recess_depth <= 0.00005:
        return None

    font_curve = bpy.data.curves.new(name="BaseDimTextCurve", type='FONT')
    font_curve.body = label_text
    font_curve.align_x = 'CENTER'
    font_curve.align_y = 'CENTER'
    font_curve.extrude = recess_depth * 0.5
    font_curve.bevel_depth = 0.0
    font_curve.resolution_u = 4

    # Scale text width to fit comfortably inside ~58% of the base footprint
    target_width = (props.size_mm * 0.001) * 0.58
    font_curve.size = 0.004

    temp_font_obj = bpy.data.objects.new("BaseDimTextTemp", font_curve)
    context.collection.objects.link(temp_font_obj)
    context.view_layer.update()

    raw_width = max(temp_font_obj.dimensions.x, 1e-5)
    scale_ratio = target_width / raw_width
    # Cap text height so short strings (like Ø10x4mm) don't grow oversized
    max_text_size = (props.size_mm * 0.001) * 0.22
    font_curve.size = min(font_curve.size * scale_ratio, max_text_size)
    context.view_layer.update()

    depsgraph = context.evaluated_depsgraph_get()
    eval_font = temp_font_obj.evaluated_get(depsgraph)
    mesh = bpy.data.meshes.new_from_object(eval_font)
    mesh.name = f"DimStamp_{size_str}x{height_str}mm"

    bpy.data.objects.remove(temp_font_obj, do_unlink=True)
    bpy.data.curves.remove(font_curve)

    bm = bmesh.new()
    try:
        bm.from_mesh(mesh)
        if not bm.verts:
            bm.free()
            bpy.data.meshes.remove(mesh)
            return None

        # Mirror X so text reads left-to-right when viewing the underside of the base
        for v in bm.verts:
            v.co.x = -v.co.x

        zs = [v.co.z for v in bm.verts]
        min_z, max_z = min(zs), max(zs)
        cur_h = max(max_z - min_z, 1e-6)
        z_scale = recess_depth / cur_h
        for v in bm.verts:
            v.co.z = (v.co.z - min_z) * z_scale

        # Flip face normals inward so the recessed cavity renders & slices cleanly
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
        for f in bm.faces:
            f.smooth = False

        bm.normal_update()
        bm.to_mesh(mesh)
    finally:
        bm.free()

    stamp_obj = bpy.data.objects.new(mesh.name, mesh)
    stamp_obj["is_base_dim_stamp"] = True
    if base_obj.users_collection:
        base_obj.users_collection[0].objects.link(stamp_obj)
    else:
        context.collection.objects.link(stamp_obj)

    stamp_obj.parent = base_obj
    stamp_obj.matrix_parent_inverse = base_obj.matrix_world.inverted()
    stamp_obj.location = Vector((0.0, 0.0, -0.00001))
    return stamp_obj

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

class MESH_OT_add_scifi_debris(Operator):
    """Add an individual, rearrangeable terrain or debris piece onto the active base"""
    bl_idname = "mesh.add_scifi_debris"
    bl_label = "Add Terrain / Debris"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        props = context.scene.base_gen_props
        base_obj = find_target_base(context)
        if base_obj is None:
            self.report({'WARNING'}, "No base mesh found. Create a base first.")
            return {'CANCELLED'}

        existing_locs = [
            child.location.copy()
            for child in base_obj.children_recursive
            if child.get("is_scifi_debris") or child.name.startswith("Debris_")
        ]
        min_spacing = 0.0035 * props.debris_scale

        debris_obj, _ = _spawn_single_debris_piece(
            context=context,
            base_obj=base_obj,
            debris_type=props.debris_type,
            scale_mult=props.debris_scale,
            damage=props.debris_damage,
            existing_locs=existing_locs,
            min_spacing=min_spacing,
            clearance_ratio=props.debris_center_clearance / 100.0,
            clearance_shape=props.clearance_shape,
            clearance_rot_deg=props.debris_clearance_rot,
            theme=props.debris_theme,
        )

        for o in context.selected_objects:
            o.select_set(False)
        debris_obj.select_set(True)
        context.view_layer.objects.active = debris_obj

        self.report({'INFO'}, f"Added {debris_obj.name} (ready to move/rotate)")
        return {'FINISHED'}

class MESH_OT_scatter_scifi_debris(Operator):
    """Populate the active base with multiple spaced-out terrain or debris pieces in one click"""
    bl_idname = "mesh.scatter_scifi_debris"
    bl_label = "Scatter Multiple"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        props = context.scene.base_gen_props
        base_obj = find_target_base(context)
        if base_obj is None:
            self.report({'WARNING'}, "No base mesh found. Create a base first.")
            return {'CANCELLED'}

        existing_locs = [
            child.location.copy()
            for child in base_obj.children_recursive
            if child.get("is_scifi_debris") or child.name.startswith("Debris_")
        ]
        min_spacing = 0.0045 * props.debris_scale
        clearance_ratio = props.debris_center_clearance / 100.0

        count = props.debris_scatter_count
        pool = list(_get_theme_pool(props.debris_theme))
        random.shuffle(pool)

        spawned = []
        for i in range(count):
            if props.debris_type == 'RANDOM':
                chosen_type = pool[i % len(pool)]
                if (i + 1) % len(pool) == 0:
                    random.shuffle(pool)
            else:
                chosen_type = props.debris_type

            varied_scale = props.debris_scale * random.uniform(0.85, 1.15)
            debris_obj, loc = _spawn_single_debris_piece(
                context=context,
                base_obj=base_obj,
                debris_type=chosen_type,
                scale_mult=varied_scale,
                damage=props.debris_damage,
                existing_locs=existing_locs,
                min_spacing=min_spacing,
                clearance_ratio=clearance_ratio,
                clearance_shape=props.clearance_shape,
                clearance_rot_deg=props.debris_clearance_rot,
                theme=props.debris_theme,
            )
            existing_locs.append(loc)
            spawned.append(debris_obj)

        for o in context.selected_objects:
            o.select_set(False)
        for obj in spawned:
            obj.select_set(True)
        if spawned:
            context.view_layer.objects.active = spawned[-1]

        self.report({'INFO'}, f"Scattered {len(spawned)} items onto {base_obj.name}")
        return {'FINISHED'}

class MESH_OT_clear_scifi_debris(Operator):
    """Remove all terrain/debris objects attached to the current base"""
    bl_idname = "mesh.clear_scifi_debris"
    bl_label = "Clear Debris"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        base_obj = find_target_base(context)
        if base_obj is None:
            return {'CANCELLED'}

        removed = 0
        for child in list(base_obj.children_recursive):
            if child.get("is_scifi_debris") or child.name.startswith("Debris_"):
                mesh_data = child.data if child.type == 'MESH' else None
                bpy.data.objects.remove(child, do_unlink=True)
                if mesh_data and mesh_data.users == 0:
                    bpy.data.meshes.remove(mesh_data)
                removed += 1

        context.view_layer.objects.active = base_obj
        base_obj.select_set(True)
        self.report({'INFO'}, f"Removed {removed} item(s)")
        return {'FINISHED'}

class EXPORT_OT_base_stl_one_click(Operator):
    """Export the active base (and all its attached terrain/debris) as a millimeter-scaled binary STL file"""
    bl_idname = "export_mesh.base_stl_one_click"
    bl_label = "Export STL"
    bl_options = {'REGISTER'}

    def execute(self, context):
        props = context.scene.base_gen_props
        obj = find_target_base(context)
        if not obj or obj.type != 'MESH':
            self.report({'WARNING'}, "No base mesh found to export. Create a base first.")
            return {'CANCELLED'}

        for o in context.selected_objects:
            o.select_set(False)
        obj.select_set(True)
        context.view_layer.objects.active = obj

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

                size_label = f"{props.size_mm:g}"
                height_label = f"{props.height_mm:g}"
                base_name = f"Base_{size_label}mm_H{height_label}mm_{props.shape}"
                self._mesh = bpy.data.meshes.new(name=base_name)
                self._obj = bpy.data.objects.new(self._mesh.name, self._mesh)
                self._obj["is_figure_base"] = True
                self._obj["base_shape"] = props.shape
                context.collection.objects.link(self._obj)
                context.view_layer.objects.active = self._obj
                self._obj.select_set(True)

                self._bm = bmesh.new()
                self._img_path = bpy.path.abspath(props.texture_image_path).strip()
                self._has_valid_image = bool(self._img_path and os.path.isfile(self._img_path))
                self._grid_divisions, _ = get_grid_stats(props)

                use_direct_grid = self._has_valid_image
                if props.shape == 'ROUND':
                    circle_segs = max(128, min(360, self._grid_divisions))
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

                for f in self._bm.faces:
                    f.smooth = True
                for e in self._bm.edges:
                    if all(abs(v.co.z) < 1e-6 for v in e.verts):
                        e.smooth = False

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

                apply_blender4_smooth_shading(self._mesh, True, angle_deg=60.0)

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

                            if props.smooth_heightmap and props.smooth_iterations > 0:
                                smooth_mod = self._obj.modifiers.new(name="Surface_Smooth", type='SMOOTH')
                                smooth_mod.factor = 0.5
                                smooth_mod.iterations = props.smooth_iterations
                                smooth_mod.vertex_group = "Top_Surface"
                        except Exception as e:
                            self.report({'ERROR'}, f"Failed to load image: {e}")

                _create_bottom_dimension_stamp(context, self._obj, props)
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

# End of file: operators.py
