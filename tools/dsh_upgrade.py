#!/usr/bin/env python3
"""Read-only release identity checks, without access to the device or signing keys."""
import argparse
from dataclasses import dataclass
import hashlib
from pathlib import Path
import re
import subprocess
import sys

# SHA-256 of the published APK -> tag, signer SHA-256, package, versionCode.
KNOWN = {
    "e7022efb58881092e98aa3b1fab5884d42b8883e23905dfbbe9fa30345696aaf": (
        "v0.3.11", "f25bc886ae2ca6a599eb25165da11a5e0e65981c71a506a3e39b5ba8f1fa87f0",
        "app.dsh.harness", 29),
    "0e1d8725942b6df833942c7a9184402c50ffb42a0236018920540891c8a2cb75": (
        "v0.3.11-preview.52149333429", "157471b8b2ede8e5f309a68a3e47ac2616846b372a9aa7c7a6586dd0917b494d",
        "app.dsh.harness", 29),
    "d09d6398d5aec348d7aa6e121e8ce630e417b1799a33a3bf759e073092f6b7df": (
        "v0.3.12-preview", "ddabbdef15940510842d94b34c14b0f438ac0441fec574d97de0f9356984911e",
        "app.dsh.harness.preview0312", 30),
}


@dataclass(frozen=True)
class Apk:
    package: str
    version: int
    signer: str


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def known(path):
    entry = KNOWN.get(digest(path))
    if not entry:
        certificate = Path(__file__).resolve().parents[1] / "release/signer.sha256"
        if certificate.is_file() and re.fullmatch("[a-f0-9]{64}", certificate.read_text().strip()):
            installed = inspect(path)
            if (installed.package == "app.dsh.harness.stable" and installed.version >= 32
                    and installed.signer == certificate.read_text().strip()):
                print("DSH Stable", installed.package, installed.version, installed.signer)
                return installed
        certificate = Path(__file__).resolve().parents[1] / "release/experimental-signer.sha256"
        if certificate.is_file() and re.fullmatch("[a-f0-9]{64}", certificate.read_text().strip()):
            installed = inspect(path)
            if (installed.package == "app.dsh.harness.experimental" and installed.version >= 33
                    and installed.signer == certificate.read_text().strip()):
                print("DSH Experimental", installed.package, installed.version, installed.signer)
                return installed
        raise ValueError("文件与已核验发行身份不匹配，无法判定。")
    tag, signer, package, version = entry
    print(tag, package, version, signer)
    return Apk(package, version, signer)


def inspect(path):
    path = str(path.resolve(strict=True))
    badge = subprocess.run(["aapt2", "dump", "badging", path], capture_output=True,
                           check=True, timeout=60, encoding="utf-8").stdout
    result = subprocess.run(["apksigner", "verify", "--verbose", "--print-certs", path],
                            capture_output=True, check=True, timeout=90, encoding="utf-8").stdout
    pkg = re.search(r"^package: name='([a-zA-Z0-9_.]+)' versionCode='(\d+)'", badge, re.M)
    certs = set(re.findall(r"certificate SHA-256 digest: ([a-fA-F0-9]{64})$", result, re.M))
    if not pkg or len(certs) != 1 or not re.search(r"^Verifies$", result, re.M):
        raise ValueError("包名或签名无法唯一核验。")
    if "application-debuggable" in badge or "native-code: 'arm64-v8a'" not in badge:
        raise ValueError("需为非调试 ARM64 发行包。")
    return Apk(pkg[1], int(pkg[2]), next(iter(certs)).lower())


def gate(old, new):
    if old.package != new.package:
        raise ValueError("包名不同。独立安装无法读取旧版私有数据。")
    if old.signer != new.signer:
        raise ValueError("签名不匹配。请保留旧版，不要卸载或清除数据。")
    if new.version <= old.version:
        raise ValueError("发行版本号未递增。")


def main():
    parser = argparse.ArgumentParser(description="核对安装包文件，不连接手机。")
    parser.add_argument("original", type=Path)
    parser.add_argument("candidate", type=Path, nargs="?")
    args = parser.parse_args()
    old = known(args.original)
    print("仅识别了文件，不能证明手机实际安装了该文件。")
    if args.candidate:
        if inspect(args.original) != old:
            raise ValueError("旧包身份不一致。")
        gate(old, inspect(args.candidate))
        print("通过同包名、同证书与版本递增检查。仍需在测试设备验证安装和数据保留。")


if __name__ == "__main__":
    try:
        main()
    except ValueError as error:
        sys.exit(str(error))
    except (OSError, subprocess.SubprocessError):
        sys.exit("核验失败。检查 APK 及 PATH 上的官方 aapt2、apksigner 和 Java。")
