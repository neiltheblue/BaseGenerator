# Figure Base Generator for Blender

A lightweight, self-contained Blender add-on (`miniature_base_generator_v2_8.py`) for creating customizable round and square tabletop miniature bases with custom heightmap textures, clean orthogonal top topology, and one-click millimeter-scaled binary STL export for 3D printing.

---

## Features

* **Round & Square Footprints:** Generate circular or square bases with a default **25.0 mm** diameter/width and **3.0 mm** height.
* **90° Rounded & Chamfered Edge Profiles:**
  * **Rounded (90° Arc)** *(Default)*: Smooth quarter-circle rim whose radius automatically synchronizes with the base height (with adjustable arc segments).
  * **Chamfer (Angled)**: Classic straight beveled rim with configurable chamfer width.
* **Custom Heightmap Displacement:** Load any grayscale or color image (`PNG`, `JPG`, `EXR`, `TIF`, etc.) to displace the top surface without affecting the outer rim or bottom build-plate edge.
* **Direct Orthogonal Grid Topology (No Radial Pinching):** Builds a uniform XY quad grid clipped cleanly to the top perimeter—up to **400 × 400** grid divisions (`Mesh Detail` levels **1–10**) with a live grid and vertex count readout.
* **UV Controls:** Scale tiling down to **1% (`0.01`)** to crop small sections from large terrain maps, pan horizontally/vertically (`Offset X` / `Offset Y`), and rotate (`-180°` to `180°`).
* **Smart Rim & Surface Smoothing:** Applies smooth shading across the rounded rim while keeping the bottom perimeter crisp, plus optional mesh smoothing (`Smooth Strength`) to soften sharp heightmap spikes.
* **One-Click Millimeter Binary STL Export with Custom Suffix:** Evaluates all modifiers, triangulates the mesh, scales from meters to millimeters (`1000×`), appends an optional filename **Suffix**, and writes a binary `.stl` file directly in Python without relying on external STL add-ons.
* **Workflow Utilities:** Includes a live progress bar (`Esc` to cancel), automatic 3D Viewport framing, **Create Base**, **Clear & Create**, **Clear Scene**, and **Reset Defaults**.

---

## Compatibility

* **Blender:** 3.0 and newer (compatible across Blender 3.x, 4.x, and 5.x).
* **Dependencies:** None (uses only Blender's built-in Python standard library, `bpy`, `bmesh`, and `mathutils`).

---

## Installation

1. Download `miniature_base_generator_v2_8.py`.
2. Open Blender and navigate to **Edit > Preferences > Add-ons**.
3. Click **Install...** (or **Install from Disk...** from the top-right dropdown in Blender 4.2+).
4. Select `miniature_base_generator_v2_8.py` and click **Install Add-on**.
5. Enable the checkbox next to **Add Mesh: Figure Base Generator**.

*(If upgrading from an earlier version, disable and remove the previous version in Preferences before installing the new file.)*

---

## Usage Guide

1. In the **3D Viewport**, press **`N`** to open the right-hand sidebar and select the **Base Gen** tab.
2. **Dimensions:**
   * Choose **Round** or **Square** shape.
   * Set **Diameter / Width (mm)** *(default: `25.0 mm`)* and **Height (mm)** *(default: `3.0 mm`)*.
   * Choose **Rounded (90° Arc)** or **Chamfer (Angled)** edge profile. For rounded edges, **Edge Radius (mm)** automatically matches **Height (mm)** whenever height is changed, or can be adjusted manually.
   * Toggle **Smooth Base** and set **Smooth Strength** (`0` = smooth shading only; `>0` = smooths displaced surface peaks).
3. **Image Texture *(Optional)*:**
   * Click the folder icon to select a heightmap image (leave blank for a smooth flat-topped base).
   * Adjust **Texture Depth (mm)**, **Texture Tiling** (`0.01` to `20.0`), **Offset X / Y**, and **Rotation (°)**.
   * Set **Mesh Detail** (`1` to `10`, displaying exact grid resolution and approximate vertex count next to the slider).
4. **Generate:**
   * Click **Create Base** to add the base to the scene, or **Clear & Create** to remove existing objects and generate a fresh base.
   * The viewport automatically frames the base with room to orbit. Press **`Esc`** at any time during generation to cancel.
5. **3D Print Export:**
   * Optionally choose an **STL Export Folder** (defaults to your `.blend` file directory or your Desktop).
   * Optionally enter a **Suffix** to append to the filename (for example, entering `cobble` exports `Base_25mm_ROUND_cobble.stl`, while `-v2` exports `Base_25mm_ROUND-v2.stl`).
   * Click **Export STL (mm)** to write a ready-to-slice binary STL scaled in millimeters.

---

## Panel Reference

| Control | Default | Description |
| :--- | :--- | :--- |
| **Shape** | `Round` | Circular or square base footprint. |
| **Diameter / Width (mm)** | `25.0 mm` | Outer base diameter or width (`5.0` – `500.0 mm`). |
| **Height (mm)** | `3.0 mm` | Total vertical height (`1.0` – `50.0 mm`). |
| **Edge Profile** | `Rounded (90° Arc)` | Quarter-circle rounded rim or flat angled chamfer. |
| **Edge Radius / Chamfer** | `3.0 mm` / `1.0 mm` | Rim curvature radius or chamfer width. |
| **Smooth Base** | `On` (`Strength: 2`) | Smooths rim shading and softens displacement spikes. |
| **Heightmap Image** | *(Empty)* | Source image for Z-axis surface displacement. |
| **Texture Depth (mm)** | `0.4 mm` | Peak displacement amplitude (`-5.0` to `5.0 mm`). |
| **Texture Tiling** | `1.000` | UV scale (`0.010` = 1% zoom crop, `>1.0` = tiled repeats). |
| **Offset X / Offset Y** | `0.000` / `0.000` | Shifts the image horizontally or vertically across the top. |
| **Rotation (°)** | `0.0°` | Rotates the heightmap around the base center. |
| **Mesh Detail** | `6` (`126×126`) | Direct grid density from `1` (`16×16`) to `10` (`400×400`). |
| **Folder** | *(Auto)* | Destination folder for STL exports (`.blend` folder or Desktop). |
| **Suffix** | *(Empty)* | Optional text appended to the exported `.stl` filename. |
| **Export STL (mm)** | — | Writes an evaluated, triangulated binary STL in millimeters. |
| **Create Base / Clear & Create** | — | Generates the base additively or clears the scene first. |
| **Clear Scene / Reset Defaults** | — | Purges all scene objects/meshes or resets all settings. |
