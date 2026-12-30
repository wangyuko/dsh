#!/usr/bin/env python3
"""DSH Experimental offline key recovery test, unsigned candidate and signing checks."""
import argparse
from dataclasses import dataclass
from pathlib import Path
import hashlib
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile


ROOT = Path(__file__).resolve().parents[1]
PACKAGE = "app.dsh.harness.experimental"
PIN = ROOT / "release/experimental-signer.sha256"
ALIAS = "dsh-experimental"
FIRST_CODE = 33
OLD = {
    "f25bc886ae2ca6a599eb25165da11a5e0e65981c71a506a3e39b5ba8f1fa87f0",
    "157471b8b2ede8e5f309a68a3e47ac2616846b372a9aa7c7a6586dd0917b494d",
    "ddabbdef15940510842d94b34c14b0f438ac0441fec574d97de0f9356984911e",
}


class Refused(Exception):
    pass


def require(condition, message):
    if not condition:
        raise Refused(message)


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def pin(path=PIN):
    require(path.is_file(), "No public certificate pin")
    value = path.read_text().strip()
    require(re.fullmatch("[a-f0-9]{64}", value) and value not in OLD and len(set(value)) > 1,
            "Enroll the experimental public certificate after testing the offline backup")
    require(value != (ROOT / "release/signer.sha256").read_text().strip(),
            "Stable and experimental signers must be different")
    return value


def sdk():
    if os.environ.get("PREFIX") == "/data/data/com.termux/files/usr":
        return Path(os.environ["PREFIX"]) / "bin"
    home = os.environ.get("ANDROID_HOME")
    require(home, "Set ANDROID_HOME to the official Android SDK")
    return Path(home).resolve() / "build-tools/37.0.0"


def output(*args):
    return subprocess.check_output(args, text=True, encoding="utf-8", stderr=subprocess.PIPE).strip()


@dataclass(frozen=True)
class Version:
    code: int
    name: str

    @property
    def tag(self):
        return "experimental-v" + self.name

    @property
    def asset(self):
        return f"DSH-Experimental-{self.name}-arm64.apk"


def project_version():
    gradle = (ROOT / "app/build.gradle.kts").read_text()
    code = re.findall(r"^\s*versionCode = (\d+)$", gradle, re.M)
    name = re.findall(r'^\s*versionName = "(\d+\.\d+\.\d+)"$', gradle, re.M)
    require(len(code) == len(name) == 1 and int(code[0]) >= FIRST_CODE, "Invalid Gradle version")
    return Version(int(code[0]), name[0])


def apk_version(path):
    badge = output(sdk() / "aapt2", "dump", "badging", path.resolve(strict=True))
    match = re.search(r"^package: name='([^']+)' versionCode='(\d+)' versionName='([^']+)'", badge, re.M)
    require(match and match[1] == PACKAGE and "application-debuggable" not in badge,
            "Wrong package identity or debug APK")
    return Version(int(match[2]), match[3])


def signer(path):
    args = (sdk() / "apksigner", "verify", "--verbose", "--print-certs")
    # Check both the actual platform range and older installer signature readers.
    results = [output(*args, *opts, path.resolve(strict=True))
               for opts in ([], ["--min-sdk-version", "21"])]
    for result in results:
        require(re.search(r"^Verifies$", result, re.M) and "Number of signers: 1" in result,
                "Signatures failed verification")
    for scheme in ("v1", "v2", "v3"):
        require(re.search(rf"^Verified using {scheme} scheme .*: true$", results[1], re.M),
                f"Missing {scheme} signature")
    certs = set(re.findall(r"certificate SHA-256 digest: ([0-9a-f]{64})$", "\n".join(results), re.M))
    require(len(certs) == 1, "Expected exactly one certificate across signing schemes")
    return certs.pop()


def signed(path, expected, previous=None):
    version = apk_version(path)
    require(signer(path) == expected, "Signing certificate does not match the enrolled key")
    if previous is not None:
        require(signer(previous) == expected, "Previous release certificate mismatch")
        require(version.code > apk_version(previous).code, "versionCode must increase")
    return version


def check_package(path):
    require(apk_version(path) == project_version(), "APK does not match this checkout")
    subprocess.run(["bash", ROOT / "tools/check-experimental.sh", path.resolve()], check=True)


