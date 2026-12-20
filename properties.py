import bpy
from bpy.props import (
    BoolProperty,
    EnumProperty,
    FloatProperty,
    IntProperty,
    StringProperty,
)
from bpy.types import PropertyGroup
from .themes import THEME_ENUM_ITEMS, get_theme_enum_items

def update_height_sync_radius(self, context):
    if getattr(self, "_syncing", False):
        return
    self._syncing = True
    try:
        self.round_radius_mm = self.height_mm
    finally:
        self._syncing = False

def update_debris_theme(self, context):
    self.debris_type = 'RANDOM'

def get_debris_type_items(self, context):
    theme = getattr(self, "debris_theme", 'SCIFI')
    return get_theme_enum_items(theme)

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
        default=35.0,
        min=5.0,
        max=500.0,
    )

    height_mm: FloatProperty(
        name="Height (mm)",
        description="Total height of the base in millimeters",
        default=4.0,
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
        default=4.0,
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

    stamp_dimensions: BoolProperty(
        name="Stamp Dimensions on Bottom",
        description="Recess the base diameter/width and height onto the underside for 3D printing reference (stays flush with print bed)",
        default=False,
    )

    stamp_depth_mm: FloatProperty(
        name="Stamp Depth (mm)",
        description="Inward recess depth of the bottom dimension stamp in millimeters",
        default=0.35,
        min=0.1,
        max=1.5,
    )

    smooth_heightmap: BoolProperty(
        name="Smooth Heightmap",
        description="Soften sharp peaks and jagged artifacts in the displaced heightmap image",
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

    debris_theme: EnumProperty(
        name="Theme",
        description="Select the terrain/scatter theme",
        items=THEME_ENUM_ITEMS,
        default='SCIFI',
        update=update_debris_theme,
    )

    debris_type: EnumProperty(
        name="Scatter Item",
        description="Choose which type of terrain/debris piece to add to the base",
        items=get_debris_type_items,
    )

    debris_scale: FloatProperty(
        name="Item Scale",
        description="Size multiplier for newly added terrain/debris pieces",
        default=1.0,
        min=0.25,
        max=4.0,
    )

    debris_damage: FloatProperty(
        name="Weathering / Damage",
        description="Amount of procedural battle damage or weathering (bullet holes, chipped edges, cracks, bends)",
        default=0.65,
        min=0.0,
        max=1.0,
    )

    debris_scatter_count: IntProperty(
        name="Scatter Count",
        description="Number of random pieces to place when clicking Scatter Multiple",
        default=6,
        min=2,
        max=25,
    )

    clearance_shape: EnumProperty(
        name="Clearance Shape",
        description="Shape of the miniature's standing footprint kept clear of debris",
        items=[
            ('OVAL', "Oval (2:1 Two-Foot Stance)", "2:1 elliptical footprint ideal for two-footed miniature poses"),
            ('AUTO', "Circle / Square (Match Base)", "Uniform radial or square clearance matching the base shape"),
        ],
        default='OVAL',
    )

    debris_center_clearance: FloatProperty(
        name="Center Clearance",
        description="Size of the center standing footprint kept clear of debris (2:1 length-to-width ratio in Oval mode)",
        default=60.0,
        min=0.0,
        max=95.0,
        subtype='PERCENTAGE',
    )

    debris_clearance_rot: FloatProperty(
        name="Stance Angle (°)",
        description="Rotate the 2:1 oval stance footprint to match dynamic or angled poses",
        default=0.0,
        min=-180.0,
        max=180.0,
    )

    show_clearance_ring: BoolProperty(
        name="Show Clearance Zone",
        description="Display a visual preview outline in the 3D Viewport showing the center clearance zone",
        default=True,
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

# End of file: properties.py
