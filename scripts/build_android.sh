#!/usr/bin/env bash
set -eo pipefail

ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
MESA_DIR="$ROOT_DIR/work/mesa"
BUILD_DIR="$ROOT_DIR/work/build-android-aarch64"
INSTALL_DIR="$ROOT_DIR/work/install-android-aarch64"
NDK_VERSION="${ANDROID_NDK_VERSION:-r29}"
DX29_BUILD_PROFILE="${DX29_BUILD_PROFILE:-baseline-api29}"
case "$DX29_BUILD_PROFILE" in
  baseline-api29|performance-api29-no-lto|a6xx-d32s8-narrow-api29|a6xx-profiled-autotune-api29|a6xx-profiled-preempt-api29|a6xx-profiled-imm-preempt-api29|turbo-a6xx-api29|turbo-a6xx-thinlto-api29|turbo-a6xx-thinlto-cortex-a76-api29|turbo-a6xx-thinlto-cortex-a76-no-preempt-api29|turbo-a6xx-thinlto-cortex-a76-no-preempt-depthonly-strip-api29|turbo-a6xx-thinlto-cortex-a76-no-preempt-depthonly-strip-cs-bo-trim-api29|turbo-a6xx-thinlto-cortex-a76-no-preempt-depthonly-strip-cs-bo-trim-serialized-nir-api29) PROFILE_COMPILE_API=29 ;;
  banners-standard-api34|performance-thinlto) PROFILE_COMPILE_API=34 ;;
  *)
    echo "ERROR: unsupported DX29_BUILD_PROFILE: $DX29_BUILD_PROFILE" >&2
    echo "Supported profiles: baseline-api29, banners-standard-api34, performance-thinlto, performance-api29-no-lto, a6xx-d32s8-narrow-api29, a6xx-profiled-autotune-api29, a6xx-profiled-preempt-api29, a6xx-profiled-imm-preempt-api29, turbo-a6xx-api29, turbo-a6xx-thinlto-api29, turbo-a6xx-thinlto-cortex-a76-api29, turbo-a6xx-thinlto-cortex-a76-no-preempt-api29, turbo-a6xx-thinlto-cortex-a76-no-preempt-depthonly-strip-api29, turbo-a6xx-thinlto-cortex-a76-no-preempt-depthonly-strip-cs-bo-trim-api29, turbo-a6xx-thinlto-cortex-a76-no-preempt-depthonly-strip-cs-bo-trim-serialized-nir-api29" >&2
    exit 2
    ;;
esac
COMPILE_API="${ANDROID_COMPILE_API:-$PROFILE_COMPILE_API}"
PLATFORM_SDK_VERSION="${ANDROID_PLATFORM_SDK_VERSION:-36}"
BUILD_JOBS="${BUILD_JOBS_OVERRIDE:-$(getconf _NPROCESSORS_ONLN 2>/dev/null || echo 2)}"

if [[ -n "$DX29_MESA_DIR" ]]; then MESA_DIR="$DX29_MESA_DIR"; fi
if [[ -n "$DX29_BUILD_DIR" ]]; then BUILD_DIR="$DX29_BUILD_DIR"; fi
if [[ -n "$DX29_INSTALL_DIR" ]]; then INSTALL_DIR="$DX29_INSTALL_DIR"; fi

if [[ ! -f "$MESA_DIR/meson.build" ]]; then
  echo "ERROR: Mesa source tree not found at $MESA_DIR. Run fetch_mesa.sh first." >&2
  exit 2
fi

if ! command -v meson >/dev/null 2>&1 || ! command -v ninja >/dev/null 2>&1; then
  echo "ERROR: Meson and Ninja must be installed and available in PATH." >&2
  exit 2
fi

if [[ -z "$MESA_COMMIT" || ! "$MESA_COMMIT" =~ ^[0-9a-f]{40}$ ]]; then
  echo "ERROR: MESA_COMMIT must be the exact 40-character Mesa SHA." >&2
  exit 2
fi

if [[ "$(git -C "$MESA_DIR" rev-parse HEAD)" != "$MESA_COMMIT" ]]; then
  echo "ERROR: Mesa checkout does not match MESA_COMMIT." >&2
  exit 1
fi

python3 "$ROOT_DIR/scripts/prepare_mesa_android.py" "$MESA_DIR" "$NDK_VERSION"

