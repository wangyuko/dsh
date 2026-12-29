#!/usr/bin/env bash
set -euo pipefail
apk=$1
export PATH="$ANDROID_HOME/build-tools/$(ls "$ANDROID_HOME/build-tools" | sort -V | tail -1):$PATH"
unzip -tq "$apk"
zipalign -c -P 16 4 "$apk"
badging="$(aapt dump badging "$apk")"
grep -F "package: name='app.dsh.harness.preview0312' versionCode='30' versionName='0.3.12'" <<<"$badging"
grep -Fx "native-code: 'arm64-v8a'" <<<"$badging"
grep -Fx "sdkVersion:'29'" <<<"$badging"
grep -F "launchable-activity: name='io.github.jackwener.dsh.MainActivity'" <<<"$badging"
aapt dump xmltree "$apk" res/xml/shortcuts.xml | grep -F 'app.dsh.harness.preview0312'
python3 - "$apk" <<'PY'
import hashlib, io, sys, zipfile
with zipfile.ZipFile(sys.argv[1]) as apk:
    for name in ['libnode', 'libc++_shared', 'libdshengine', 'libdshnode', 'libdsh_flock', 'libdsh_pty', 'librg']:
        assert apk.getinfo('lib/arm64-v8a/' + name + '.so').file_size > 0
    assert 'assets/licenses/NOTICE.txt' in apk.namelist()
    assert hashlib.sha256(apk.read('assets/shizuku/shizuku.apk')).hexdigest() == '6e273ab0e991c4e79bc8b1bbb9b9dd739ccac1a8712a541a214078886b7b790f'
    engine = apk.read('assets/engine.zip')
    assert hashlib.sha256(engine).hexdigest() == apk.read('assets/engine.sha256').decode().split()[0]
    with zipfile.ZipFile(io.BytesIO(engine)) as z:
        assert z.testzip() is None
        assert any(n.endswith('@dsh-android/bundle-android/main.mjs') for n in z.namelist())
PY
