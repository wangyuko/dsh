#!/usr/bin/env bash
# Stage locally built binaries. Only ripgrep comes from the pinned upstream archive.
set -euo pipefail
root="$(cd "$(dirname "$0")/.." && pwd)"
export WORK="${WORK:-$root/toolchains}"
export JNI_DIR="${JNI_DIR:-$WORK/out/jniLibs}"
tag=native-node24.22.1-c5b68634a6
archive="$WORK/downloads/$tag.tar.gz"
digest=0296ea617f56333bde16bf152806ac624605dd18142fb92b94f7f196723cde76
rg_digest=c14cdb389f34e504d69e386cfc67d5c5d9a730a990de03ca6910b2a15e30386a
mkdir -p "$WORK/downloads"
verify() {
  printf '%s  %s\n' "$1" "$2" | sha256sum -c -
}
rg="${RG_SOURCE:-$WORK/downloads/librg.so}"
if [[ ! -f "$rg" && -z "${RG_SOURCE:-}" ]]; then
  if [[ ! -f "$archive" ]]; then
    curl -fsSL --retry 2 "https://github.com/jackwener/DSH-Android/releases/download/$tag/$tag.tar.gz" -o "$archive.part"
    verify "$digest" "$archive.part"
    mv "$archive.part" "$archive"
  fi
  verify "$digest" "$archive"
  tar -xOzf "$archive" arm64-v8a/librg.so > "$rg.part"
  verify "$rg_digest" "$rg.part"
  mv "$rg.part" "$rg"
fi
verify "$rg_digest" "$rg"
RG_SOURCE="$rg" "$root/native/prebuilt.sh" stage
