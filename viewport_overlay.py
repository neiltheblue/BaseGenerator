import time
import math
import bpy
import gpu
from gpu_extras.batch import batch_for_shader
from mathutils import Vector

from .utils import find_target_base

_draw_handler = None
_last_panel_draw_by_area = {}

def mark_base_panel_drawn(context):
    area = getattr(context, "area", None)
    if area is not None:
        _last_panel_draw_by_area[area.as_pointer()] = time.monotonic()

def _draw_clearance_overlay():
    context = bpy.context
    if not context or not context.scene:
        return

    area = getattr(context, "area", None)
    if area is None or area.type != 'VIEW_3D':
        return

    ui_open = any(r.type == 'UI' and r.width > 1 for r in area.regions)
    last_seen = _last_panel_draw_by_area.get(area.as_pointer(), 0.0)
    if not ui_open or (time.monotonic() - last_seen) > 0.35:
        return

    props = getattr(context.scene, "base_gen_props", None)
    if props is None or not props.show_clearance_ring:
        return

    clearance_ratio = max(0.0, min(1.0, props.debris_center_clearance / 100.0))
    if clearance_ratio <= 0.005:
        return

    base_obj = find_target_base(context)
    if base_obj is None or base_obj.type != 'MESH':
        return

    world_mat = base_obj.matrix_world
    bbox = [world_mat @ Vector(corner) for corner in base_obj.bound_box]
    min_x = min(v.x for v in bbox)
    max_x = max(v.x for v in bbox)
    min_y = min(v.y for v in bbox)
    max_y = max(v.y for v in bbox)
    max_z = max(v.z for v in bbox)

    cx = (min_x + max_x) * 0.5
    cy = (min_y + max_y) * 0.5
    base_rx = max(0.001, (max_x - min_x) * 0.34)
    base_ry = max(0.001, (max_y - min_y) * 0.34)
    uniform_r = min(base_rx, base_ry)
    z_lift = max_z + 0.00015

    clearance_shape = getattr(props, "clearance_shape", 'OVAL')
    points = []

    if clearance_shape == 'OVAL':
        # True metric 2:1 length-to-width ratio in world space
        semi_major = uniform_r * clearance_ratio
        semi_minor = semi_major * 0.5
        rot_rad = math.radians(props.debris_clearance_rot)
        cos_r = math.cos(rot_rad)
        sin_r = math.sin(rot_rad)

        segments = 64
        for i in range(segments + 1):
            ang = (2.0 * math.pi * i) / segments
            lx = math.cos(ang) * semi_major
            ly = math.sin(ang) * semi_minor
            dx = lx * cos_r - ly * sin_r
            dy = lx * sin_r + ly * cos_r
            points.append((cx + dx, cy + dy, z_lift))
    else:
        rx = base_rx * clearance_ratio
        ry = base_ry * clearance_ratio
        is_round = base_obj.get("base_shape", "ROUND") == "ROUND"

        if is_round:
            segments = 64
            for i in range(segments + 1):
                ang = (2.0 * math.pi * i) / segments
                points.append((cx + math.cos(ang) * rx, cy + math.sin(ang) * ry, z_lift))
        else:
            points.extend([
                (cx - rx, cy - ry, z_lift),
                (cx + rx, cy - ry, z_lift),
                (cx + rx, cy + ry, z_lift),
                (cx - rx, cy + ry, z_lift),
                (cx - rx, cy - ry, z_lift),
            ])

    shader = gpu.shader.from_builtin('UNIFORM_COLOR')
    batch = batch_for_shader(shader, 'LINE_STRIP', {"pos": points})

    gpu.state.blend_set('ALPHA')
    gpu.state.line_width_set(2.5)
    gpu.state.depth_test_set('LESS_EQUAL')

    shader.bind()
    shader.uniform_float("color", (0.15, 0.85, 1.0, 0.9))
    batch.draw(shader)

    gpu.state.line_width_set(1.0)
    gpu.state.depth_test_set('NONE')
    gpu.state.blend_set('NONE')

def register_overlay():
    global _draw_handler
    if _draw_handler is None:
        _draw_handler = bpy.types.SpaceView3D.draw_handler_add(
            _draw_clearance_overlay, (), 'WINDOW', 'POST_VIEW'
        )

def unregister_overlay():
    global _draw_handler
    if _draw_handler is not None:
        bpy.types.SpaceView3D.draw_handler_remove(_draw_handler, 'WINDOW')
        _draw_handler = None

# End of file: viewport_overlay.py