EXPECTED_NDK_REVISION="${ANDROID_NDK_EXPECTED_REVISION:-29.0.14206865}"
NDK_ARCHIVE_SHA1="87e2bb7e9be5d6a1c6cdf5ec40dd4e0c6d07c30b"
NDK_ROOT_CANDIDATE="${ANDROID_NDK_ROOT:-}"
if [[ -z "$NDK_ROOT_CANDIDATE" && -n "${ANDROID_SDK_ROOT:-}" ]]; then
  NDK_ROOT_CANDIDATE="$ANDROID_SDK_ROOT/ndk/$NDK_VERSION"
fi

read_ndk_revision() {
  local source_file="$1/source.properties"
  [[ -f "$source_file" ]] || return 1
  awk -F= '/^[[:space:]]*Pkg.Revision[[:space:]]*=/ {
    gsub(/[[:space:]]/, "", $2); print $2; exit
  }' "$source_file"
}

NDK_ROOT=""
if [[ -n "$NDK_ROOT_CANDIDATE" && -d "$NDK_ROOT_CANDIDATE" ]]; then
  CANDIDATE_REVISION="$(read_ndk_revision "$NDK_ROOT_CANDIDATE" || true)"
  if [[ "$CANDIDATE_REVISION" == "$EXPECTED_NDK_REVISION" ]]; then
    NDK_ROOT="$NDK_ROOT_CANDIDATE"
  else
    echo "Ignoring SDK NDK path: expected $EXPECTED_NDK_REVISION, found ${CANDIDATE_REVISION:-unknown}."
  fi
fi

if [[ -z "$NDK_ROOT" ]]; then
  NDK_ROOT="$ROOT_DIR/work/toolchains/android-ndk-$NDK_VERSION"
  CURRENT_REVISION="$(read_ndk_revision "$NDK_ROOT" || true)"
  if [[ "$CURRENT_REVISION" != "$EXPECTED_NDK_REVISION" ]]; then
    rm -rf "$NDK_ROOT"
    mkdir -p "$ROOT_DIR/work/toolchains"
    ARCHIVE="$ROOT_DIR/work/toolchains/android-ndk-$NDK_VERSION-linux.zip"
    URL="https://dl.google.com/android/repository/android-ndk-$NDK_VERSION-linux.zip"
    echo "Downloading official Android NDK $NDK_VERSION ($EXPECTED_NDK_REVISION)..."
    curl -fL --retry 3 --retry-delay 2 "$URL" -o "$ARCHIVE"
    echo "$NDK_ARCHIVE_SHA1  $ARCHIVE" | sha1sum -c -
    unzip -q -o "$ARCHIVE" -d "$ROOT_DIR/work/toolchains"
  fi
fi

ACTUAL_NDK_REVISION="$(read_ndk_revision "$NDK_ROOT" || true)"
if [[ "$ACTUAL_NDK_REVISION" != "$EXPECTED_NDK_REVISION" ]]; then
  echo "ERROR: selected NDK revision mismatch." >&2
  echo "Expected: $EXPECTED_NDK_REVISION" >&2
  echo "Actual:   ${ACTUAL_NDK_REVISION:-unknown}" >&2
  exit 1
fi
NDK_ROOT="$(cd "$NDK_ROOT" && pwd -P)"
printf 'NDK release: %s\nNDK revision: %s\nNDK root: %s\n' "$NDK_VERSION" "$ACTUAL_NDK_REVISION" "$NDK_ROOT" | tee "$ROOT_DIR/work/ndk-info.txt"

TOOLCHAIN="$NDK_ROOT/toolchains/llvm/prebuilt/linux-x86_64"
BIN="$TOOLCHAIN/bin"

for REQUIRED in "$BIN/clang" "$BIN/clang++" "$BIN/aarch64-linux-android$COMPILE_API-clang" "$BIN/aarch64-linux-android$COMPILE_API-clang++" "$BIN/llvm-ar" "$BIN/llvm-ranlib" "$BIN/llvm-strip" "$BIN/llvm-objdump" "$BIN/ld.lld"; do
  if [[ ! -x "$REQUIRED" ]]; then
    echo "ERROR: required NDK tool not found: $REQUIRED" >&2
    exit 1
  fi
done

