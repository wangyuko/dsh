#!/usr/bin/env bash
# Only for 0.3.12. Reuse the exact 0.3.11 preview JNI binaries while the native versions and sources remain unchanged.
set -euo pipefail
export PATH="$ANDROID_HOME/build-tools/37.0.0:$PATH"
old="${DSH_NATIVE_APK:-$RUNNER_TEMP/previous.apk}"
if [[ ! -f "$old" ]]; then
  curl --proto '=https' --proto-redir '=https' --retry 3 -fsSL -o "$old" https://github.com/wangyuko/dsh/releases/download/v0.3.11-preview.52149333429/DSH-0.3.11-arm64.apk
fi
echo "0e1d8725942b6df833942c7a9184402c50ffb42a0236018920540891c8a2cb75  $old" | sha256sum -c -
apksigner verify --verbose --print-certs "$old" > "$old.signers"
grep -F 'certificate SHA-256 digest: 157471b8b2ede8e5f309a68a3e47ac2616846b372a9aa7c7a6586dd0917b494d' "$old.signers"
dest=toolchains/out/jniLibs/arm64-v8a
mkdir -p "$dest"
for lib in libnode libc++_shared libdshengine libdshnode libdsh_flock libdsh_pty librg; do
  unzip -p "$old" "lib/arm64-v8a/$lib.so" > "$dest/$lib.so"
  readelf -h "$dest/$lib.so" | grep -F AArch64
done
