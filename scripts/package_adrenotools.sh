#!/usr/bin/env bash
set -eo pipefail

ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
MESA_DIR="$ROOT_DIR/work/mesa"
INSTALL_DIR="$ROOT_DIR/work/install-android-aarch64"
DIST_DIR="$ROOT_DIR/dist"
ANDROID_MIN_API="${ANDROID_MIN_API:-29}"
ANDROID_NDK_VERSION="${ANDROID_NDK_VERSION:-r29}"
ANDROID_PLATFORM_SDK_VERSION="${ANDROID_PLATFORM_SDK_VERSION:-36}"
DX29_BUILD_PROFILE="${DX29_BUILD_PROFILE:-baseline-api29}"

case "$DX29_BUILD_PROFILE" in
  baseline-api29|performance-api29-no-lto|a6xx-d32s8-narrow-api29|a6xx-profiled-autotune-api29|a6xx-profiled-preempt-api29|a6xx-profiled-imm-preempt-api29|turbo-a6xx-api29|turbo-a6xx-thinlto-api29|turbo-a6xx-thinlto-cortex-a76-api29|turbo-a6xx-thinlto-cortex-a76-no-preempt-api29|turbo-a6xx-thinlto-cortex-a76-no-preempt-depthonly-strip-api29|turbo-a6xx-thinlto-cortex-a76-no-preempt-depthonly-strip-cs-bo-trim-api29|turbo-a6xx-thinlto-cortex-a76-no-preempt-depthonly-strip-cs-bo-trim-serialized-nir-api29) PROFILE_COMPILE_API=29 ;;
  banners-standard-api34|performance-thinlto) PROFILE_COMPILE_API=34 ;;
  *)
    echo "ERROR: unsupported DX29_BUILD_PROFILE: $DX29_BUILD_PROFILE" >&2
    exit 2
    ;;
esac
ANDROID_COMPILE_API="${ANDROID_COMPILE_API:-$PROFILE_COMPILE_API}"

if [[ -n "$DX29_MESA_DIR" ]]; then MESA_DIR="$DX29_MESA_DIR"; fi
if [[ -n "$DX29_INSTALL_DIR" ]]; then INSTALL_DIR="$DX29_INSTALL_DIR"; fi
if [[ -n "$DX29_DIST_DIR" ]]; then DIST_DIR="$DX29_DIST_DIR"; fi

DRIVER="$INSTALL_DIR/lib/libvulkan_freedreno.so"
if [[ ! -s "$DRIVER" ]]; then
  echo "ERROR: built driver not found: $DRIVER" >&2
  exit 2
fi

if [[ -z "$MESA_COMMIT" || ! "$MESA_COMMIT" =~ ^[0-9a-f]{40}$ ]]; then
  echo "ERROR: MESA_COMMIT must be the exact 40-character Mesa SHA." >&2
  exit 2
fi

ACTUAL_COMMIT="$(git -C "$MESA_DIR" rev-parse HEAD)"
if [[ "$ACTUAL_COMMIT" != "$MESA_COMMIT" ]]; then
  echo "ERROR: Mesa checkout does not match MESA_COMMIT." >&2
  exit 1
fi

MESA_VERSION="$(head -n 1 "$MESA_DIR/VERSION" 2>/dev/null || echo unknown)"
SHORT_COMMIT="$(git -C "$MESA_DIR" rev-parse --short=12 HEAD)"
ZIP_NAME="Dx29-Turnip-$MESA_VERSION-$SHORT_COMMIT-android-arm64-$DX29_BUILD_PROFILE.zip"
if [[ "$DX29_BUILD_PROFILE" == "turbo-a6xx-thinlto-api29" ]]; then
  ZIP_NAME="Dx29-Turnip-Turbo-v0.1.1-ThinLTO-API29-Experiment.zip"
elif [[ "$DX29_BUILD_PROFILE" == "turbo-a6xx-thinlto-cortex-a76-no-preempt-api29" ]]; then
  ZIP_NAME="Dx29-Turnip-Turbo-v0.1.1-ThinLTO-A6xx-Loop40-Suballoc-Cortex-A76-No-Preempt-Experiment.zip"
