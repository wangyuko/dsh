#!/usr/bin/env bash
# Only reuse the independently built 0.3.12 libraries while the native inputs match.
set -euo pipefail
inputs="$(git ls-tree -r HEAD -- native js/engine/package-lock.json tools/stage-android-libs.sh | sha256sum | cut -d' ' -f1)"
if [[ "$inputs" != 2b76b1838b8d281be23fbfc359fea00be816e8ca1e42a415e6afbaf6931fd2b7 ]]; then
  echo "Native inputs changed. Rebuild and review ARM64 libraries before updating the pins." >&2
  exit 1
fi
archive="${DSH_VERIFIED_BASE:-$RUNNER_TEMP/previous.apk}"
if [[ ! -f "$archive" ]]; then
  curl --proto '=https' --proto-redir '=https' -fsSL --retry 3 -o "$archive" \
    https://github.com/wangyuko/dsh/releases/download/v0.3.12-preview/DSH-0.3.12-preview-arm64.apk
fi
echo "d09d6398d5aec348d7aa6e121e8ce630e417b1799a33a3bf759e073092f6b7df  $archive" | sha256sum -c -
apksigner verify --print-certs "$archive" | grep -F 'certificate SHA-256 digest: ddabbdef15940510842d94b34c14b0f438ac0441fec574d97de0f9356984911e'
dest=toolchains/out/jniLibs/arm64-v8a
mkdir -p "$dest"
for lib in libnode libc++_shared libdshengine libdshnode libdsh_flock libdsh_pty librg; do
  unzip -p "$archive" "lib/arm64-v8a/$lib.so" > "$dest/$lib.so"
  readelf -h "$dest/$lib.so" | grep -F AArch64
done
