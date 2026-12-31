#!/usr/bin/env python3
"""Private, interactive DSH owner operations. No network, key generation or release uploads."""
import argparse
import hashlib
import os
from pathlib import Path
import re
import shutil
import subprocess as sp
import sys
import tempfile
import termios
import zipfile

HOME = Path.home().resolve()
STORE = HOME / ".dsh-signing"
OLD = {
    "f25bc886ae2ca6a599eb25165da11a5e0e65981c71a506a3e39b5ba8f1fa87f0",
    "157471b8b2ede8e5f309a68a3e47ac2616846b372a9aa7c7a6586dd0917b494d",
    "ddabbdef15940510842d94b34c14b0f438ac0441fec574d97de0f9356984911e",
}
CHANNELS = {"stable": (32, "signer.sha256"), "experimental": (33, "experimental-signer.sha256")}


def require(ok, why):
    if not ok:
        raise SystemExit(why)


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def capture(*cmd):
    return sp.check_output(cmd, stderr=sp.PIPE, text=True).strip()


def interactive(*args, **kwargs):
    # Keep fallback password readers quiet even if the JVM cannot identify its Console.
    previous = termios.tcgetattr(sys.stdin)
    quiet = previous.copy()
    quiet[3] &= ~termios.ECHO
    try:
        termios.tcsetattr(sys.stdin, termios.TCSAFLUSH, quiet)
        sp.run(*args, **kwargs)
    finally:
        termios.tcsetattr(sys.stdin, termios.TCSAFLUSH, previous)


def private(path):
    require(not path.is_symlink() and path.resolve(strict=True).is_relative_to(HOME)
            and path.stat().st_uid == os.getuid() and not path.stat().st_mode & 0o077,
            "Use private, owner-only files and directories under HOME")


def fingerprint(key, channel, tmp):
    # CSR signature proves possession. Bind its public key to the exact certificate in the store.
    opts = ["-keystore", key, "-storetype", "PKCS12", "-alias", "dsh-" + channel]
    req, der = tmp / "test.csr", tmp / "cert.der"
    interactive(["keytool", "-certreq", *opts, "-file", req], check=True)
    check = sp.run(["openssl", "req", "-in", req, "-verify", "-noout"], check=True, capture_output=True)
    require(b"verify OK" in check.stdout + check.stderr, "Invalid proof of possession")
    interactive(["keytool", "-exportcert", *opts, "-file", der], check=True)
    require(capture("openssl", "req", "-in", req, "-noout", "-pubkey") ==
            capture("openssl", "x509", "-inform", "DER", "-in", der, "-noout", "-pubkey"),
            "Certificate does not match the signing key")
    sp.run(["openssl", "x509", "-inform", "DER", "-in", der, "-noout", "-checkend", "0"], check=True)
    cert = sha(der)
    require(cert not in OLD, "Retired identity")
    return cert


def backup(key, channel, tmp):
    target = STORE / (channel + ".age")
    require(not target.exists(), "Keep the existing backup. Never overwrite it.")
    encrypted = tmp / "encrypted"
    interactive(["age", "-p", "-o", encrypted, key], check=True)
    os.link(encrypted, target)
    print("Encrypted backup ready. Keep an independent offline copy before recovery.")


def recover(key, channel, archive, tmp):
    private(archive)
    original = STORE / (channel + ".age")
    require(archive.is_file() and archive.stat().st_size < 2_000_000 and
            not (original.exists() and archive.samefile(original)), "Use a separate copy returned from offline storage")
    require(input("If you retrieved this file from independent offline storage, type RESTORED: ") == "RESTORED",
            "Offline backup not confirmed")
    restored = tmp / "recovered.p12"
    interactive(["age", "-d", "-o", restored, archive], check=True)
    private(restored)
    require(sha(key) == sha(restored), "Backup is not a byte-for-byte copy of this keystore")
    # The equality check binds the primary file to the one used for this signature.
    cert = fingerprint(restored, channel, tmp)
    for name in CHANNELS:
        previous = STORE / (name + ".sha256")
        if previous.exists():
            private(previous)
            value = previous.read_text().strip()
            require(re.fullmatch("[a-f0-9]{64}", value) and ((name == channel) == (value == cert)),
                    "Changed signer or another channel already uses this signer")
    print("Recovered public certificate SHA-256", channel, cert)
    record = STORE / (channel + ".sha256")
    if not record.exists():
        with record.open("x") as f:
            f.write(cert + "\n")
    return cert