elif [[ "$DX29_BUILD_PROFILE" == "turbo-a6xx-thinlto-cortex-a76-no-preempt-depthonly-strip-api29" ]]; then
  ZIP_NAME="Dx29-Turnip-Turbo-v0.1.1-ThinLTO-A6xx-Loop40-Suballoc-Cortex-A76-No-Preempt-DepthOnly-Strip-Experiment.zip"
elif [[ "$DX29_BUILD_PROFILE" == "turbo-a6xx-thinlto-cortex-a76-no-preempt-depthonly-strip-cs-bo-trim-api29" ]]; then
  ZIP_NAME="Dx29-Turnip-Turbo-v0.1.1-ThinLTO-A6xx-Loop40-Suballoc-Cortex-A76-No-Preempt-DepthOnly-Strip-CS-BO-Trim-Experiment.zip"
elif [[ "$DX29_BUILD_PROFILE" == "turbo-a6xx-thinlto-cortex-a76-no-preempt-depthonly-strip-cs-bo-trim-serialized-nir-api29" ]]; then
  ZIP_NAME="Dx29-Turnip-Turbo-v0.1.1-ThinLTO-A6xx-Loop40-Suballoc-Cortex-A76-No-Preempt-DepthOnly-Strip-CS-BO-Trim-Serialized-Retained-NIR-Experiment.zip"
elif [[ "$DX29_BUILD_PROFILE" == "turbo-a6xx-thinlto-cortex-a76-api29" ]]; then
  ZIP_NAME="Dx29-Turnip-Turbo-v0.1.1-ThinLTO-A6xx-Loop40-Suballoc-Cortex-A76-Experiment.zip"
fi
if [[ "$GITHUB_REF" == "refs/heads/turbo/a6xx-thinlto-loop48-experiment" ]]; then
  ZIP_NAME="Dx29-Turnip-Turbo-v0.1.1-ThinLTO-A6xx-Loop48-Experiment.zip"
fi
if [[ "$GITHUB_REF" == "refs/heads/turbo/a6xx-thinlto-loop48-suballoc-experiment" ]]; then
  ZIP_NAME="Dx29-Turnip-Turbo-v0.1.1-ThinLTO-A6xx-Loop48-Suballoc-Experiment.zip"
fi
if [[ "$GITHUB_REF" == "refs/heads/turbo/a6xx-thinlto-loop40-suballoc-experiment" ]]; then
  ZIP_NAME="Dx29-Turnip-Turbo-v0.1.1-ThinLTO-A6xx-Loop40-Suballoc-Experiment.zip"
fi

mkdir -p "$DIST_DIR"
STAGE_DIR="$(mktemp -d)"
trap 'rm -rf "$STAGE_DIR"' EXIT
cp "$DRIVER" "$STAGE_DIR/libvulkan_freedreno.so"

export DX29_META_NAME="Dx29 Turnip Mesa $MESA_VERSION ($DX29_BUILD_PROFILE)"
if [[ "$DX29_BUILD_PROFILE" == "turbo-a6xx-thinlto-cortex-a76-no-preempt-depthonly-strip-api29" ]]; then
  export DX29_META_NAME="Dx29 Turnip Turbo v0.1.1 + ThinLTO + A6xx Loop40 + Suballoc Trim + Cortex-A76 (No Preempt + A6xx Depth-Only Strip)"
  export DX29_META_DESCRIPTION="Experimental A/B candidate based on the Cortex-A76 Loop40 + Suballoc No-Preempt build. Adds one A6xx-only shader transform: in pipelines without a fragment shader, remove unconsumed pre-raster varying stores and run dead-code elimination. Position, point size, clip/cull distances, layer, viewport, primitive shading rate, clip vertex and view index are preserved. Pipeline libraries and transform-feedback shaders are skipped. No GMEM estimator, synchronization, or compiler-flag changes. Runtime validation pending."
elif [[ "$DX29_BUILD_PROFILE" == "turbo-a6xx-thinlto-cortex-a76-no-preempt-depthonly-strip-cs-bo-trim-api29" ]]; then
  export DX29_META_NAME="Dx29 Turnip Turbo v0.1.1 + ThinLTO + A6xx Loop40 + Suballoc Trim + Cortex-A76 (No Preempt + Depth-Only Strip + CS BO Trim)"
  export DX29_META_DESCRIPTION="Experimental combined candidate based on the Cortex-A76 No-Preempt + A6xx Depth-Only Strip profile. Adds command-stream BO retention trimming: after reset, release the last read-only BO only when recent usage can be measured safely and its capacity exceeds four times that usage; size the next BO from the recent usage. This targets excessive retained command-stream memory in apps that recycle command buffers. It does not change draw packets, GMEM/SYSMEM selection, or shader code. Runtime validation pending."
