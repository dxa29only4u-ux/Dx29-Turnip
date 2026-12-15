#!/usr/bin/env bash
set -eo pipefail

ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
MESA_DIR="$ROOT_DIR/work/mesa"
MESA_REPO="https://gitlab.freedesktop.org/mesa/mesa"

if [[ -n "$DX29_MESA_DIR" ]]; then MESA_DIR="$DX29_MESA_DIR"; fi
if [[ -n "$MESA_REPO_OVERRIDE" ]]; then MESA_REPO="$MESA_REPO_OVERRIDE"; fi

if [[ -z "$MESA_COMMIT" ]]; then
  echo "ERROR: MESA_COMMIT is required (full 40-character commit SHA)." >&2
  exit 2
fi

if ! [[ "$MESA_COMMIT" =~ ^[0-9a-f]{40}$ ]]; then
  echo "ERROR: MESA_COMMIT must be a full 40-character lowercase hexadecimal SHA." >&2
  exit 2
fi

mkdir -p "$(dirname "$MESA_DIR")"

if [[ ! -d "$MESA_DIR/.git" ]]; then
  git init "$MESA_DIR"
  git -C "$MESA_DIR" remote add origin "$MESA_REPO"
else
  git -C "$MESA_DIR" remote set-url origin "$MESA_REPO"
fi

git -C "$MESA_DIR" fetch --no-tags --depth=1 origin "$MESA_COMMIT"
git -C "$MESA_DIR" reset --hard FETCH_HEAD
git -C "$MESA_DIR" clean -fdx

ACTUAL_COMMIT="$(git -C "$MESA_DIR" rev-parse HEAD)"
if [[ "$ACTUAL_COMMIT" != "$MESA_COMMIT" ]]; then
  echo "ERROR: fetched commit does not match requested SHA." >&2
  echo "Expected: $MESA_COMMIT" >&2
  echo "Actual:   $ACTUAL_COMMIT" >&2
  exit 1
fi

echo "Mesa source ready: $ACTUAL_COMMIT"