def signer(path):
    for opts in ([], ["--min-sdk-version", "21"]):
        result = capture("apksigner", "verify", "--verbose", "--print-certs", *opts, path)
        require(re.search(r"^Number of signers: 1$", result, re.M), "Expected one signer")
        found = set(re.findall(r"certificate SHA-256 digest: ([a-f0-9]{64})$", result, re.M))
        require(len(found) == 1, "Inconsistent certificate")
        if opts:
            require(cert in found and all(re.search(rf"^Verified using {s} scheme .*: true$", result, re.M)
                                         for s in ["v1", "v2", "v3"]), "Signature scheme mismatch")
        cert = found.pop()
    return cert


def inspect(path, channel, version):
    sp.run(["zipalign", "-c", "-P", "16", "4", path], check=True)
    badge = capture("aapt2", "dump", "badging", path)
    match = re.search(r"^package: name='([^']+)' versionCode='(\d+)' versionName='([^']+)'", badge, re.M)
    require(match and match[1] == "app.dsh.harness." + channel and (int(match[2]), match[3]) == version
            and "application-debuggable" not in badge and re.search(r"^native-code:\s*'arm64-v8a'$", badge, re.M),
            "Incorrect application, ABI or version")


def payload(path, unsigned):
    with zipfile.ZipFile(path) as z:
        require(len(set(z.namelist())) == len(z.namelist()) and sum(i.file_size for i in z.infolist()) < 800_000_000,
                "Unexpected APK structure")
        result = {}
        for i in z.infolist():
            if re.fullmatch(r"META-INF/(MANIFEST\.MF|[^/]+\.(SF|RSA|DSA|EC))", i.filename, re.I):
                require(not unsigned or i.filename == "META-INF/MANIFEST.MF", "Signing metadata on input")
                continue
            with z.open(i) as f:
                result[i.filename] = (i.compress_type, hashlib.file_digest(f, "sha256").digest())
        return result


def prepare(args, tmp):
    ch, project, folder = args.channel, args.project.resolve(strict=True), args.prepared.resolve(strict=True)
    require(project.is_relative_to(HOME) and not STORE.is_relative_to(project), "Use a separate private checkout")
    private(folder)
    git = ["git", "-C", project]
    head = capture(*git, "rev-parse", "HEAD")
    require(head == args.commit == (folder / "candidate.commit").read_text().strip()
            and re.fullmatch("[a-f0-9]{40}", head), "Wrong tested commit")
    first, pin = CHANNELS[ch]
    cert = capture(*git, "show", "HEAD:release/" + pin)
    require(re.fullmatch("[a-f0-9]{64}", cert) and cert not in OLD and len(set(cert)) > 1,
            "No approved release certificate")
    gradle = capture(*git, "show", "HEAD:app/build.gradle.kts")
    names = re.findall(r'^\s*versionName = "(\d+\.\d+\.\d+)"$', gradle, re.M)
    codes = re.findall(r"^\s*versionCode = (\d+)$", gradle, re.M)
    require(len(names) == len(codes) == 1, "Ambiguous version")
    code, name = int(codes[0]), names[0]
    approval = (folder / "approval.txt").read_text().splitlines()
    require(len(approval) == 4 and approval[0] == cert and approval[1].isdigit()
            and first - 1 <= int(approval[1]) < code and (int(approval[1]) >= first or code == first)
            and approval[2] == str(args.run) and args.run > 0 and approval[3] == args.sha256
            and re.fullmatch("[a-f0-9]{64}", args.sha256)
            and (folder / "candidate.sha256").read_text().strip() == args.sha256 + "  candidate.apk",
            "Missing or inconsistent authorized prepare receipt")
    source = folder / "candidate.apk"
    require(source.is_file() and not source.is_symlink() and source.stat().st_size < 300_000_000, "Bad APK path")
    copy = tmp / "candidate.apk"
    shutil.copyfile(source, copy)
    require(sha(copy) == args.sha256, "Wrong unsigned APK digest")
    inspect(copy, ch, (code, name))
    status = sp.run(["apksigner", "verify", copy], stdout=sp.DEVNULL, stderr=sp.DEVNULL)
    require(status.returncode == 1, "Input must be unsigned")
    return copy, cert, (code, name), payload(copy, True)