elif [[ "$DX29_BUILD_PROFILE" == "turbo-a6xx-thinlto-cortex-a76-no-preempt-depthonly-strip-cs-bo-trim-serialized-nir-api29" ]]; then
  export DX29_META_NAME="Dx29 Turnip Turbo v0.1.1 + ThinLTO + A6xx Loop40 + Suballoc + Cortex-A76 (No Preempt + DepthOnly Strip + CS BO Trim + Serialized Retained NIR)"
  export DX29_META_DESCRIPTION="Experimental combined candidate based on Cortex-A76 No-Preempt + DepthOnly Strip + CS BO Trim. Keeps retained post-link NIR for graphics pipeline libraries as one serialized blob per shader stage rather than a live ralloc tree, and deserializes it only when a later link-time-optimized pipeline consumes the library. This targets host-memory and mapping overhead during pipeline-library retention/pre-warming. It only affects applications that use RETAIN_LINK_TIME_OPTIMIZATION_INFO; it is not an FPS claim. Runtime validation pending."

elif [[ "$DX29_BUILD_PROFILE" == "turbo-a6xx-thinlto-api29" ]]; then
  export DX29_META_NAME="Dx29 Turnip Turbo v0.1.1 + ThinLTO (API29 experiment)"
  export DX29_META_DESCRIPTION="Experimental build based on the tested Dx29-Turnip-Turbo-v0.1.1 source patch stack with ThinLTO (-O3, -fno-plt, -flto=thin), plus an A6xx-only increase of NIR aggressive loop-unroll budget from 40 to 48. Regular unroll budget and other GPU generations remain unchanged. The public Turbo v0.1.1 package remains unchanged. Runtime validation pending."
elif [[ "$DX29_BUILD_PROFILE" == "turbo-a6xx-thinlto-cortex-a76-no-preempt-api29" ]]; then
  export DX29_META_NAME="Dx29 Turnip Turbo v0.1.1 + ThinLTO + A6xx Loop40 + Suballoc Trim + Cortex-A76 (No Preempt)"
  export DX29_META_DESCRIPTION="Experimental A/B candidate based on the Cortex-A76 Loop40 + Suballoc build. Keeps ThinLTO API29, -mtune=cortex-a76, MR 46926 D32S8 narrowing, PROFILED_IMM autotuning, the vertex-uniform NIR change, A6xx Loop40 and pipeline/shader suballocation trim. It omits Dx29's default PREEMPT_OPTIMIZE patch so render-pass throughput can be compared without that latency mitigation; explicit application/loader autotune flags may still override Mesa behavior. Generic AArch64 ISA target retained. Runtime validation pending."
elif [[ "$DX29_BUILD_PROFILE" == "turbo-a6xx-thinlto-cortex-a76-api29" ]]; then
  export DX29_META_NAME="Dx29 Turnip Turbo v0.1.1 + ThinLTO + A6xx Loop40 + Suballoc Trim + Cortex-A76"
  export DX29_META_DESCRIPTION="Experimental build based on the selected Loop40 + Suballoc baseline: ThinLTO API29, A6xx aggressive NIR loop-unroll budget 40 (regular limit 32), pipeline/shader command-stream suballocation trim, and -mtune=cortex-a76 for C/C++ instruction scheduling. The generic AArch64 ISA target is retained; no -mcpu or raised -march is used. Runtime validation pending."
elif [[ "$DX29_BUILD_PROFILE" == "turbo-a6xx-api29" ]];then
  export DX29_META_NAME="Dx29 Turnip Mesa $MESA_VERSION (Turbo A6xx API29)"
  export DX29_META_DESCRIPTION="Experimental A6xx Turbo candidate based on the tested Dx29 Profiled IMM + Preemption API29 profile. Adds a vertex-stage NIR change that keeps uniform math out of the single-thread preamble while retaining preamble optimization for non-vertex stages. The public Faux123 v1.3.1 release notes do not publish the original patch series; this is an independently reviewed source reimplementation. A separate A6xx small-loop layout optimization is intentionally not included without source-level evidence. Compiler API 29, -O3 and -fno-plt without LTO. Runtime validation pending."