mkdir -p "$ROOT_DIR/work/bin" "$ROOT_DIR/work/android-pkgconfig"
ln -sf "$BIN/clang" "$ROOT_DIR/work/bin/cc"
ln -sf "$BIN/clang++" "$ROOT_DIR/work/bin/c++"
export PATH="$ROOT_DIR/work/bin:$BIN:$PATH"
export CC=clang
export CXX=clang++
export AR=llvm-ar
export RANLIB=llvm-ranlib
export STRIP=llvm-strip
export OBJDUMP=llvm-objdump
export OBJCOPY=llvm-objcopy
export LDFLAGS="-fuse-ld=lld"
export CFLAGS="-D__ANDROID__ -Wno-error -Wno-deprecated-declarations -Wno-incompatible-pointer-types-discards-qualifiers -Wno-incompatible-pointer-types"
export CXXFLAGS="$CFLAGS"

# Keep ThinLTO isolated to its own Turbo experiment profile (API29).
# The known-good Turbo v0.1.1 build does not use LTO.
if [[ "$DX29_BUILD_PROFILE" == "turbo-a6xx-thinlto-api29" || "$DX29_BUILD_PROFILE" == "turbo-a6xx-thinlto-cortex-a76-api29" || "$DX29_BUILD_PROFILE" == "turbo-a6xx-thinlto-cortex-a76-no-preempt-api29" || "$DX29_BUILD_PROFILE" == "turbo-a6xx-thinlto-cortex-a76-no-preempt-depthonly-strip-api29" || "$DX29_BUILD_PROFILE" == "turbo-a6xx-thinlto-cortex-a76-no-preempt-depthonly-strip-cs-bo-trim-api29" || "$DX29_BUILD_PROFILE" == "turbo-a6xx-thinlto-cortex-a76-no-preempt-depthonly-strip-cs-bo-trim-serialized-nir-api29" || "$DX29_BUILD_PROFILE" == "performance-thinlto" ]]; then
  export LDFLAGS="-fuse-ld=lld -flto=thin"
  export CFLAGS="$CFLAGS -O3 -fno-plt -flto=thin"
  export CXXFLAGS="$CXXFLAGS -O3 -fno-plt -flto=thin"
elif [[ "$DX29_BUILD_PROFILE" == "performance-api29-no-lto" || "$DX29_BUILD_PROFILE" == "a6xx-d32s8-narrow-api29" || "$DX29_BUILD_PROFILE" == "a6xx-profiled-autotune-api29" || "$DX29_BUILD_PROFILE" == "a6xx-profiled-preempt-api29" || "$DX29_BUILD_PROFILE" == "a6xx-profiled-imm-preempt-api29" || "$DX29_BUILD_PROFILE" == "turbo-a6xx-api29" ]]; then
  export CFLAGS="$CFLAGS -O3 -fno-plt"
  export CXXFLAGS="$CXXFLAGS -O3 -fno-plt"
fi

# Tune instruction scheduling for Cortex-A76 without changing the generic AArch64 ISA target.
if [[ "$DX29_BUILD_PROFILE" == "turbo-a6xx-thinlto-cortex-a76-api29" || "$DX29_BUILD_PROFILE" == "turbo-a6xx-thinlto-cortex-a76-no-preempt-api29" || "$DX29_BUILD_PROFILE" == "turbo-a6xx-thinlto-cortex-a76-no-preempt-depthonly-strip-api29" || "$DX29_BUILD_PROFILE" == "turbo-a6xx-thinlto-cortex-a76-no-preempt-depthonly-strip-cs-bo-trim-api29" || "$DX29_BUILD_PROFILE" == "turbo-a6xx-thinlto-cortex-a76-no-preempt-depthonly-strip-cs-bo-trim-serialized-nir-api29" ]]; then
  export CFLAGS="$CFLAGS -mtune=cortex-a76"
  export CXXFLAGS="$CXXFLAGS -mtune=cortex-a76"
fi

