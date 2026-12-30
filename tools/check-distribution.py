#!/usr/bin/env python3
"""Check source distribution invariants offline, in a checkout or exported source tree."""
import hashlib
import json
import re
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path

root = Path(__file__).resolve().parents[1]
licenses = root / "app/src/main/assets/licenses"
package = "app.dsh.harness.experimental"


def require(ok, message):
    if not ok:
        raise SystemExit("Distribution check failed: " + message)


def read(name):
    return (root / name).read_text(encoding="utf-8")


def load(name):
    return json.loads(read(name))


require(hashlib.sha256((root / "LICENSE").read_bytes()).hexdigest() ==
        "cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30", "Apache license")
for source, copy in [
    ("LICENSE", "Apache-2.0.txt"), ("NOTICE", "NOTICE.txt"),
    ("MODIFICATIONS.md", "MODIFICATIONS.md"), ("THIRD_PARTY.md", "THIRD_PARTY.md"),
    ("js/packages/llm-service-lite/LICENSE", "dsh-llm-service-lite-MIT.txt"),
]:
    require((root / source).read_bytes() == (licenses / copy).read_bytes(), "sync " + copy)
for name in ("DeepSeek-Harness-MIT", "Android-plugins-MIT", "dsh-llm-service-lite-MIT"):
    require("Permission is hereby granted" in read(licenses / (name + ".txt")), name)
for link in re.findall(r"\((app/src/main/assets/licenses/[^)]+)\)", read("THIRD_PARTY.md")):
    require((root / link).is_file(), "missing " + link)
section = read("MODIFICATIONS.md").split("## 修改过的上游文件")[1].split("\n## ")[0]
modified = re.findall(r"^- `([^`]+)`$", section, re.M)
require(modified, "empty change list")
for name in modified:
    require("Modified by the independent DSH project." in read(name)[:300], name)

version = load("js/engine/package.json")["dependencies"]["@deepseek-ai/dsh"]
lock = load("js/engine/package-lock.json")["packages"]
require(version == lock[""]["dependencies"]["@deepseek-ai/dsh"] ==
        lock["node_modules/@deepseek-ai/dsh"]["version"], "engine lock mismatch")
require(version in read("NOTICE"), "update engine attribution")
for name, entry in lock.items():
    if not name:
        continue
    require(entry.get("resolved", "").startswith("https://registry.npmjs.org/") and
            re.fullmatch(r"sha512-[A-Za-z0-9+/]{86}==", entry.get("integrity", "")),
            "untrusted or unpinned package " + name)
    if name.startswith("node_modules/@deepseek-ai/dsh"):
        require(entry["version"] == version, "mixed Harness versions " + name)
for addon in ("node-pty", "node-addon-api", "@deepseek-ai/node-addon-system"):
    native = read("native/build.sh")
    key = {"node-pty": "NODE_PTY_VERSION", "node-addon-api": "NAA_PTY_VERSION",
           "@deepseek-ai/node-addon-system": "NODE_ADDON_SYSTEM_VERSION"}[addon]
    require(re.search(r"^" + key + "=" + re.escape(lock["node_modules/" + addon]["version"]) + r"(?: |$)", native, re.M),
            "native ABI input mismatch " + addon)
gradle = read("app/build.gradle.kts")
require(f'applicationId = "{package}"' in gradle, "application ID")
require('gradleProperty("dsh.releaseRepo").orNull.orEmpty()' in gradle, "update defaults")
require("signingConfig = null" in gradle and "signingConfigs" not in gradle, "unsigned releases only")
require('android:scheme="${applicationId}"' in read("app/src/main/AndroidManifest.xml"), "login callback identity")
require(f'PACKAGE = "{package}"' in read("tools/make-update-manifest.py"), "update package")
require('GH_REPO="${GH_REPO:-}"' in read("native/prebuilt.sh"), "native release defaults")
shortcuts = ET.parse(root / "app/src/main/res/xml/shortcuts.xml")
targets = [i.get("{http://schemas.android.com/apk/res/android}targetPackage")
           for i in shortcuts.iter("intent")]
require(targets and set(targets) == {package}, "shortcut packages")
debug_shortcuts = read("app/src/debug/res/xml/shortcuts.xml")
require(debug_shortcuts == read("app/src/main/res/xml/shortcuts.xml").replace(package, package + ".debug"), "debug shortcut targets")
require('applicationIdSuffix = ".debug"' in gradle, "debug package")
pin = read("release/experimental-signer.sha256").strip()
require(pin == "UNCONFIGURED" or re.fullmatch("[0-9a-f]{64}", pin), "public certificate pin")
require(pin == "UNCONFIGURED" or pin != read("release/signer.sha256").strip(), "shared signing identity")
workflow = read(".github/workflows/experimental-candidate.yml")
require("contents: read" in workflow and "write" not in workflow and "secrets." not in workflow
        and "dsh.releaseRepo=wangyuko/dsh" in workflow and "gh release" not in workflow, "read-only candidate")
if (root / "update/experimental.json").exists():
    manifest = load("update/experimental.json")
    require(manifest["packageName"] == package and manifest["signerSha256"] == pin and
            re.fullmatch("[0-9a-f]{64}", manifest["signerSha256"]) and
            "jackwener/dsh-android" not in str(manifest["apk"]["urls"]).lower(),
            "check update identity and signer")
if (root / ".git").exists():
    files = subprocess.check_output(["git", "ls-files", "-z"], cwd=root).decode().split("\0")
else:
    files = [str(p.relative_to(root)) for p in root.rglob("*") if p.is_file()]
for path in files:
    require(not re.search(r"(^|/)(\.env(\..*)?|local\.properties|key\.properties|keystore\.properties)$"
                          r"|\.(apk|aab|pem|key|jks|keystore|p12|pfx)$|^(toolchains|secrets)/",
                          path, re.I), "private or generated file " + path)
print(f"OK: {len(modified)} modified upstream files, license copies, Harness {version}, {package}, release defaults")