def sign(args, key, tmp):
    source, expected, version, original = prepare(args, tmp)
    channel = args.channel
    name = f"DSH-{channel.capitalize()}-{version[1]}-arm64.apk"
    target = args.prepared / name
    require(not target.exists(), "Output already exists")
    require(recover(key, channel, args.archive, tmp) == expected, "Certificate differs from reviewed public pin")
    print(name, version[0], args.commit, args.run, args.sha256)
    require(input("Confirm the reviewed APK by typing its exact output name: ") == name, "Cancelled")
    output = tmp / "signed.apk"
    interactive(["apksigner", "sign", "--ks", key, "--ks-key-alias", "dsh-" + channel, "--ks-type", "PKCS12",
            "--v1-signing-enabled", "true", "--v2-signing-enabled", "true", "--v3-signing-enabled", "true",
            "--v4-signing-enabled", "false", "--out", output, source], check=True)
    inspect(output, channel, version)
    require(signer(output) == expected and payload(output, False) == original, "Signed output mismatch")
    with tempfile.TemporaryDirectory(dir=args.prepared) as private_dir:
        ready = Path(private_dir) / name
        shutil.copyfile(output, ready)
        require(sha(ready) == sha(output), "Copy failed")
        os.link(ready, target)
    print("Signed APK SHA-256", sha(target), name)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest="action", required=True)
    for action in ("backup", "recover", "sign"):
        cmd = actions.add_parser(action)
        cmd.add_argument("channel", choices=CHANNELS)
        if action != "backup":
            cmd.add_argument("archive", type=Path)
        if action == "sign":
            cmd.add_argument("project", type=Path)
            cmd.add_argument("prepared", type=Path)
            cmd.add_argument("--commit", required=True)
            cmd.add_argument("--run", required=True, type=int)
            cmd.add_argument("--sha256", required=True)
    args = parser.parse_args()
    require(not os.environ.get("CI") and all(f.isatty() for f in (sys.stdin, sys.stdout, sys.stderr)),
            "Private interactive terminal required")
    require(not any(os.environ.get(k) for k in ("JAVA_TOOL_OPTIONS", "_JAVA_OPTIONS", "JDK_JAVA_OPTIONS", "AGE_PASSPHRASE", "PYTHONINSPECT")),
            "Use a clean interactive environment")
    os.umask(0o077)
    private(STORE)
    require(not any((p / ".git").exists() for p in [STORE, *STORE.parents]), "Move keys outside Git")
    key = STORE / (args.channel + ".p12")
    private(key)
    require(key.is_file() and key.stat().st_size < 1_000_000, "Invalid keystore")
    with tempfile.TemporaryDirectory(dir=STORE) as folder:
        tmp = Path(folder)
        if args.action == "backup":
            backup(key, args.channel, tmp)
        elif args.action == "recover":
            recover(key, args.channel, args.archive, tmp)
        else:
            sign(args, key, tmp)


if __name__ == "__main__":
    try:
        main()
    except (OSError, sp.SubprocessError, ValueError, zipfile.BadZipFile, EOFError, KeyboardInterrupt):
        sys.exit("Stopped. Verify local files, terminal tools and credentials privately.")
