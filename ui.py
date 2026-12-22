from bpy.types import Panel
from .utils import get_grid_stats
from .viewport_overlay import mark_base_panel_drawn

class VIEW3D_PT_figure_base_panel(Panel):
    """Creates a Panel in the 3D Viewport Sidebar"""
    bl_label = "Figure Base Generator"
    bl_idname = "VIEW3D_PT_figure_base_panel"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = 'Base Gen'

    def draw(self, context):
        mark_base_panel_drawn(context)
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
        box.prop(props, "stamp_dimensions")
        if props.stamp_dimensions:
            box.prop(props, "stamp_depth_mm")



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

        box.separator()
        smooth_col = box.column(align=True)
        smooth_col.enabled = bool(props.texture_image_path.strip())
        smooth_col.prop(props, "smooth_heightmap")
        if props.smooth_heightmap:
            smooth_col.prop(props, "smooth_iterations")

        box = main_col.box()
        box.label(text="Terrain & Debris Scatter", icon='MOD_EXPLODE')
        col = box.column(align=True)
        col.prop(props, "debris_theme", text="")
        col.prop(props, "debris_type", text="")

        col = box.column(align=True)
        col.prop(props, "debris_scale")
        col.prop(props, "debris_damage", slider=True)

        box.separator()
        clear_header = box.row(align=True)
        clear_header.prop(props, "clearance_shape", text="")
        eye_icon = 'HIDE_OFF' if props.show_clearance_ring else 'HIDE_ON'
        clear_header.prop(props, "show_clearance_ring", text="", icon=eye_icon, toggle=True)

        clear_col = box.column(align=True)
        clear_col.prop(props, "debris_center_clearance", slider=True)
        if props.clearance_shape == 'OVAL':
            clear_col.prop(props, "debris_clearance_rot")

        row = box.row(align=True)
        row.operator("mesh.add_scifi_debris", text="Add Single", icon='ADD')
        row.operator("mesh.clear_scifi_debris", text="Clear All", icon='X')

        box.separator()
        col = box.column(align=True)
        col.prop(props, "debris_scatter_count")
        col.operator("mesh.scatter_scifi_debris", text="Scatter Multiple", icon='MOD_PARTICLES')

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

# End of file: ui.py