mkdir -p "$ROOT_DIR/work"
{
  printf 'Build profile: %s\n' "$DX29_BUILD_PROFILE"
  printf 'Android compile API: %s\n' "$COMPILE_API"
  if [[ "$DX29_BUILD_PROFILE" == "turbo-a6xx-thinlto-cortex-a76-api29" || "$DX29_BUILD_PROFILE" == "turbo-a6xx-thinlto-cortex-a76-no-preempt-api29" || "$DX29_BUILD_PROFILE" == "turbo-a6xx-thinlto-cortex-a76-no-preempt-depthonly-strip-api29" || "$DX29_BUILD_PROFILE" == "turbo-a6xx-thinlto-cortex-a76-no-preempt-depthonly-strip-cs-bo-trim-api29" || "$DX29_BUILD_PROFILE" == "turbo-a6xx-thinlto-cortex-a76-no-preempt-depthonly-strip-cs-bo-trim-serialized-nir-api29" ]]; then
    printf 'CFLAGS additions: -O3 -fno-plt -flto=thin -mtune=cortex-a76\n'
    printf 'LDFLAGS additions: -flto=thin\n'
  elif [[ "$DX29_BUILD_PROFILE" == "turbo-a6xx-thinlto-api29" || "$DX29_BUILD_PROFILE" == "performance-thinlto" ]]; then
    printf 'CFLAGS additions: -O3 -fno-plt -flto=thin\n'
    printf 'LDFLAGS additions: -flto=thin\n'
  elif [[ "$DX29_BUILD_PROFILE" == "performance-api29-no-lto" || "$DX29_BUILD_PROFILE" == "a6xx-d32s8-narrow-api29" || "$DX29_BUILD_PROFILE" == "a6xx-profiled-autotune-api29" || "$DX29_BUILD_PROFILE" == "a6xx-profiled-preempt-api29" || "$DX29_BUILD_PROFILE" == "a6xx-profiled-imm-preempt-api29" || "$DX29_BUILD_PROFILE" == "turbo-a6xx-api29" ]]; then
    printf 'CFLAGS additions: -O3 -fno-plt\n'
    printf 'LDFLAGS additions: none\n'
  else
    printf 'Additional compiler optimization flags: none\n'
  fi
} | tee "$ROOT_DIR/work/build-profile.txt"

CROSS_FILE="$ROOT_DIR/work/android-aarch64.ini"
NATIVE_FILE="$ROOT_DIR/work/native-linux-x86_64.ini"

cat > "$CROSS_FILE" <<EOF
[constants]
ndk_path = '$BIN'

[binaries]
ar = ndk_path / 'llvm-ar'
c = [ndk_path / 'aarch64-linux-android$COMPILE_API-clang']
cpp = [ndk_path / 'aarch64-linux-android$COMPILE_API-clang++', '-fno-exceptions', '-fno-unwind-tables', '-fno-asynchronous-unwind-tables', '--start-no-unused-arguments', '-static-libstdc++', '--end-no-unused-arguments']
c_ld = ndk_path / 'ld.lld'
cpp_ld = ndk_path / 'ld.lld'
strip = ndk_path / 'llvm-strip'
pkg-config = ['env', 'PKG_CONFIG_LIBDIR=$ROOT_DIR/work/android-pkgconfig', '/usr/bin/pkg-config']

[host_machine]
system = 'android'
cpu_family = 'aarch64'
cpu = 'armv8'
endian = 'little'

[properties]
needs_exe_wrapper = true
EOF

# Meson cross files do not reliably inherit exported CFLAGS/CXXFLAGS/LDFLAGS.
# Apply the selected profile flags directly through built-in options.
if [[ "$DX29_BUILD_PROFILE" == "turbo-a6xx-thinlto-cortex-a76-api29" || "$DX29_BUILD_PROFILE" == "turbo-a6xx-thinlto-cortex-a76-no-preempt-api29" || "$DX29_BUILD_PROFILE" == "turbo-a6xx-thinlto-cortex-a76-no-preempt-depthonly-strip-api29" || "$DX29_BUILD_PROFILE" == "turbo-a6xx-thinlto-cortex-a76-no-preempt-depthonly-strip-cs-bo-trim-api29" || "$DX29_BUILD_PROFILE" == "turbo-a6xx-thinlto-cortex-a76-no-preempt-depthonly-strip-cs-bo-trim-serialized-nir-api29" ]]; then
cat >> "$CROSS_FILE" <<'EOF'
[built-in options]
c_args = ['-D__ANDROID__', '-Wno-error', '-Wno-deprecated-declarations', '-Wno-incompatible-pointer-types-discards-qualifiers', '-Wno-incompatible-pointer-types', '-O3', '-fno-plt', '-flto=thin', '-mtune=cortex-a76']
cpp_args = ['-D__ANDROID__', '-Wno-error', '-Wno-deprecated-declarations', '-Wno-incompatible-pointer-types-discards-qualifiers', '-Wno-incompatible-pointer-types', '-O3', '-fno-plt', '-flto=thin', '-mtune=cortex-a76']
c_link_args = ['-fuse-ld=lld', '-flto=thin']
cpp_link_args = ['-fuse-ld=lld', '-flto=thin']
EOF
fi