elif [[ "$DX29_BUILD_PROFILE" == "a6xx-profiled-imm-preempt-api29" ]]; then
  export DX29_META_NAME="Dx29 Turnip Mesa $MESA_VERSION (A6xx Profiled IMM + Preemption API29)"
  export DX29_META_DESCRIPTION="Experimental A6xx-only profile: Mesa MR 46926 D32S8 narrowing, profiled-immediate GMEM/SYSMEM autotuning, and adaptive preemption-latency mitigation. Each render pass is profiled for its first few instances before the chosen mode is retained. Explicit app/drirc autotune selection takes precedence. Compiler API 29, -O3 and -fno-plt without LTO. Physical-device validation pending."
elif [[ "$DX29_BUILD_PROFILE" == "a6xx-profiled-preempt-api29" ]]; then
  export DX29_META_NAME="Dx29 Turnip Mesa $MESA_VERSION (A6xx Profiled Autotune + Preemption API29)"
  export DX29_META_DESCRIPTION="Experimental A6xx-only profile: Mesa MR 46926 D32S8 narrowing, profiled GMEM/SYSMEM autotuning, and adaptive preemption-latency mitigation. The preemption flag is enabled only when no explicit TU_AUTOTUNE_FLAGS value is supplied and is masked when the GPU lacks required counter support. Explicit app/loader settings take precedence. Compiler API 29, -O3 and -fno-plt without LTO. Physical-device validation pending."
elif [[ "$DX29_BUILD_PROFILE" == "a6xx-profiled-autotune-api29" ]]; then
  export DX29_META_NAME="Dx29 Turnip Mesa $MESA_VERSION (A6xx Profiled Autotune API29)"
  export DX29_META_DESCRIPTION="Experimental A6xx-only Turnip profile: keeps Mesa MR 46926 D32S8 narrowing and uses the profiled GMEM/SYSMEM autotuner by default on Adreno 6xx. Explicit TU_AUTOTUNE_ALGO or drirc selections take precedence; A7xx+ behavior is unchanged. Compiler API 29, -O3 and -fno-plt without LTO. Profiled mode can increase FPS variance; physical-device validation pending."
elif [[ "$DX29_BUILD_PROFILE" == "a6xx-d32s8-narrow-api29" ]]; then
  export DX29_META_NAME="Dx29 Turnip Mesa $MESA_VERSION (A6xx D32S8 Narrow API29)"
  export DX29_META_DESCRIPTION="Experimental Adreno 6xx Turnip profile: Mesa MR 46926 narrows the D32S8 LATE_Z workaround to draws with stencil testing enabled. Compiler API 29, -O3 and -fno-plt without LTO. A630/A650 safety workaround retained; device validation pending."
elif [[ "$DX29_BUILD_PROFILE" == "performance-api29-no-lto" ]]; then
  export DX29_META_DESCRIPTION="Experimental Android ARM64 KGSL Turnip performance profile: compiler API 29, -O3 and -fno-plt without LTO. Mesa commit $SHORT_COMMIT; device validation pending."
elif [[ "$DX29_BUILD_PROFILE" == "performance-thinlto" ]]; then
  export DX29_META_DESCRIPTION="Experimental Android ARM64 KGSL Turnip performance profile: -O3, -fno-plt and ThinLTO. Mesa commit $SHORT_COMMIT; device validation pending."
elif [[ "$DX29_BUILD_PROFILE" == "banners-standard-api34" ]]; then
  export DX29_META_DESCRIPTION="Android ARM64 KGSL Turnip build matching the Banners Standard compiler target API 34; no ThinLTO flags. Mesa commit $SHORT_COMMIT; device validation pending."
else
  export DX29_META_DESCRIPTION="Android ARM64 KGSL Turnip baseline build using compiler target API 29. Mesa commit $SHORT_COMMIT; device validation pending."
