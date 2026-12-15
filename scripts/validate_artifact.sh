#!/usr/bin/env bash
set -eo pipefail

ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
ZIP_PATH="$1"
if [[ -z "$ZIP_PATH" ]]; then
  mapfile -t ZIP_FILES < <(find "$ROOT_DIR/dist" -maxdepth 1 -type f -name '*.zip' -print)
  if [[ "${#ZIP_FILES[@]}" -ne 1 ]]; then
    echo "ERROR: pass one ZIP path, or keep exactly one ZIP in dist/." >&2
    exit 2
  fi
  ZIP_PATH="${ZIP_FILES[0]}"
fi

if [[ ! -s "$ZIP_PATH" ]]; then
  echo "ERROR: ZIP not found or empty: $ZIP_PATH" >&2
  exit 2
fi

unzip -t "$ZIP_PATH" >/dev/null
CONTENTS="$(unzip -Z1 "$ZIP_PATH")"
grep -Fxq "libvulkan_freedreno.so" <<< "$CONTENTS"
grep -Fxq "meta.json" <<< "$CONTENTS"

TEMP_DIR="$(mktemp -d)"
trap 'rm -rf "$TEMP_DIR"' EXIT
unzip -q "$ZIP_PATH" -d "$TEMP_DIR"

python3 - "$TEMP_DIR/meta.json" <<'PY'
import json
import sys

with open(sys.argv[1], encoding="utf-8") as source:
    metadata = json.load(source)

required = ("schemaVersion", "name", "author", "vendor", "minApi", "libraryName", "driverVersion")
missing = [key for key in required if key not in metadata]
if missing:
    raise SystemExit("Metadata is missing required keys: " + ", ".join(missing))
if metadata["libraryName"] != "libvulkan_freedreno.so":
    raise SystemExit("Metadata libraryName does not match the packaged library.")
if metadata["schemaVersion"] != 1:
    raise SystemExit("Unsupported AdrenoTools metadata schemaVersion.")
if not isinstance(metadata["minApi"], int):
    raise SystemExit("Metadata minApi must be an integer.")
print("Metadata JSON: OK")
PY

if ! command -v readelf >/dev/null 2>&1; then
  echo "ERROR: readelf is required for ELF validation (install binutils)." >&2
  exit 2
fi

ELF_HEADER="$(readelf -h "$TEMP_DIR/libvulkan_freedreno.so")"
grep -Fq "ELF64" <<< "$ELF_HEADER"
grep -Fq "AArch64" <<< "$ELF_HEADER"
grep -Fq "DYN (Shared object file)" <<< "$ELF_HEADER"

(
  cd "$(dirname "$ZIP_PATH")"
  sha256sum -c "$(basename "$ZIP_PATH").sha256" --status
)
echo "Artifact validation passed: $ZIP_PATH"
