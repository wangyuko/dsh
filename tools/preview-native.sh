#!/usr/bin/env bash
# Build the runtime from the pinned Node sources and stage the verified ARM64 libraries.
set -euo pipefail
export PATH="/usr/lib/llvm-19/bin:$PATH" WORK="$PWD/toolchains" NDK="$ANDROID_HOME/ndk/29.0.14206865"
native/build.sh
cmp "$WORK/src/node-v24.24.0/LICENSE" app/src/main/assets/licenses/Node.js.txt
bash tools/stage-android-libs.sh
cd "$WORK/out/jniLibs"
sha256sum arm64-v8a/*.so > native.sha256
