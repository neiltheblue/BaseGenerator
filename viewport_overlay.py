import math
import bpy
import gpu
from gpu_extras.batch import batch_for_shader
from mathutils import Vector

from .utils import find_target_base

_draw_handler = None


def _draw_clearance_overlay():
    context = bpy.context
    if not context or not context.scene:
        return

    props = getattr(context.scene, "base_gen_props", None)
    if props is None or not props.show_clearance_ring:
        return

    clearance_ratio = max(0.0, min(0.85, props.debris_center_clearance / 100.0))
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
    # Matches the exact 0.34 radius factor used in get_base_surface_point
    rx = max(0.001, (max_x - min_x) * 0.34) * clearance_ratio
    ry = max(0.001, (max_y - min_y) * 0.34) * clearance_ratio
    z_lift = max_z + 0.00015

    is_round = base_obj.get("base_shape", "ROUND") == "ROUND"
    points = []

    if is_round:
        segments = 64
        for i in range(segments + 1):
            ang = (2.0 * math.pi * i) / segments
            points.append((cx + math.cos(ang) * rx, cy + math.sin(ang) * ry, z_lift))
    else:
        corners = [
            (cx - rx, cy - ry, z_lift),
            (cx + rx, cy - ry, z_lift),
            (cx + rx, cy + ry, z_lift),
            (cx - rx, cy + ry, z_lift),
            (cx - rx, cy - ry, z_lift),
        ]
        points.extend(corners)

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