fi
if [[ "$GITHUB_REF" == "refs/heads/turbo/a6xx-thinlto-loop48-suballoc-experiment" ]]; then
  export DX29_META_NAME="Dx29 Turnip Turbo v0.1.1 + ThinLTO + A6xx Loop48 + Suballoc Trim"
  export DX29_META_DESCRIPTION="Experimental build based on the user-selected ThinLTO + A6xx Loop48 baseline. Adds a source-checked Turnip pipeline/shader command-stream suballocation trim adapted from Droid-Deck Drivers PR #29. It makes unused tail space reusable where safe and aligns variable-count descriptor accounting; A6xx load-state CS reservations are preserved. This targets memory allocation footprint and pipeline creation, not a promised FPS uplift. Adreno 618 runtime validation pending."
fi
if [[ "$GITHUB_REF" == "refs/heads/turbo/a6xx-thinlto-loop40-suballoc-experiment" ]]; then
  export DX29_META_NAME="Dx29 Turnip Turbo v0.1.1 + ThinLTO + A6xx Loop40 + Suballoc Trim"
  export DX29_META_DESCRIPTION="Experimental build based on ThinLTO API29 and Turbo v0.1.1, with the A6xx aggressive NIR loop-unroll budget set to 40 (regular limit 32), plus source-checked pipeline/shader suballocation trimming adapted from Droid-Deck Drivers PR #29. The Loop48 override is omitted. Adreno 618 runtime validation pending."
fi
export DX29_META_AUTHOR="dxa29only4u"
export DX29_META_MIN_API="$ANDROID_MIN_API"
export DX29_MESA_SOURCE="$MESA_DIR"

python3 - "$STAGE_DIR/meta.json" <<'PY'
import json
import os
import re
import sys
from pathlib import Path

mesa = Path(os.environ["DX29_MESA_SOURCE"])
mesa_version = (mesa / "VERSION").read_text(encoding="utf-8").splitlines()[0]
vulkan_header = (mesa / "include/vulkan/vulkan_core.h").read_text(encoding="utf-8")
patch_match = re.search(r"^#define\s+VK_HEADER_VERSION\s+(\d+)", vulkan_header, re.M)
patch = patch_match.group(1) if patch_match else None

device_source = mesa / "src/freedreno/vulkan/tu_device.cc"
device_text = device_source.read_text(encoding="utf-8") if device_source.exists() else ""
minor_match = re.search(
    r"#define\s+TU_API_VERSION\s+VK_MAKE_VERSION\(\s*\d+\s*,\s*(\d+)",
    device_text,
)
minor = minor_match.group(1) if minor_match else None

if minor and patch:
    driver_version = f"Vulkan 1.{minor}.{patch}"
else:
    driver_version = f"Mesa {mesa_version}"

