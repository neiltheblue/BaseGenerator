#!/usr/bin/env bash
set -euo pipefail

ADDON_NAME="figure_base_generator"
ZIP_NAME="${ADDON_NAME}.zip"
BLENDER_ADDON_DIR="${HOME}/.config/blender/4.0/scripts/addons/${ADDON_NAME}"

if [[ -f "init_rename_me.py" ]]; then
    echo "Updating __init__.py from init_rename_me.py"
    mv -f "init_rename_me.py" "__init__.py"
fi

REQUIRED_ENTRIES=(
    "__init__.py"
    "blender_manifest.toml"
    "properties.py"
    "utils.py"
    "geometry.py"
    "themes"
    "operators.py"
    "viewport_overlay.py"
    "ui.py"
)

MISSING=0
for entry in "${REQUIRED_ENTRIES[@]}"; do
    if [[ ! -e "$entry" ]]; then
        echo "Error: Missing required entry '$entry'"
        MISSING=1
    fi
done

if [[ "$MISSING" -ne 0 ]]; then
    echo "Build aborted. Please ensure all required files and themes/ folder are in $(pwd)."
    exit 1
fi

rm -rf "$ADDON_NAME" "$ZIP_NAME"
mkdir -p "$ADDON_NAME"

for entry in "${REQUIRED_ENTRIES[@]}"; do
    cp -r "$entry" "$ADDON_NAME/"
done

find "$ADDON_NAME" -type d -name "__pycache__" -exec rm -rf {} +

if command -v zip >/dev/null 2>&1; then
    zip -r -q "$ZIP_NAME" "$ADDON_NAME"
else
    python3 -c "import shutil; shutil.make_archive('$ADDON_NAME', 'zip', '.', '$ADDON_NAME')"
fi

if [[ -d "${HOME}/.config/blender/4.0/scripts/addons" ]]; then
    rm -rf "$BLENDER_ADDON_DIR"
    mkdir -p "$BLENDER_ADDON_DIR"
    cp -r "${REQUIRED_ENTRIES[@]}" "$BLENDER_ADDON_DIR/"
    find "$BLENDER_ADDON_DIR" -type d -name "__pycache__" -exec rm -rf {} +
    echo "Synced updated files directly to: $BLENDER_ADDON_DIR"
fi

rm -rf "$ADDON_NAME"

echo "Success! Created $ZIP_NAME with modular themes/ package."
