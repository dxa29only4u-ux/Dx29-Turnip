#!/usr/bin/env python3
"""Apply narrowly scoped Android NDK r29 compatibility edits to a Mesa checkout."""

from __future__ import annotations

import re
import sys
from pathlib import Path


def replace_if_present(path: Path, old: str, new: str, label: str, log: list[str]) -> None:
    if not path.is_file():
        raise SystemExit(f"ERROR: expected Mesa source file is missing: {path}")
    content = path.read_text(encoding="utf-8")
    count = content.count(old)
    if count:
        path.write_text(content.replace(old, new), encoding="utf-8")
        log.append(f"{label}: applied ({count} occurrence(s))")
    else:
        log.append(f"{label}: source pattern not present; no edit made")


def main() -> int:
    if len(sys.argv) != 3:
        raise SystemExit("Usage: prepare_mesa_android.py MESA_SOURCE NDK_VERSION")

    mesa = Path(sys.argv[1]).resolve()
    ndk_version = sys.argv[2]
    log: list[str] = []

    if ndk_version != "r29":
        log.append(f"NDK {ndk_version}: no r29 compatibility edits requested")
    else:
        replace_if_present(
            mesa / "include/android_stub/cutils/native_handle.h",
            "typedef const native_handle_t* buffer_handle_t;",
            "typedef void* buffer_handle_t;",
            "native_handle buffer_handle typedef",
            log,
        )
        replace_if_present(
            mesa / "src/util/u_gralloc/u_gralloc_fallback.c",
            ", hnd->handle",
            ", (void *)hnd->handle",
            "fallback gralloc handle cast",
            log,
        )

        vk_android = mesa / "src/vulkan/runtime/vk_android.c"
        if not vk_android.is_file():
            raise SystemExit(f"ERROR: expected Mesa source file is missing: {vk_android}")
        content = vk_android.read_text(encoding="utf-8")
        pattern = re.compile(r"([a-z_]+)->handle->")
        content, count = pattern.subn(r"((const native_handle_t *)\1->handle)->", content)
        if count:
            vk_android.write_text(content, encoding="utf-8")
            log.append(f"Vulkan Android native handle cast: applied ({count} occurrence(s))")
        else:
            log.append("Vulkan Android native handle cast: source pattern not present; no edit made")

    for line in log:
        print(line)

    log_path = mesa.parent / "ndk-r29-compat.log"
    log_path.write_text("\n".join(log) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
