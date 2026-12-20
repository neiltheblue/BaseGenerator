#!/usr/bin/env bash
set -euo pipefail

ADDON_NAME="figure_base_generator"
ZIP_NAME="${ADDON_NAME}.zip"
BLENDER_ADDON_DIR="${HOME}/.config/blender/4.0/scripts/addons/${ADDON_NAME}"

# Overwrite __init__.py if a newer init_rename_me.py was downloaded
if [[ -f "init_rename_me.py" ]]; then
    echo "Updating __init__.py from init_rename_me.py"
    mv -f "init_rename_me.py" "__init__.py"
fi

REQUIRED_FILES=(
    "__init__.py"
    "blender_manifest.toml"
    "properties.py"
    "utils.py"
    "geometry.py"
    "debris.py"
    "operators.py"
    "viewport_overlay.py"
    "ui.py"
)

# Verify all 9 files exist in the current directory
MISSING=0
for file in "${REQUIRED_FILES[@]}"; do
    if [[ ! -f "$file" ]]; then
        echo "Error: Missing required file '$file'"
        MISSING=1
    fi
done

if [[ "$MISSING" -ne 0 ]]; then
    echo "Build aborted. Please ensure all 9 files are in $(pwd)."
    exit 1
fi

# Clean up any previous build artifacts
rm -rf "$ADDON_NAME" "$ZIP_NAME"
mkdir -p "$ADDON_NAME"

# Copy files into the staging directory
for file in "${REQUIRED_FILES[@]}"; do
    cp "$file" "$ADDON_NAME/"
done

# Create the zip archive
if command -v zip >/dev/null 2>&1; then
    zip -r -q "$ZIP_NAME" "$ADDON_NAME"
else
    python3 -c "import shutil; shutil.make_archive('$ADDON_NAME', 'zip', '.', '$ADDON_NAME')"
fi

# Also sync directly to local Blender 4.0 add-ons folder if it exists
if [[ -d "${HOME}/.config/blender/4.0/scripts/addons" ]]; then
    rm -rf "${BLENDER_ADDON_DIR}/__pycache__"
    mkdir -p "$BLENDER_ADDON_DIR"
    cp "${REQUIRED_FILES[@]}" "$BLENDER_ADDON_DIR/"
    echo "Synced updated files directly to: $BLENDER_ADDON_DIR"
fi

# Remove temporary staging folder
rm -rf "$ADDON_NAME"

echo "Success! Created $ZIP_NAME with all 9 add-on files."

# End of file: build_addon.sh

