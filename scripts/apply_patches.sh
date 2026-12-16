#!/usr/bin/env bash
set -eo pipefail

ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
MESA_DIR="$ROOT_DIR/work/mesa"
PATCH_SERIES="$ROOT_DIR/patches/series.txt"
APPLIED_LOG="$ROOT_DIR/work/applied-patches.txt"

if [[ -n "$DX29_MESA_DIR" ]]; then MESA_DIR="$DX29_MESA_DIR"; fi

if [[ ! -d "$MESA_DIR/.git" ]]; then
  echo "ERROR: Mesa checkout not found at $MESA_DIR. Run fetch_mesa.sh first." >&2
  exit 2
fi

if [[ ! -f "$PATCH_SERIES" ]]; then
  echo "ERROR: missing patch manifest: $PATCH_SERIES" >&2
  exit 2
fi

# v3 verifies Mesa's built-in IR3 phi-chain fix instead of applying a duplicate patch.
if [[ "${GITHUB_REF:-}" == "refs/heads/turbo/a6xx-thinlto-loop40-suballoc-cortex-a76-no-preempt-fpsdrop-stack-v3-phi-chain" || "${GITHUB_REF:-}" == "refs/heads/turbo/a6xx-thinlto-loop40-suballoc-cortex-a76-no-preempt-fpsdrop-stack-v4-kgl-submit-membudget-zmutable" ]]; then
  PHI_SOURCE="$MESA_DIR/src/freedreno/ir3/ir3_array_to_ssa.c"
  if [[ ! -f "$PHI_SOURCE" ]] || ! grep -Fq 'while (reg && reg->instr->opc == OPC_META_PHI && reg->instr->data != reg)' "$PHI_SOURCE"; then
    echo "ERROR: v3 requires the IR3 trivial phi-chain fix already present in the pinned Mesa source." >&2
    exit 1
  fi
  echo "IR3 trivial phi-chain fix is already present in Mesa; no duplicate patch required."
fi


mkdir -p "$(dirname "$APPLIED_LOG")"
: > "$APPLIED_LOG"

while IFS= read -r PATCH_PATH || [[ -n "$PATCH_PATH" ]]; do
  [[ "$PATCH_PATH" =~ ^[[:space:]]*(#|$) ]] && continue

  PATCH_FILE="$ROOT_DIR/$PATCH_PATH"
  if [[ ! -f "$PATCH_FILE" ]]; then
    echo "ERROR: patch listed in series.txt was not found: $PATCH_PATH" >&2
    exit 1
  fi

  case "$PATCH_FILE" in
    *.patch)
      if ! git -C "$MESA_DIR" apply --check "$PATCH_FILE"; then
        echo "ERROR: patch does not apply cleanly: $PATCH_PATH" >&2
        echo "Already-applied patches are treated as errors; do not ignore this failure." >&2
        exit 1
      fi
      git -C "$MESA_DIR" apply "$PATCH_FILE"
      ;;
    *.py)
      (cd "$MESA_DIR" && python3 "$PATCH_FILE")
      ;;
    *)
      echo "ERROR: unsupported patch type: $PATCH_PATH (expected .patch or .py)" >&2
      exit 1
      ;;
  esac

  printf '%s\n' "$PATCH_PATH" | tee -a "$APPLIED_LOG"
done < "$PATCH_SERIES"

echo "Patch series applied. Count: $(wc -l < "$APPLIED_LOG" | tr -d ' ')"
