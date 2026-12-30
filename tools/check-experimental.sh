#!/usr/bin/env bash
set -euo pipefail
apk=$1
export PYTHONOPTIMIZE=0
if [[ "${PREFIX:-}" == /data/data/com.termux/files/usr ]]; then
  export PATH="$PREFIX/bin:$PATH"
else
  [[ -d "$ANDROID_HOME/build-tools/37.0.0" ]]
  export PATH="$ANDROID_HOME/build-tools/37.0.0:$PATH"
fi
unzip -tq "$apk"
zipalign -c -P 16 4 "$apk"
badging="$(aapt dump badging "$apk")"
grep -F "package: name='app.dsh.harness.experimental'" <<<"$badging"
grep -Fx "native-code: 'arm64-v8a'" <<<"$badging"
grep -Fx "sdkVersion:'29'" <<<"$badging"
grep -F "launchable-activity: name='io.github.jackwener.dsh.MainActivity'" <<<"$badging"
grep -Fx "targetSdkVersion:'36'" <<<"$badging"
grep -Fx "application-label:'DSH Experimental'" <<<"$badging"
manifest="$(aapt dump xmltree "$apk" AndroidManifest.xml)"
for authority in files workspace shizuku; do
  grep -F 'android:authorities(' <<<"$manifest" | grep -F '="app.dsh.harness.experimental.'"$authority"'"' >/dev/null
done
grep -F 'android:scheme(' <<<"$manifest" | grep -F '="app.dsh.harness.experimental"' >/dev/null
if grep -F 'android:scheme(' <<<"$manifest" | grep -F '="dsh-android"' >/dev/null; then exit 1; fi
# Release resources may have shortened paths. Resolve the actual path from the resource table.
shortcuts="$(aapt2 dump resources "$apk" | awk '$1=="resource" && $3=="xml/shortcuts" { getline; print $3 }')"
[[ "$shortcuts" == res/*.xml ]]
targets="$(aapt dump xmltree "$apk" "$shortcuts" | grep -F 'android:targetPackage(')"
test "$(wc -l <<<"$targets")" -eq 3
test "$(grep -Fc '="app.dsh.harness.experimental"' <<<"$targets")" -eq 3
python3 - "$apk" "$(cd "$(dirname "$0")/.." && pwd)" <<'PY'
import hashlib, io, json, re, struct, sys, zipfile
from pathlib import Path
root = Path(sys.argv[2])
with zipfile.ZipFile(sys.argv[1]) as apk:
    for name in ['libnode', 'libc++_shared', 'libdshengine', 'libdshnode', 'libdsh_flock', 'libdsh_pty', 'librg']:
        assert apk.getinfo('lib/arm64-v8a/' + name + '.so').file_size > 0
    for path in apk.namelist():
        if path.startswith('lib/') and path.endswith('.so'):
            data = apk.read(path)
            assert data[:6] == b'\x7fELF\x02\x01' and struct.unpack_from('<H', data, 18)[0] == 183, path
            if path == 'lib/arm64-v8a/libnode.so':
                assert b'v24.24.0\x00' in data, 'Unexpected Node.js runtime'
                print('Node.js v24.24.0')
            offset = struct.unpack_from('<Q', data, 32)[0]
            size, count = struct.unpack_from('<HH', data, 54)
            segments = [struct.unpack_from('<II6Q', data, offset + i*size) for i in range(count)]
            loads = [s for s in segments if s[0] == 1]
            assert loads and all(s[7] >= 16384 and (s[2]-s[3]) % 16384 == 0 for s in loads), path
            print('16 KiB ELF:', path)
    assert 'assets/licenses/NOTICE.txt' in apk.namelist()
    assert hashlib.sha256(apk.read('assets/shizuku/shizuku.apk')).hexdigest() == '6e273ab0e991c4e79bc8b1bbb9b9dd739ccac1a8712a541a214078886b7b790f'
    engine = apk.read('assets/engine.zip')
    assert hashlib.sha256(engine).hexdigest() == apk.read('assets/engine.sha256').decode().split()[0]
    with zipfile.ZipFile(io.BytesIO(engine)) as z:
        assert z.testzip() is None
        assert len(z.namelist()) == len(set(z.namelist()))
        assert 'node_modules/@dsh-android/bundle-android/main.mjs' in z.namelist()
        version = json.loads((root / 'js/engine/package.json').read_text())['dependencies']['@deepseek-ai/dsh']
        embedded = z.read('engine-version.txt').decode().strip()
        assert re.fullmatch(re.escape(version) + r'-a[0-9a-f]{10}', embedded)
        assert embedded == apk.read('assets/engine-version.txt').decode().strip()
        manifests = {n: json.loads(z.read(n))['version'] for n in z.namelist()
                     if re.fullmatch(r'node_modules/@deepseek-ai/dsh[^/]*/package\.json', n)}
        assert 'node_modules/@deepseek-ai/dsh/package.json' in manifests
        assert set(manifests.values()) == {version}
        assert b'DSH-Android patch 27' in z.read('node_modules/@deepseek-ai/dsh-util-file-operations/lib/index.js')
        assert b'DSH-Android patch 27' in z.read('node_modules/@deepseek-ai/dsh-exec-host/lib/daemon.js')
        assert z.read('node_modules/@dsh-android/plugin-extensions/boot.js') == (root / 'js/packages/plugin-extensions/boot.js').read_bytes()
        guard = 'node_modules/@dsh-android/plugin-guard/index.js'
        assert z.read(guard) == (root / 'js/packages/plugin-guard/index.js').read_bytes()
        print('Verified embedded Harness', embedded, len(manifests), 'packages', hashlib.sha256(engine).hexdigest())
PY
