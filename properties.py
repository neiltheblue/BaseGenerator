import bpy
from bpy.props import (
    BoolProperty,
    EnumProperty,
    FloatProperty,
    IntProperty,
    StringProperty,
)
from bpy.types import PropertyGroup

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

SCIFI_ITEMS = [
    ('PANEL', "Tech Panel", "Beveled hull armor plate with raised rib", 'MESH_GRID', 1),
    ('RIDDLED_PLATE', "Bullet-Riddled Plate", "Heavy armor plate peppered with bullet craters", 'CON_TRACKTO', 2),
    ('TORN_HULL', "Torn Hull", "Jagged sheared armor plating with exposed strut", 'MOD_DECIM', 3),
    ('VENT', "Vent / Grate", "Framed louvered exhaust grate", 'ALIGN_JUSTIFY', 4),
    ('PIPE', "Pipe", "Industrial conduit pipe with collar flanges", 'CURVE_NCIRCLE', 5),
    ('CABLE', "Cable", "Segmented flexible power conduit with frayed core", 'FORCE_CURVE', 6),
    ('IBEAM', "I-Beam", "Structural metal girder", 'MESH_CUBE', 7),
    ('BARREL', "Barrel", "Ribbed industrial fuel drum", 'MESH_CYLINDER', 8),
    ('CRATE', "Crate", "Chamfered cargo or battery cell", 'PACKAGE', 9),
    ('HEXNUT', "Hex Nut", "Heavy mechanical bolt fastener", 'SEQ_CHROMA_SCOPE', 10),
    ('SHRAPNEL', "Shrapnel", "Jagged metallic hull fragment", 'MESH_ICOSPHERE', 11),
]

FANTASY_ITEMS = [
    ('COBBLESTONE', "Cobblestones", "Cluster of weathered beveled flagstones", 'MESH_GRID', 12),
    ('PILLAR', "Ruined Pillar", "Fluted column stump with a sheared diagonal break", 'MESH_CYLINDER', 13),
    ('SKULL', "Skull", "Miniature skull with recessed eye sockets and jaw", 'GHOST_ENABLED', 14),
    ('FLAGSTONE', "Flagstone Slab", "Cracked dungeon floor slab with chipped edges", 'MESH_PLANE', 15),
]

CAVERN_ITEMS = [
    ('CRYSTAL', "Crystal Cluster", "Cluster of faceted hexagonal quartz spires", 'PMARKER_ACT', 16),
    ('STALAGMITE', "Stalagmite", "Tapered, ribbed cavern mineral spire", 'CONE', 17),
    ('BOULDER', "Jagged Boulder", "Faceted rock outcrop with fracture planes", 'MESH_ICOSPHERE', 18),
    ('RUNESTONE', "Runestone", "Weathered monolith slab with carved rune groove", 'MESH_CUBE', 19),
]

VEGETATION_ITEMS = [
    ('GRASS_TUFT', "Grass Tuft", "Cluster of thick, outward-arching grass blades for 3D printing", 'OUTLINER_OB_HAIR', 20),
    ('FERN', "Fern Cluster", "Rosette of broad, arched botanical fronds", 'OUTLINER_OB_CURVES', 21),
    ('MUSHROOMS', "Mushroom Cluster", "Cluster of woodland toadstools with curved stems and caps", 'META_CAPSULE', 22),
    ('LOG_STUMP', "Fallen Log / Stump", "Bark-textured rotting log segment with broken splinters", 'MESH_CYLINDER', 23),
    ('ROOTS', "Twisted Roots", "Gnarled creeping tree roots and forest vines", 'FORCE_CURVE', 24),
]

_ENUM_ITEMS_CACHE = []

def get_debris_type_items(self, context):
    global _ENUM_ITEMS_CACHE
    base_item = [('RANDOM', "Random (Mixed)", "Pick a random piece from the selected theme", 'QUESTION', 0)]
    theme = getattr(self, "debris_theme", 'SCIFI')
    if theme == 'SCIFI':
        res = base_item + SCIFI_ITEMS
    elif theme == 'FANTASY':
        res = base_item + FANTASY_ITEMS
    elif theme == 'CAVERN':
        res = base_item + CAVERN_ITEMS
    elif theme == 'VEGETATION':
        res = base_item + VEGETATION_ITEMS
    else:
        res = base_item + SCIFI_ITEMS + FANTASY_ITEMS + CAVERN_ITEMS + VEGETATION_ITEMS
    _ENUM_ITEMS_CACHE = list(res)
    return _ENUM_ITEMS_CACHE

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
        items=[
            ('SCIFI', "Sci-Fi Wreckage", "Industrial armor plates, pipes, barrels, cables, and shrapnel"),
            ('FANTASY', "Fantasy Dungeon", "Cobblestones, ruined pillars, skulls, and cracked flagstones"),
            ('CAVERN', "Caverns & Crystals", "Crystal clusters, stalagmites, jagged boulders, and runestones"),
            ('VEGETATION', "Vegetation & Flora", "Grass tufts, fern clusters, mushrooms, fallen logs, and twisted roots"),
            ('ALL', "All Themes (Mixed)", "Combine pieces from all themes"),
        ],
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
