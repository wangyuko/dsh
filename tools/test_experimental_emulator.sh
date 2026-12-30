#!/usr/bin/env bash
# Optional owner-run emulator test. No production APK, secrets, account or business data.
set -euo pipefail
umask 077
serial=${1:?Pass an isolated, freshly booted Android 10+ emulator serial}
[[ "$serial" =~ ^emulator-[0-9]+$ ]] || exit 2
export PATH="${JAVA_HOME:?}/bin:${ANDROID_HOME:?}/build-tools/37.0.0:$ANDROID_HOME/platform-tools:$PATH"
device() { adb -s "$serial" "$@"; }
test "$(device shell getprop ro.kernel.qemu | tr -d '\r')" = 1
test "$(device shell getprop ro.build.version.sdk | tr -d '\r')" -ge 29
# Do not replace a previous fixture or touch any installed DSH app.
existing="$(device shell pm list packages org.example.dsh.upgradetest)"
[[ -z "$existing" ]] || { echo "Use a clean emulator" >&2; exit 1; }
work="$(mktemp -d)"
trap 'rm -rf -- "$work"' EXIT
cd "$work"
nonce="$(openssl rand -hex 12)"
cat > Probe.java <<'EOF'
package org.example.dsh.upgradetest;
import android.app.Activity;
import android.os.Bundle;
import android.content.SharedPreferences;
import android.util.Log;
import java.io.*;
public class Probe extends Activity {
    public void onCreate(Bundle b) {
        super.onCreate(b);
        try {
            int v=(int)getPackageManager().getPackageInfo(getPackageName(),0).getLongVersionCode();
            SharedPreferences p=getSharedPreferences("fixture",MODE_PRIVATE);
            File doc=new File(getFilesDir(),"sample.txt");
            if ((v==31 || v==33) && !p.contains("stage") && !doc.exists()) {
                try(FileOutputStream out=new FileOutputStream(doc)){out.write(v==31 ? 66 : 77);}
                if(!p.edit().putInt("stage",v).commit()) throw new IOException();
            } else if (v>33 && p.getInt("stage",0)==v-1) {
                try(FileInputStream in=new FileInputStream(doc)){ if(in.read()!=77)throw new IOException(); }
                if(!p.edit().putInt("stage",v).commit()) throw new IOException();
            } else if (v==32 && p.getInt("stage",0)==31) {
                try(FileInputStream in=new FileInputStream(doc)){ if(in.read()!=66)throw new IOException(); }
            } else throw new IOException();
            Log.i("DshFixture","RUNTOKEN PASS v"+v+" file and preferences");
        } catch(Exception ex) {Log.e("DshFixture","FAIL");}
        finish();
    }
}
EOF
sed "s/RUNTOKEN/$nonce/g" Probe.java > Probe.tmp
mv Probe.tmp Probe.java
jar="$ANDROID_HOME/platforms/android-37.2/android.jar"
mkdir -p classes dex
javac --release 11 -cp "$jar" -d classes Probe.java
d8 --lib "$jar" --min-api 29 --output dex classes/org/example/dsh/upgradetest/Probe.class
export TEST_ONLY_PASSWORD="$(openssl rand -hex 24)"
testkey="$work/fixture-storage"
mkdir "$testkey"
keytool -genkeypair -keystore "$testkey/a.p12" -storepass:env TEST_ONLY_PASSWORD -keyalg RSA -keysize 2048 -validity 2 -alias fixture -dname 'CN=Disposable synthetic Android fixture' >/dev/null
cp "$testkey/a.p12" "$testkey/b.p12"
keytool -genkeypair -keystore "$testkey/s.p12" -storepass:env TEST_ONLY_PASSWORD -keyalg RSA -keysize 2048 -validity 2 -alias fixture -dname 'CN=Disposable synthetic companion fixture' >/dev/null
for code in 31 32 33 34 35; do
app=org.example.dsh.upgradetest.experimental
if ((code < 33)); then app=org.example.dsh.upgradetest.stable; fi
cat > AndroidManifest.xml <<EOF
<manifest xmlns:android="http://schemas.android.com/apk/res/android" package="$app" android:versionCode="$code" android:versionName="0.0.$code">
<uses-sdk android:minSdkVersion="29" android:targetSdkVersion="36"/>
<application android:allowBackup="false"><activity android:exported="true" android:name="org.example.dsh.upgradetest.Probe"/><provider android:name="android.content.ContentProvider" android:authorities="$app.files" android:enabled="false" android:exported="false"/></application>
</manifest>
EOF
aapt2 link -I "$jar" --manifest AndroidManifest.xml -o "$code-unaligned.apk"
zip -qj "$code-unaligned.apk" dex/classes.dex
zipalign -f 4 "$code-unaligned.apk" "$code-unsigned.apk"
key=a
if ((code < 33)); then key=s; fi
if [[ "$code" == "35" ]]; then key=b; fi
apksigner sign --ks "$testkey/$key.p12" --ks-pass env:TEST_ONLY_PASSWORD --v1-signing-enabled true --v2-signing-enabled true --v3-signing-enabled true --v4-signing-enabled false --out "$code.apk" "$code-unsigned.apk"
apksigner verify --verbose --print-certs "$code.apk" | grep -F 'certificate SHA-256'
done
unset TEST_ONLY_PASSWORD
for code in 31 33 34 35 32; do
  app=org.example.dsh.upgradetest.experimental
  if ((code < 33)); then app=org.example.dsh.upgradetest.stable; fi
  device install -r "$code.apk"
  device shell am start -W -n "$app/org.example.dsh.upgradetest.Probe"
  for attempt in {1..30}; do
    result="$(device logcat -d -s DshFixture:I)"
    if grep -Fq "$nonce PASS v$code file and preferences" <<<"$result"; then break; fi
    sleep 2
  done
  grep -F "$nonce PASS v$code file and preferences" <<<"$result"
done
