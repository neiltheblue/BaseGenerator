# Figure Base Generator (Blender 4.0+ Add-on)

A procedural miniature base builder for Blender 4.0–4.2+ tailored for tabletop wargaming, RPG miniatures, and 3D printing. Generate circular or square bases in exact millimeter sizes, displace top surfaces using grayscale heightmaps, scatter battle-damaged terrain pieces with a live center-clearance overlay, and export watertight binary STL files in one click.

## Key Capabilities

* Precision Dimensions & Rims: Round or square footprints (5 mm to 500 mm width, 1 mm to 50 mm height) with quarter-circle rounded arcs or straight angled chamfers.
* Heightmap Displacement: Builds uniform orthogonal quad grids up to 400x400 divisions, isolating displacement to the top cap while offering UV tiling, offset, rotation, and surface smoothing.
* Multi-Theme Terrain Scatter:
  * Sci-Fi Wreckage: Tech panels, bullet-riddled plates, torn hull plating, vents, pipes, frayed cables, I-beams, barrels, crates, hex nuts, and shrapnel.
  * Fantasy Dungeon: Cobblestone clusters, ruined fluted pillars, skulls, and cracked flagstones.
  * Caverns & Crystals: Hexagonal crystal clusters, stalagmites, jagged boulders, and carved runestones.
  * Weathering & Clearance: Adjustable procedural damage (0.0 to 1.0), single-item placement, or one-click multi-scatter outside an adjustable center clearance zone shown in the 3D Viewport.
* Millimeter STL Export: Merges modifiers and attached scatter pieces into a single triangulated binary STL scaled to millimeters.

## Package Layout

figure_base_generator/
├── __init__.py             # Metadata, class registration, and reload hooks
├── blender_manifest.toml   # Blender 4.2+ Extension manifest
├── properties.py           # Scene property definitions and dynamic theme enums
├── geometry.py             # Base rim profiles and orthogonal clipped grid caps
├── debris.py               # Procedural Sci-Fi, Fantasy, and Cavern generators
├── operators.py            # Modal base generator, scatter tools, STL exporter
├── utils.py                # Normal smoothing, raycasting, framing, STL writer
├── viewport_overlay.py     # GPU draw handler for the clearance preview ring
└── ui.py                   # 3D Viewport Sidebar (N > Base Gen) panel

## Installation

### Option 1: Download Pre-Built Release (Recommended)
1. Open the Releases section of this repository and download the latest figure_base_generator.zip archive.
2. In Blender:
   * Blender 4.2+: Go to Edit > Preferences > Get Extensions > ⌄ > Install from Disk... and pick figure_base_generator.zip.
   * Blender 4.0–4.1: Go to Edit > Preferences > Add-ons > Install... and pick figure_base_generator.zip.
3. Enable Add Mesh: Figure Base Generator.

### Option 2: Build Locally from Source
1. Clone the repository and run the build script:
   chmod +x build_addon.sh && ./build_addon.sh
2. Install the generated figure_base_generator.zip in Blender (or restart Blender on Linux if auto-synced to ~/.config/blender/4.0/scripts/addons/).

## Quick Start

1. Press N in the 3D Viewport and open the Base Gen tab.
2. Configure Shape, Diameter / Width, Height, and Edge Profile, then click Create Base (or Clear & Create).
3. Under Terrain & Debris Scatter, pick a Theme, set Center Clearance, and click Add Single or Scatter Multiple.
4. Click Export STL (mm) to save a slicer-ready binary STL.

## License

Released under the GNU General Public License v3.0 or later (GPL-3.0-or-later).