metadata = {
    "schemaVersion": 1,
    "name": os.environ["DX29_META_NAME"],
    "description": os.environ["DX29_META_DESCRIPTION"],
    "author": os.environ["DX29_META_AUTHOR"],
    "packageVersion": "1",
    "vendor": "Mesa",
    "driverVersion": driver_version,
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

PATCH_MANIFEST_SHA256="$(sha256sum "$ROOT_DIR/patches/series.txt" | awk '{print $1}')"
{
  cat <<EOF
Project: Dx29-Turnip
Build profile: $DX29_BUILD_PROFILE
Mesa repository: https://gitlab.freedesktop.org/mesa/mesa
Mesa version: $MESA_VERSION
Mesa commit: $ACTUAL_COMMIT
Patch manifest SHA-256: $PATCH_MANIFEST_SHA256
Target: Android Bionic / arm64-v8a / KGSL
Android NDK release: $ANDROID_NDK_VERSION
Android NDK revision: $(awk -F': ' '/^NDK revision:/ {print $2}' "$ROOT_DIR/work/ndk-info.txt" 2>/dev/null || echo unknown)
Android compiler API: $ANDROID_COMPILE_API
Android minimum API metadata: $ANDROID_MIN_API
Compiler optimization additions: $([[ "$DX29_BUILD_PROFILE" == "performance-thinlto" || "$DX29_BUILD_PROFILE" == "turbo-a6xx-thinlto-api29" || "$DX29_BUILD_PROFILE" == "turbo-a6xx-thinlto-cortex-a76-api29" || "$DX29_BUILD_PROFILE" == "turbo-a6xx-thinlto-cortex-a76-no-preempt-api29" || "$DX29_BUILD_PROFILE" == "turbo-a6xx-thinlto-cortex-a76-no-preempt-depthonly-strip-api29" || "$DX29_BUILD_PROFILE" == "turbo-a6xx-thinlto-cortex-a76-no-preempt-depthonly-strip-cs-bo-trim-api29" || "$DX29_BUILD_PROFILE" == "turbo-a6xx-thinlto-cortex-a76-no-preempt-depthonly-strip-cs-bo-trim-serialized-nir-api29" ]] && [[ "$DX29_BUILD_PROFILE" == "turbo-a6xx-thinlto-cortex-a76-api29" || "$DX29_BUILD_PROFILE" == "turbo-a6xx-thinlto-cortex-a76-no-preempt-api29" || "$DX29_BUILD_PROFILE" == "turbo-a6xx-thinlto-cortex-a76-no-preempt-depthonly-strip-api29" || "$DX29_BUILD_PROFILE" == "turbo-a6xx-thinlto-cortex-a76-no-preempt-depthonly-strip-cs-bo-trim-api29" || "$DX29_BUILD_PROFILE" == "turbo-a6xx-thinlto-cortex-a76-no-preempt-depthonly-strip-cs-bo-trim-serialized-nir-api29" ]] && echo "-O3 -fno-plt -flto=thin -mtune=cortex-a76" || [[ "$DX29_BUILD_PROFILE" == "performance-thinlto" || "$DX29_BUILD_PROFILE" == "turbo-a6xx-thinlto-api29" ]] && echo "-O3 -fno-plt -flto=thin" || [[ "$DX29_BUILD_PROFILE" == "performance-api29-no-lto" || "$DX29_BUILD_PROFILE" == "a6xx-d32s8-narrow-api29" || "$DX29_BUILD_PROFILE" == "a6xx-profiled-autotune-api29" || "$DX29_BUILD_PROFILE" == "a6xx-profiled-preempt-api29" || "$DX29_BUILD_PROFILE" == "a6xx-profiled-imm-preempt-api29" || "$DX29_BUILD_PROFILE" == "turbo-a6xx-api29" ]] && echo "-O3 -fno-plt" || echo "none")
Linker optimization additions: $([[ "$DX29_BUILD_PROFILE" == "performance-thinlto" || "$DX29_BUILD_PROFILE" == "turbo-a6xx-thinlto-api29" || "$DX29_BUILD_PROFILE" == "turbo-a6xx-thinlto-cortex-a76-api29" || "$DX29_BUILD_PROFILE" == "turbo-a6xx-thinlto-cortex-a76-no-preempt-api29" || "$DX29_BUILD_PROFILE" == "turbo-a6xx-thinlto-cortex-a76-no-preempt-depthonly-strip-api29" || "$DX29_BUILD_PROFILE" == "turbo-a6xx-thinlto-cortex-a76-no-preempt-depthonly-strip-cs-bo-trim-api29" || "$DX29_BUILD_PROFILE" == "turbo-a6xx-thinlto-cortex-a76-no-preempt-depthonly-strip-cs-bo-trim-serialized-nir-api29" ]] && echo "-flto=thin" || echo "none")
Platform SDK: $ANDROID_PLATFORM_SDK_VERSION
Clang: $(clang --version | head -n 1)
Meson: $(meson --version)
Ninja: $(ninja --version)
Build status: compiled; static artifact validation passed; device runtime validation pending
Patch entries:
EOF
  sed '/^[[:space:]]*#/d; /^[[:space:]]*$/d' "$ROOT_DIR/patches/series.txt" | sed 's/^/  /'
  printf '\nNDK compatibility preparation:\n'
  if [[ -f "$(dirname "$MESA_DIR")/ndk-r29-compat.log" ]]; then
    sed 's/^/  /' "$(dirname "$MESA_DIR")/ndk-r29-compat.log"
  else
    printf '  No compatibility log found.\n'
  fi
} > "$DIST_DIR/$ZIP_NAME.build-info.txt"

(
  cd "$DIST_DIR"
  sha256sum "$ZIP_NAME" > "$ZIP_NAME.sha256"
)

echo "Package created: $DIST_DIR/$ZIP_NAME"