cat > "$NATIVE_FILE" <<EOF
[binaries]
c = 'clang'
cpp = 'clang++'
ar = 'llvm-ar'
strip = 'llvm-strip'
c_ld = 'ld.lld'
cpp_ld = 'ld.lld'

[build_machine]
system = 'linux'
cpu_family = 'x86_64'
cpu = 'x86_64'
endian = 'little'
EOF

rm -rf "$BUILD_DIR" "$INSTALL_DIR"
mkdir -p "$BUILD_DIR" "$INSTALL_DIR"

echo "Configuring Mesa Turnip for Android Bionic / ARM64 / KGSL..."
meson setup "$BUILD_DIR" "$MESA_DIR" \
  --cross-file "$CROSS_FILE" \
  --native-file "$NATIVE_FILE" \
  --prefix "$INSTALL_DIR" \
  --libdir lib \
  -Dbuildtype=release \
  -Dstrip=true \
  -Dplatforms=android \
  -Dplatform-sdk-version="$PLATFORM_SDK_VERSION" \
  -Dandroid-stub=true \
  -Dandroid-libbacktrace=disabled \
  -Degl=disabled \
  -Dgallium-drivers= \
  -Dvulkan-drivers=freedreno \
  -Dvulkan-beta=true \
  -Dfreedreno-kmds=kgsl \
  -Dvideo-codecs=

# Confirm Meson propagated the target tuning flag to actual compile commands.
if [[ "$DX29_BUILD_PROFILE" == "turbo-a6xx-thinlto-cortex-a76-api29" || "$DX29_BUILD_PROFILE" == "turbo-a6xx-thinlto-cortex-a76-no-preempt-api29" || "$DX29_BUILD_PROFILE" == "turbo-a6xx-thinlto-cortex-a76-no-preempt-depthonly-strip-api29" || "$DX29_BUILD_PROFILE" == "turbo-a6xx-thinlto-cortex-a76-no-preempt-depthonly-strip-cs-bo-trim-api29" || "$DX29_BUILD_PROFILE" == "turbo-a6xx-thinlto-cortex-a76-no-preempt-depthonly-strip-cs-bo-trim-serialized-nir-api29" ]]; then
  NINJA_COMMANDS="$ROOT_DIR/work/ninja-commands.txt"
  ninja -C "$BUILD_DIR" -t commands > "$NINJA_COMMANDS"
  if ! grep -F -- '-mtune=cortex-a76' "$NINJA_COMMANDS" > "$ROOT_DIR/work/cortex-a76-commands.txt"; then
    echo "ERROR: Cortex-A76 tuning flag was not found in any Ninja command." >&2
    exit 1
  fi
  if ! grep -F -- '-c' "$ROOT_DIR/work/cortex-a76-commands.txt" > /dev/null; then
    echo "ERROR: Cortex-A76 tuning flag was not found in a compile command." >&2
    exit 1
  fi
  if ! grep -F -- '-flto=thin' "$ROOT_DIR/work/cortex-a76-commands.txt" > /dev/null; then
    echo "ERROR: ThinLTO was not found alongside Cortex-A76 compile commands." >&2
    exit 1
  fi
  echo "Verified Cortex-A76 tuning and ThinLTO on target compile commands."
fi

meson compile -C "$BUILD_DIR" -j "$BUILD_JOBS"
meson install -C "$BUILD_DIR"

DRIVER="$INSTALL_DIR/lib/libvulkan_freedreno.so"
if [[ ! -s "$DRIVER" ]]; then
  echo "ERROR: expected driver library was not installed: $DRIVER" >&2
  exit 1
fi

echo "Android Turnip library built: $DRIVER"
