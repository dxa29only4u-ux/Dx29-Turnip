#!/usr/bin/env bash
set -eo pipefail

ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
MESA_DIR="$ROOT_DIR/work/mesa"
BUILD_DIR="$ROOT_DIR/work/build-android-aarch64"
INSTALL_DIR="$ROOT_DIR/work/install-android-aarch64"
NDK_VERSION="${ANDROID_NDK_VERSION:-r29}"
COMPILE_API="${ANDROID_COMPILE_API:-34}"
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

NDK_ROOT="$ANDROID_NDK_ROOT"
if [[ -z "$NDK_ROOT" && -n "$ANDROID_SDK_ROOT" && -d "$ANDROID_SDK_ROOT/ndk/$NDK_VERSION" ]]; then
  NDK_ROOT="$ANDROID_SDK_ROOT/ndk/$NDK_VERSION"
fi

if [[ -z "$NDK_ROOT" ]]; then
  NDK_ROOT="$ROOT_DIR/work/toolchains/android-ndk-$NDK_VERSION"
  if [[ ! -x "$NDK_ROOT/toolchains/llvm/prebuilt/linux-x86_64/bin/clang" ]]; then
    mkdir -p "$ROOT_DIR/work/toolchains"
    ARCHIVE="$ROOT_DIR/work/toolchains/android-ndk-$NDK_VERSION-linux.zip"
    URL="https://dl.google.com/android/repository/android-ndk-$NDK_VERSION-linux.zip"
    echo "Downloading Android NDK $NDK_VERSION..."
    curl -fL --retry 3 --retry-delay 2 "$URL" -o "$ARCHIVE"
    unzip -q -o "$ARCHIVE" -d "$ROOT_DIR/work/toolchains"
  fi
fi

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

meson compile -C "$BUILD_DIR" -j "$BUILD_JOBS"
meson install -C "$BUILD_DIR"

DRIVER="$INSTALL_DIR/lib/libvulkan_freedreno.so"
if [[ ! -s "$DRIVER" ]]; then
  echo "ERROR: expected driver library was not installed: $DRIVER" >&2
  exit 1
fi

echo "Android Turnip library built: $DRIVER"
