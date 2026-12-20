bl_info = {
    "name": "Figure Base Generator",
    "author": "AI Assistant",
    "version": (4, 8),
    "blender": (4, 0, 0),
    "location": "View3D > Sidebar (N) > Base Gen",
    "description": "Blender 4.0+ compatible miniature base generator with fast direct grid generation up to 400x400, height-matched rounded/chamfered rims, recessed underside dimension stamps, heightmap displacement, modular multi-theme scatter (Sci-Fi, Fantasy, Caverns, Vegetation, Bones, Tools & Weapons), rotatable 2:1 stance clearance preview, and millimeter binary STL export",
    "category": "Add Mesh",
}

if "bpy" in locals():
    import importlib
    from . import properties, utils, geometry, themes, operators, viewport_overlay, ui
    from .themes import common, scifi, fantasy, cavern, vegetation, bones, weapons_tools, war_debris, magical
    importlib.reload(properties)
    importlib.reload(utils)
    importlib.reload(geometry)
    importlib.reload(common)
    importlib.reload(scifi)
    importlib.reload(fantasy)
    importlib.reload(cavern)
    importlib.reload(vegetation)
    importlib.reload(bones)
    importlib.reload(weapons_tools)
    importlib.reload(war_debris)
    importlib.reload(magical)
    importlib.reload(themes)
    importlib.reload(operators)
    importlib.reload(viewport_overlay)
    importlib.reload(ui)
else:
    import bpy
    from bpy.props import PointerProperty
    from . import properties, utils, geometry, themes, operators, viewport_overlay, ui

classes = (
    properties.BaseGenProperties,
    operators.SCENE_OT_clear_base_scene,
    operators.SCENE_OT_reset_base_defaults,
    operators.MESH_OT_add_scifi_debris,
    operators.MESH_OT_scatter_scifi_debris,
    operators.MESH_OT_clear_scifi_debris,
    operators.EXPORT_OT_base_stl_one_click,
    operators.MESH_OT_generate_figure_base,
    ui.VIEW3D_PT_figure_base_panel,
)

def register():
    for cls in classes:
        bpy.utils.register_class(cls)
    bpy.types.Scene.base_gen_props = PointerProperty(type=properties.BaseGenProperties)
    viewport_overlay.register_overlay()

def unregister():
    viewport_overlay.unregister_overlay()
    for cls in reversed(classes):
        bpy.utils.unregister_class(cls)
    if hasattr(bpy.types.Scene, "base_gen_props"):
        del bpy.types.Scene.base_gen_props

if __name__ == "__main__":
    register()

# End of file: __init__.py
