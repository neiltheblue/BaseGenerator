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

## License
Released under the GNU General Public License v3.0 or later (GPL-3.0-or-later).