def candidate(path):
    check_package(path)
    bad = subprocess.run([sdk() / "apksigner", "verify", path.resolve()],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    require(bad.returncode == 1, "Candidate must be unsigned")
    with zipfile.ZipFile(path) as z:
        require(len(set(z.namelist())) == len(z.namelist()), "Duplicate ZIP entries")
        require(not any(re.fullmatch(r"META-INF/[^/]+\.(SF|RSA|EC|DSA)", n, re.I)
                        for n in z.namelist()), "Unexpected signing metadata")


def private_key(path):
    require(path and path.is_file() and not path.resolve().is_relative_to(ROOT),
            "Use a private PKCS12 file outside the repository")
    require(not os.environ.get("CI") and sys.stdin.isatty() and sys.stdout.isatty() and sys.stderr.isatty(),
            "Use the owner's private interactive terminal, never CI")
    require(path.stat().st_mode & 0o077 == 0, "Restrict the keystore file to its owner")


def sign_apk(source, key, target):
    private_key(key)
    require(not target.exists(), "Refusing to replace an existing APK")
    # The JDK tool prompts directly at the terminal. No password argument, pipe or CI secret.
    subprocess.run([sdk() / "apksigner", "sign", "--ks", key.resolve(), "--ks-key-alias", ALIAS,
                    "--ks-type", "PKCS12", "--v1-signing-enabled", "true",
                    "--v2-signing-enabled", "true", "--v3-signing-enabled", "true",
                    "--v4-signing-enabled", "false", "--out", target, source], check=True)


def probe(folder, package="org.example.dsh.recovery", code=1):
    manifest = folder / "AndroidManifest.xml"
    manifest.write_text(f'<manifest xmlns:android="http://schemas.android.com/apk/res/android" '
                        f'package="{package}" android:versionCode="{code}" android:versionName="0.0.{code}">'
                        '<uses-sdk android:minSdkVersion="29" android:targetSdkVersion="36"/>'
                        '<application android:hasCode="false"/></manifest>')
    path = folder / f"probe-{code}.apk"
    subprocess.run([sdk() / "aapt2", "link", "-I", sdk().parents[1] / "platforms/android-37.2/android.jar",
                    "--manifest", manifest, "-o", path], check=True)
    return path


def recovery(key, backup):
    private_key(key)
    private_key(backup)
    require(not key.samefile(backup), "Restore the offline backup as a separate copy")
    with tempfile.TemporaryDirectory() as temp:
        folder = Path(temp)
        unsigned = probe(folder)
        primary, restored = folder / "primary.apk", folder / "restored.apk"
        sign_apk(unsigned, key, primary)
        sign_apk(unsigned, backup, restored)
        actual = signer(primary)
        require(actual == signer(restored) and actual not in OLD, "Restored signing identity mismatch")
        if PIN.read_text().strip() != "UNCONFIGURED":
            require(actual == pin(), "Changing the experimental signer is prohibited")
        print("Verified public certificate SHA-256")
        print(actual)
        return actual


def verified_copy(directory, source, expected, digest):
    require(re.fullmatch("[0-9a-f]{64}", digest), "Supply the SHA-256 from the trusted prepare terminal")
    receipt = (directory / "approval.txt").read_text().splitlines()
    require(len(receipt) == 4 and receipt[0] == expected and receipt[1].isdigit()
            and FIRST_CODE - 1 <= int(receipt[1]) < project_version().code and receipt[2].isdigit()
            and receipt[3] == digest, "Use the prepared experimental candidate")
    require((directory / "candidate.commit").read_text().strip() ==
            output("git", "-C", ROOT, "rev-parse", "HEAD"), "Use the tested experimental checkout")
    require(not output("git", "-C", ROOT, "status", "--porcelain", "--untracked-files=no"),
            "Use a clean checkout")
    require((directory / "candidate.sha256").read_text().strip() == digest + "  candidate.apk",
            "Candidate hash mismatch")
    original = directory / "candidate.apk"
    require(original.is_file() and not original.is_symlink() and original.stat().st_size < 300_000_000,
            "Invalid candidate file")
    shutil.copyfile(original, source)
    require(sha(source) == digest, "Candidate hash mismatch")


def sign(directory, key, backup, digest):
    expected = pin()
    target = directory / project_version().asset
    require(not target.exists(), "Output already exists")
    # Keep the exact checked bytes on the signing machine throughout all password prompts.
    with tempfile.TemporaryDirectory() as temp:
        source, result = Path(temp) / "unsigned.apk", Path(temp) / "signed.apk"
        verified_copy(directory, source, expected, digest)
        candidate(source)
        require(recovery(key, backup) == expected, "Unenrolled signer")
        sign_apk(source, key, result)
        require(signed(result, expected) == project_version(), "Version mismatch")
        check_package(result)
        with tempfile.TemporaryDirectory(dir=directory) as staging:
            ready = Path(staging) / "ready.apk"
            shutil.copyfile(result, ready)
            require(sha(ready) == sha(result), "Output hash mismatch")
            os.link(ready, target)
    print(target.name, sha(target))


def main():
    arg = argparse.ArgumentParser(description=__doc__)
    commands = arg.add_subparsers(dest="cmd", required=True)
    commands.add_parser("candidate").add_argument("apk", type=Path)
    for action in ["recover", "sign"]:
        cmd = commands.add_parser(action)
        cmd.add_argument("key", type=Path)
        cmd.add_argument("restored_copy", type=Path)
        if action == "sign":
            cmd.add_argument("directory", type=Path)
            cmd.add_argument("--sha256", required=True, help="APK digest independently recorded at prepare")
    args = arg.parse_args()
    if args.cmd == "candidate":
        candidate(args.apk)
        print("Unsigned candidate only. SHA-256", sha(args.apk))
    elif args.cmd == "recover":
        recovery(args.key, args.restored_copy)
    else:
        sign(args.directory, args.key, args.restored_copy, args.sha256)


if __name__ == "__main__":
    try:
        main()
    except Refused as error:
        sys.exit(str(error))
    except (OSError, subprocess.SubprocessError, zipfile.BadZipFile):
        sys.exit("Stopped. Check Android SDK, key, backup and input files.")
