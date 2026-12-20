# Figure Base Generator (Blender 4.0+ Add-on)

A procedural miniature base generator for Blender 4.0–4.2+ designed for tabletop wargaming, RPG miniatures, and 3D printing. Quickly generate round or square bases in exact millimeter dimensions, displace the top surface with grayscale heightmaps, scatter battle-damaged terrain pieces with a live center-clearance ring, and export watertight binary .stl files in one click.

## Features

### 1. Precision Base Dimensions & Edge Profiles
* Footprint Shapes: Round (circular) or Square bases with customizable diameter/width (5 mm to 500 mm, default 35 mm) and height (1 mm to 50 mm, default 4 mm).
* Edge Profiles:
  * Rounded (90° Arc): Smooth quarter-circle bevel rim that automatically syncs its radius to the base height.
  * Chamfer (Angled): Crisp straight-beveled rim with adjustable chamfer width.
* Blender 4.0 & 4.1+ Shading: Automatically handles smooth/sharp edge normals across both legacy Auto Smooth (4.0) and native sharp-edge tagging (4.1+) while keeping the bottom bed-contact edge sharp.

### 2. Heightmap Displacement & UV Controls
* Fast Direct Orthogonal Grid Cap: Generates clean, uniform quad grids up to 400x400 vertices (Mesh Detail levels 1 to 10) with a live grid and vertex count readout.
* Non-Destructive Displacement: Loads any grayscale heightmap image (Texture Depth in mm) and isolates displacement strictly to the Top_Surface vertex group so outer rims stay dimensionally accurate.
* Full UV Transform Controls: Adjust texture tiling/crop, X/Y offset, and rotation angle (-180° to 180°), plus optional post-displacement surface smoothing.

### 3. Multi-Theme Terrain & Battle-Damaged Debris Scatter
Spawn individual rearrangeable pieces or populate an entire base in one click with Scatter Multiple:
* Sci-Fi Wreckage: Tech Panel, Bullet-Riddled Plate, Torn Hull, Vent / Grate, Pipe, Cable (with frayed core), I-Beam, Barrel, Crate, Hex Nut, and Shrapnel.
* Fantasy Dungeon: Cobblestone Cluster, Ruined Fluted Pillar, Skull, and Flagstone Slab.
* Caverns & Crystals: Hexagonal Crystal Cluster, Stalagmite, Jagged Boulder, and Carved Runestone.
* All Themes (Mixed): Combines assets across all three themes.
* Procedural Weathering & Battle Damage (0.0 to 1.0): Applies bullet/plasma impact craters with raised splash rims, parabolic bending, axial twisting, diagonal blast gouges, crushed pipe/barrel ends, and chipped corners.
* Center Clearance Zone & Viewport Overlay: Keeps the center of the base clear (0% to 80%) so miniatures stand flat, with a real-time cyan preview ring rendered in the 3D Viewport via Blender's gpu module.

### 4. One-Click 3D Print Export
* Millimeter-Scaled Binary STL: Evaluates all active modifiers on the base and merges all parented terrain/debris children into a single triangulated, manifold-ready .stl scaled to millimeters (1 Blender unit = 1000 mm).
* Custom Output Path & Suffix: Save directly to your .blend folder, Desktop, or a custom export directory with optional filename suffixes (e.g., _cobble, _v1).

## Project Structure

figure_base_generator/
├── __init__.py             # Add-on metadata, registration, and submodule reload hooks
├── blender_manifest.toml   # Blender 4.2+ Extension manifest
├── properties.py           # Scene PropertyGroup settings and dynamic theme enums
├── geometry.py             # BMesh base rim profiles and orthogonal clipped grid caps
├── debris.py               # Procedural Sci-Fi, Fantasy, and Cavern scatter generators
├── operators.py            # Modal base builder, single/scatter debris, STL export, scene tools
├── utils.py                # Normal smoothing, raycasting, viewport framing, STL binary writer
├── viewport_overlay.py     # GPU draw handler for the 3D Viewport clearance preview ring
└── ui.py                   # 3D Viewport Sidebar (N-panel > Base Gen) layout

## Installation

### Option A: Build & Install via Script (Linux / macOS)
1. Ensure all 9 add-on files and build_addon.sh are in the same directory.
2. Run the build script:
   chmod +x build_addon.sh && ./build_addon.sh
   This packages figure_base_generator.zip and automatically syncs the files into ~/.config/blender/4.0/scripts/addons/figure_base_generator/ if present.
3. Restart Blender and enable Add Mesh: Figure Base Generator in Edit > Preferences > Add-ons.

### Option B: Manual Zip Install (Windows / macOS / Linux)
1. Place all 9 files inside a folder named figure_base_generator.
2. Compress the figure_base_generator folder into figure_base_generator.zip.
3. In Blender:
   * Blender 4.2+: Edit > Preferences > Get Extensions > ⌄ > Install from Disk...
   * Blender 4.0–4.1: Edit > Preferences > Add-ons > Install...
4. Enable Figure Base Generator.

## Usage

1. Open the 3D Viewport Sidebar by pressing N and select the Base Gen tab.
2. Set your Shape, Diameter / Width (mm), Height (mm), and Edge Profile.
3. (Optional) Select a grayscale Heightmap Image and adjust Texture Depth, Tiling, and Mesh Detail.
4. Click Create Base (or Clear & Create to replace an existing base).
5. Under Terrain & Debris Scatter, choose a Theme, adjust Center Clearance (guided by the cyan ring in the viewport), and click Add Single or Scatter Multiple. Individual pieces are parented to the base and can be moved or rotated freely.
6. Click Export STL (mm) to generate a slicer-ready binary STL file.

## License

This project is licensed under the GNU General Public License v3.0 or later (GPL-3.0-or-later).

<!-- End of file: README.md -->

