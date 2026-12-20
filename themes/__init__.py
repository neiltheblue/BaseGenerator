import bmesh
from . import common, scifi, fantasy, cavern, vegetation, bones, weapons_tools, war_debris, magical
from .common import apply_battle_damage

THEME_MODULES = (
    scifi,
    fantasy,
    cavern,
    vegetation,
    bones,
    weapons_tools,
    war_debris,
    magical,
)

THEME_ENUM_ITEMS = [
    (mod.THEME_ID, mod.THEME_LABEL, mod.THEME_DESC)
    for mod in THEME_MODULES
] + [
    ('ALL', "All Themes (Mixed)", "Combine pieces from all themes"),
]

THEME_POOLS = {
    mod.THEME_ID: tuple(item[0] for item in mod.ITEMS)
    for mod in THEME_MODULES
}

ALL_ITEM_TYPES = tuple(
    item[0] for mod in THEME_MODULES for item in mod.ITEMS
)

ITEM_LABEL_MAP = {
    item[0]: mod.LABELS.get(item[0], item[0].title().replace("_", ""))
    for mod in THEME_MODULES
    for item in mod.ITEMS
}

FLAT_SHADED_TYPES = set().union(*(mod.FLAT_SHADED_TYPES for mod in THEME_MODULES))
UPRIGHT_PLANT_TYPES = set().union(*(getattr(mod, "UPRIGHT_PLANT_TYPES", set()) for mod in THEME_MODULES))

_ITEM_BUILDERS = {
    item[0]: mod.build
    for mod in THEME_MODULES
    for item in mod.ITEMS
}

_ENUM_ITEMS_CACHE = []


def get_theme_pool(theme_id):
    return THEME_POOLS.get(theme_id, ALL_ITEM_TYPES)


def get_theme_enum_items(theme_id):
    global _ENUM_ITEMS_CACHE
    base_item = [('RANDOM', "Random (Mixed)", "Pick a random piece from the selected theme", 'QUESTION', 0)]
    if theme_id == 'ALL':
        combined = []
        for mod in THEME_MODULES:
            combined.extend(mod.ITEMS)
        res = base_item + combined
    else:
        matched = next((mod.ITEMS for mod in THEME_MODULES if mod.THEME_ID == theme_id), [])
        res = base_item + list(matched)
    _ENUM_ITEMS_CACHE = list(res)
    return _ENUM_ITEMS_CACHE


def is_smooth_shaded(item_type):
    return item_type not in FLAT_SHADED_TYPES


def build_theme_item_bmesh(item_type, scale_mult, damage=0.65):
    bm = bmesh.new()
    s = 0.001 * scale_mult
    builder = _ITEM_BUILDERS.get(item_type, scifi.build)
    builder(bm, item_type, s, damage)
    apply_battle_damage(bm, item_type, scale_mult, damage)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    smooth = is_smooth_shaded(item_type)
    for f in bm.faces:
        f.smooth = smooth
    return bm

# End of file: themes/__init__.py
