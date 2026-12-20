# Figure Base Generator

Procedural miniature base builder for Blender 4.0+ tailored for tabletop wargaming, RPG miniatures, and 3D printing.

## Core Capabilities
- **Base Dimensions & Rims**: Round or square footprints (5–500 mm width, 1–50 mm height) with rounded quarter-circle arcs or angled chamfers, high-resolution smooth perimeter shading, and optional recessed underside dimension stamps.
- **Heightmap Displacement**: Fast orthogonal quad grids up to 400x400 divisions with UV tiling, offset, rotation, and peak smoothing isolated to the top surface.
- **Stance Clearance & Print Safety**: Rotatable 2:1 oval or circular clearance preview overlay in the 3D Viewport, automatic bottom-plane clipping, and one-click millimeter binary STL export.

## Modular Scatter Themes
- **Sci-Fi Wreckage**: Tech panels, bullet-riddled plates, torn hull plating, vents, pipes, frayed cables, I-beams, barrels, crates, hex nuts, and shrapnel.
- **Fantasy Dungeon**: Cobblestone clusters, ruined fluted pillars, and cracked dungeon flagstones.
- **Caverns & Crystals**: Hexagonal crystal clusters, stalagmites, jagged boulders, and carved runestones.
- **Vegetation & Flora**: Grass tufts, fern clusters, mushroom clusters, fallen logs, and twisted roots.
- **Bones & Skulls**: Skulls, femur bones, ribcage fragments, and scattered bone piles.
- **Tools & Weapons**: Broken swords, battle axes, battered shields, warhammers, and pickaxes.
- **Battlefield & War Debris**: Barbed wire coils, landmines, sandbag stacks, Czech hedgehogs, and artillery shells.
- **Arcane & Magical Items**: Potion bottles, spellbooks, arcane scrolls, crystal staves, and ritual candles.

## Package Structure
- `themes/`: Modular theme builders (`scifi.py`, `fantasy.py`, `cavern.py`, `vegetation.py`, `bones.py`, `weapons_tools.py`, `war_debris.py`, `magical.py`) and shared deformation helpers.
- `geometry.py`, `operators.py`, `properties.py`, `utils.py`, `viewport_overlay.py`, `ui.py`: Core mesh generation, viewport clearance overlay, sidebar panel, and binary STL export.

## Installation
1. Download `figure_base_generator.zip` from the [GitHub Releases](https://github.com) page.
2. In Blender, open **Edit > Preferences > Add-ons > Install...** (or **Get Extensions > Install from Disk** in 4.2+), choose the zip file, and enable it.
3. Open the **3D Viewport Sidebar (N) > Base Gen**.

## Usage
1. Configure **Shape**, **Diameter / Width**, **Height**, and **Edge Profile**, then click **Create Base**.
2. Optionally apply a grayscale **Heightmap Image** and adjust **Texture Depth**, **Tiling**, and **Smooth Heightmap**.
3. Pick a **Theme**, adjust the **2:1 Stance Clearance** preview ring, and click **Add Single** or **Scatter Multiple**.
4. Click **Export STL (mm)** to generate a slicer-ready binary STL.

## Feature Guide & Workflow

### 1. Base Dimensions & Underside Stamp
- **Shape & Size**: Choose **Round** or **Square**, then enter **Diameter / Width (mm)** and **Height (mm)**.
- **Edge Profile**: Pick **Rounded (90° Arc)** (automatically matching the base height for a smooth bevel) or **Chamfer (Angled)**.
- **Stamp Dimensions on Bottom**: Toggle on to recess the millimeter dimensions (e.g., `Ø35×4mm`) upward into the underside (`z = 0`), keeping the bottom 100% flat for 3D printing.

### 2. Heightmap Surface Displacement
- **Heightmap Image**: Load any grayscale texture map; dark pixels recess downward and bright pixels rise upward according to **Texture Depth (mm)**.
- **UV Controls**: Use **Texture Tiling**, **Offset X/Y**, and **Rotation (°)** to position cobblestone, earth, or sci-fi deck patterns without moving the base.
- **Mesh Detail & Smooth Heightmap**: Higher detail levels (`1`–`10`, up to `400×400`) capture finer relief, while **Smooth Heightmap** softens sharp displacement peaks.

### 3. Terrain Scatter & 2:1 Stance Clearance
- **Theme & Item Selection**: Pick any of the 8 themes (or **All Themes**) and choose **Random (Mixed)** or a specific piece.
- **Clearance Zone**: Select **Oval (2:1 Two-Foot Stance)** and adjust **Center Clearance** and **Stance Angle (°)** using the cyan preview ring in the 3D Viewport to keep space open for your miniature's feet.
- **Add Single vs. Scatter Multiple**: **Add Single** spawns one selected item you can move/rotate freely; **Scatter Multiple** populates the outer ring with spaced-out items and automatically clips any overhang flush with the bottom of the base.

### 4. One-Click 3D Print STL Export
- Set an optional **Export Folder** and **Filename Suffix**, then click **Export STL (mm)** to merge the base, displacement modifiers, underside stamp, and all scattered items into a single millimeter-scaled binary `.stl` file.

## License
Released under the GNU General Public License v3.0 or later (GPL-3.0-or-later).
