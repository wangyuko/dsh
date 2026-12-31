#!/usr/bin/env python3
"""Linux PTY exercise. Disposable synthetic test APKs and keys only. Requires pexpect, age and Android SDK."""
import hashlib
import os
from pathlib import Path
import secrets
import shutil
import subprocess
import tempfile
import zipfile

import pexpect


def require(condition, reason):
    if not condition:
        raise SystemExit(reason)


with tempfile.TemporaryDirectory() as directory:
    home = Path(directory)
    keydir = home / ".dsh-signing"
    keydir.mkdir(mode=0o700)
    sdk = Path(os.environ["ANDROID_HOME"])
    password = secrets.token_hex(25)
    phrase = secrets.token_hex(25)
    project = home / "checkout"
    project.mkdir()
    script = home / "owner.py"
    # Never use a DSH application ID or production key in this test.
    source = Path(__file__).with_name("termux_owner.py").read_text()
    # Force the same missing API observed on the user's phone, plus the fallback UID/digest paths.
    mobile = """import os, hashlib
for module, name in [(os, 'link'), (os, 'getuid'), (hashlib, 'file_digest')]:
    if hasattr(module, name):
        delattr(module, name)
assert not hasattr(os, 'link')
"""
    script.write_text(mobile + source.replace("app.dsh.harness.", "org.example.testfixture."))
    env = dict(HOME=str(home), PATH=os.environ["PATH"], LANG="C.UTF-8", TERM="xterm")
    for key in ("JAVA_HOME", "ANDROID_HOME"):
        env[key] = os.environ[key]

    def run(*args, data=None, **kwargs):
        return subprocess.check_output(args, env=env if data is None else {**env, **data}, cwd=project,
                                       stderr=subprocess.PIPE, **kwargs)

    def invoke(*args, expected=True, direct=False):
        cmd = ["age", "-p", "-o", str(args[0]), str(args[1])] if direct else ["python3", "-I", str(script), *map(str, args)]
        proc = pexpect.spawn(cmd[0], cmd[1:], cwd=str(home),
                             env=env, encoding="utf-8", timeout=90, echo=True)
        seen = []
        for i in range(18):
            result = proc.expect([r"(?i)(?:enter|confirm|repeat).*?passphrase[^:\r\n]*:", r"(?i)password[^:\r\n]*:",
                                  "type RESTORED:", "exact output name:", pexpect.EOF, pexpect.TIMEOUT])
            printed = proc.before + (proc.after if isinstance(proc.after, str) else "")
            require(password not in printed and phrase not in printed, "Secret echoed")
            require("Traceback" not in printed, "Unhandled exception")
            seen.append(result)
            if result == 4:
                break
            if result == 5:
                proc.close(force=True)
                raise SystemExit("Unexpected prompt, operation " + str(args[0]) + " " + str(seen))
            proc.sendline([phrase, password, "RESTORED", "DSH-" + str(args[1]).capitalize() + "-0.0.1-arm64.apk"][result])
        proc.close()
        require((proc.exitstatus == 0) == expected, "Unexpected status, operation " + str(args[0]) + " " + str(seen))

    for channel, code in (("stable", 32), ("experimental", 33)):
        key = keydir / (channel + ".p12")
        archive = keydir / (channel + ".age")
        copy = keydir / ("returned-" + channel + ".age")
        run("keytool", "-genkeypair", "-alias", "dsh-" + channel, "-keystore", key, "-keyalg", "RSA",
            "-keysize", "2048", "-validity", "2", "-dname", "CN=Disposable owner test", "-storetype", "PKCS12",
            "-storepass:env", "SYNTHETIC", data={"SYNTHETIC": password})
        key.chmod(0o600)
        primary = key.read_bytes()
        key.chmod(0o644)
        invoke("backup", channel, expected=False)
        key.chmod(0o600)
        invoke("backup", channel)
        saved = archive.read_bytes()
        require(archive.stat().st_mode & 0o777 == 0o600, "Backup mode")
        invoke("backup", channel, expected=False)
        require(archive.read_bytes() == saved and primary == key.read_bytes(), "Overwrite on retry")
        invoke("recover", channel, archive, expected=False)
        shutil.copy2(archive, copy)
        broken = keydir / "damaged"
        shutil.copy2(archive, broken)
        broken.write_bytes(broken.read_bytes()[:-1])
        invoke("recover", channel, broken, expected=False)
        invoke("recover", channel, copy)
        if channel == "stable":
            legacy = keydir / "manual-backup.age"
            invoke(legacy, key, direct=True)
            legacy.chmod(0o600)
            manual = legacy.read_bytes()
            invoke("recover", channel, legacy)
            require(legacy.read_bytes() == manual, "Manual backup changed")
            print("Manual age -p backup recovery OK", flush=True)
        cert = (keydir / (channel + ".sha256")).read_text().strip()
        require(cert == hashlib.sha256(run("keytool", "-exportcert", "-alias", "dsh-" + channel,
                                        "-keystore", key, "-storepass:env", "SYNTHETIC",
                                        data={"SYNTHETIC": password})).hexdigest(), "Certificate mismatch")
        print(channel, "backup, overwrite refusal, self-copy refusal, corruption refusal, recovery and certificate OK", flush=True)
        app = project / "app"
        app.mkdir(exist_ok=True)
        (app / "build.gradle.kts").write_text(f'versionCode = {code}\nversionName = "0.0.1"\n')
        (project / "release").mkdir(exist_ok=True)
        pin = project / "release" / ("signer.sha256" if channel == "stable" else "experimental-signer.sha256")
        pin.write_text(cert)
        run("git", "init", "-q")
        run("git", "add", "release", "app")
        run("git", "-c", "user.email=fixture@example.org", "-c", "user.name=Fixture", "commit", "-qm", "test")
        head = run("git", "rev-parse", "HEAD").decode().strip()
        work = home / channel
        work.mkdir(mode=0o700)
        manifest = home / "AndroidManifest.xml"
        manifest.write_text(f'<manifest xmlns:android="http://schemas.android.com/apk/res/android" '
                            f'package="org.example.testfixture.{channel}" android:versionCode="{code}" '
                            'android:versionName="0.0.1"><uses-sdk android:minSdkVersion="29" '
                            'android:targetSdkVersion="36"/><application android:hasCode="false"/></manifest>')
        raw = work / "raw.apk"
        apk = work / "candidate.apk"
        run("aapt2", "link", "-I", sdk / "platforms/android-37.2/android.jar", "--manifest", manifest, "-o", raw)
        with zipfile.ZipFile(raw, "a") as z:
            z.writestr("lib/arm64-v8a/libfixture.so", b"synthetic test data")
        run("zipalign", "-P", "16", "4", raw, apk)
        digest = hashlib.sha256(apk.read_bytes()).hexdigest()
        (work / "candidate.sha256").write_text(digest + "  candidate.apk\n")
        (work / "candidate.commit").write_text(head)
        (work / "approval.txt").write_text(f"{cert}\n{code-1}\n123\n{digest}\n")
        args = ["sign", channel, copy, project, work, "--commit", head, "--run", 123, "--sha256"]
        invoke(*args, "0" * 64, expected=False)
        invoke(*args[:-2], 124, "--sha256", digest, expected=False)
        invoke("sign", "stable" if channel == "experimental" else "experimental", *args[2:], digest, expected=False)
        receipt = (work / "approval.txt").read_text()
        (work / "approval.txt").write_text(receipt.replace(f"\n{code-1}\n", f"\n{code}\n"))
        invoke(*args, digest, expected=False)
        (work / "approval.txt").write_text(receipt)
        invoke(*args, digest)
        signed = work / ("DSH-" + channel.capitalize() + "-0.0.1-arm64.apk")
        signed_bytes = signed.read_bytes()
        invoke(*args, digest, expected=False)
        require(signed.read_bytes() == signed_bytes and signed.stat().st_mode & 0o777 == 0o600, "Signed output changed")
        require(archive.read_bytes() == saved and key.read_bytes() == primary, "Key or backup changed")
        require(not any(f.is_dir() for f in keydir.iterdir()), "Temporary signing directory leaked")
        require(cert in run("apksigner", "verify", "--print-certs", signed).decode(), "Signed by wrong identity")
        print(channel, "wrong hash refused, synthetic candidate signed and verified", flush=True)
