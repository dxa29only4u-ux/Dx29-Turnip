# Build environment

The build environment is not pinned yet.

Before implementation, select and document:
- Android NDK version;
- LLVM/Clang toolchain;
- Meson and Ninja versions;
- Python and host dependencies;
- Mesa commit and Android target ABI;
- Mesa build options for Freedreno/Turnip and Android Bionic.

Releases must use pinned versions. Do not assume that a successful Linux/glibc build can be loaded by an Android/Bionic process.
