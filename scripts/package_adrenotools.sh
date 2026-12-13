#!/usr/bin/env bash
set -eo pipefail

ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
MESA_DIR="$ROOT_DIR/work/mesa"
INSTALL_DIR="$ROOT_DIR/work/install-android-aarch64"
DIST_DIR="$ROOT_DIR/dist"
ANDROID_API="28"

if [[ -n "$DX29_MESA_DIR" ]]; then MESA_DIR="$DX29_MESA_DIR"; fi
if [[ -n "$DX29_INSTALL_DIR" ]]; then INSTALL_DIR="$DX29_INSTALL_DIR"; fi
if [[ -n "$DX29_DIST_DIR" ]]; then DIST_DIR="$DX29_DIST_DIR"; fi
if [[ -n "$ANDROID_API" ]]; then ANDROID_API="$ANDROID_API"; fi

DRIVER="$INSTALL_DIR/lib/libvulkan_freedreno.so"
if [[ ! -s "$DRIVER" ]]; then
  echo "ERROR: built driver not found: $DRIVER" >&2
  exit 2
fi

if [[ -z "$MESA_COMMIT" ]]; then
  echo "ERROR: MESA_COMMIT is required." >&2
  exit 2
fi

ACTUAL_COMMIT="$(git -C "$MESA_DIR" rev-parse HEAD)"
if [[ "$ACTUAL_COMMIT" != "$MESA_COMMIT" ]]; then
  echo "ERROR: Mesa checkout does not match MESA_COMMIT." >&2
  exit 1
fi

MESA_VERSION="$(head -n 1 "$MESA_DIR/VERSION" 2>/dev/null || echo unknown)"
SHORT_COMMIT="$(git -C "$MESA_DIR" rev-parse --short=12 HEAD)"
PACKAGE_VERSION="$MESA_VERSION-$SHORT_COMMIT"
ZIP_NAME="Dx29-Turnip-$PACKAGE_VERSION-android-arm64.zip"

mkdir -p "$DIST_DIR"
STAGE_DIR="$(mktemp -d)"
trap 'rm -rf "$STAGE_DIR"' EXIT

cp "$DRIVER" "$STAGE_DIR/libvulkan_freedreno.so"

export DX29_META_NAME="Dx29 Turnip Mesa $MESA_VERSION"
export DX29_META_DESCRIPTION="Android ARM64 KGSL Turnip driver from Mesa commit $SHORT_COMMIT. CI-checked only; device validation pending."
export DX29_META_AUTHOR="dxa29only4u"
export DX29_META_PACKAGE_VERSION="$PACKAGE_VERSION"
export DX29_META_MIN_API="$ANDROID_API"

python3 - "$STAGE_DIR/meta.json" <<'PY'
import json
import os
import sys

metadata = {
    "schemaVersion": 1,
    "name": os.environ["DX29_META_NAME"],
    "description": os.environ["DX29_META_DESCRIPTION"],
    "author": os.environ["DX29_META_AUTHOR"],
    "packageVersion": os.environ["DX29_META_PACKAGE_VERSION"],
    "vendor": "Mesa",
    "driverVersion": os.environ["DX29_META_PACKAGE_VERSION"],
    "minApi": int(os.environ["DX29_META_MIN_API"]),
    "libraryName": "libvulkan_freedreno.so",
}
with open(sys.argv[1], "w", encoding="utf-8") as output:
    json.dump(metadata, output, indent=2)
    output.write("\n")
PY

(
  cd "$STAGE_DIR"
  zip -9 -q "$DIST_DIR/$ZIP_NAME" libvulkan_freedreno.so meta.json
)

cat > "$DIST_DIR/$ZIP_NAME.build-info.txt" <<EOF
Project: Dx29-Turnip
Mesa repository: https://gitlab.freedesktop.org/mesa/mesa
Mesa version: $MESA_VERSION
Mesa commit: $ACTUAL_COMMIT
Target: Android Bionic / arm64-v8a / KGSL
Android NDK: $ANDROID_NDK_VERSION
Android API minimum: $ANDROID_API
Platform SDK: $ANDROID_PLATFORM_SDK_VERSION
Meson: $(meson --version)
Ninja: $(ninja --version)
Build status: compiled; device runtime validation pending
EOF

(
  cd "$DIST_DIR"
  sha256sum "$ZIP_NAME" > "$ZIP_NAME.sha256"
)

echo "Package created: $DIST_DIR/$ZIP_NAME"
