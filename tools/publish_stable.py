#!/usr/bin/env python3
"""Online part of the stable release. Read GitHub metadata and signed APKs, never key material."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import zipfile

import stable_release as s

REPO = "wangyuko/dsh"
WORKFLOW = ".github/workflows/stable-candidate.yml"


def api(path, *args):
    return json.loads(s.output("gh", "api", f"repos/{REPO}/{path}", *args))


def authorize(run, head):
    s.require(run["head_repository"]["full_name"] == REPO and run["repository"]["full_name"] == REPO
              and run["event"] == "workflow_dispatch" and run["head_branch"] == "main"
              and run["path"] == WORKFLOW and run["head_sha"] == head
              and run["status"] == "completed" and run["conclusion"] == "success",
              "Expected a successful manual candidate run on current main")


def main_head():
    head = api("commits/main")["sha"]
    s.require(s.output("git", "-C", s.ROOT, "rev-parse", "HEAD") == head, "Checkout differs from main")
    s.require(not s.output("git", "-C", s.ROOT, "status", "--porcelain", "--untracked-files=no"),
              "Commit all reviewed source changes first")
    return head


def fetch_candidate(run_id, head, directory):
    run = api(f"actions/runs/{run_id}")
    authorize(run, head)
    response = api(f"actions/runs/{run_id}/artifacts")
    found = [a for a in response["artifacts"] if a["name"] == "stable-unsigned" and not a["expired"]]
    s.require(len(found) == 1 and found[0]["workflow_run"]["head_sha"] == head,
              "No unique current candidate")
    record = found[0]
    s.require(record["size_in_bytes"] < 300_000_000, "Oversized artifact")
    with tempfile.TemporaryDirectory() as temp:
        archive = Path(temp) / "artifact.zip"
        with archive.open("xb") as out:
            subprocess.run(["gh", "api", f"repos/{REPO}/actions/artifacts/{record['id']}/zip"],
                           stdout=out, check=True)
        s.require(record["digest"] == "sha256:" + s.sha(archive), "Artifact digest mismatch")
        with zipfile.ZipFile(archive) as z:
            names = {"candidate.apk", "candidate.sha256", "candidate.commit", "notices.zip"}
            s.require(set(z.namelist()) == names and len(z.namelist()) == len(names)
                      and sum(i.file_size for i in z.infolist()) < 320_000_000, "Unexpected artifact layout")
            directory.mkdir(mode=0o700)
            for name in names:
                with (directory / name).open("xb") as target:
                    target.write(z.read(name))
    apk = directory / "candidate.apk"
    s.require((directory / "candidate.commit").read_text().strip() == head, "Wrong commit")
    s.require((directory / "candidate.sha256").read_text().strip() == s.sha(apk) + "  candidate.apk",
              "Candidate digest mismatch")
    s.candidate(apk)
    return apk


def advance(new, history):
    s.require(new.code >= s.FIRST_CODE, "Invalid stable version")
    if not history:
        s.require(new.code == s.FIRST_CODE, "Missing prior stable release history")
    else:
        s.require(min(v.code for v in history) == s.FIRST_CODE, "Missing first stable release")
        s.require(len(set(v.code for v in history)) == len(history), "Ambiguous release history")
        s.require(new.code > max(v.code for v in history) and new.name not in {v.name for v in history},
                  "Duplicate or non-increasing stable release")


def history(expected, new):
    pages = api("releases?per_page=100", "--paginate", "--slurp")
    releases = [r for page in pages for r in page if r["tag_name"].startswith("stable-v")]
    tags = api("git/matching-refs/tags/stable-v")
    s.require({r["ref"].removeprefix("refs/tags/") for r in tags} ==
              {r["tag_name"] for r in releases}, "Unmatched stable tag or release")
    versions = []
    for release in releases:
        s.require(not release["prerelease"] and not release["draft"], "Review pending stable release first")
        tag = release["tag_name"]
        s.require(re.fullmatch(r"stable-v\d+\.\d+\.\d+", tag), "Unrecognized stable tag")
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)
            download(tag, path, "update.json")
            manifest = json.loads((path / "update.json").read_text())
            version = s.Version(manifest["versionCode"], manifest["versionName"])
            s.require(manifest["packageName"] == s.PACKAGE and version.tag == tag
                      and manifest["signerSha256"] == expected and manifest["apk"]["name"] == version.asset,
                      "Release manifest identity mismatch")
            # Check each actual APK; changing both the pin and the newest metadata cannot reset history.
            download(tag, path, version.asset)
            apk = path / version.asset
            s.require(s.sha(apk) == manifest["apk"]["sha256"] and s.signed(apk, expected) == version,
                      "Published release disagrees with its manifest")
            versions.append(version)
    advance(new, versions)
    return max((v.code for v in versions), default=s.FIRST_CODE - 1)


def download(tag, directory, name):
    subprocess.run(["gh", "release", "download", tag, "--repo", REPO, "--pattern", name,
                    "--dir", directory], check=True)


def payload(path):
    with zipfile.ZipFile(path) as z:
        s.require(len(z.namelist()) == len(set(z.namelist())), "Duplicate APK entries")
        ignored = re.compile(r"META-INF/(MANIFEST\.MF|[^/]+\.(SF|RSA|EC|DSA))", re.I)
        with_hash = {}
        for entry in z.infolist():
            if not ignored.fullmatch(entry.filename):
                with z.open(entry) as data:
                    with_hash[entry.filename] = (entry.compress_type, hashlib.file_digest(data, "sha256").hexdigest())
        return with_hash


def publish(run, head, directory, apk, expected, version):
    s.require(apk.name == version.asset and s.signed(apk, expected) == version, "Unexpected signed APK")
    s.check_package(apk)
    s.require(payload(apk) == payload(directory / "candidate.apk"), "Signed payload differs from tested APK")
    checksum = directory / (apk.name + ".sha256")
    checksum.write_text(f"{s.sha(apk)}  {apk.name}\n")
    notes = s.ROOT / "release/notes.md"
    update = directory / "update.json"
    subprocess.run([sys.executable, s.ROOT / "tools/make-update-manifest.py", apk,
                    "--repo", REPO, "--tag", version.tag, "--expect-signer", expected,
                    "--notes-zh", notes, "--apksigner", s.sdk() / "apksigner",
                    "--aapt2", s.sdk() / "aapt2", "-o", update], check=True)
    cert = directory / "certificate.txt"
    cert.write_text(f"Certificate SHA-256: {expected}\n")
    assets = [apk, checksum, update, cert, directory / "notices.zip"]
    hashes = {a.name: s.sha(a) for a in assets}
    description = directory / "notes.md"
    description.write_text(notes.read_text() + f"\n[构建与测试](https://github.com/{REPO}/actions/runs/{run})"
                           f" · [源码](https://github.com/{REPO}/tree/{head})\n\n"
                           f"SHA-256 \x60{hashes[apk.name]}\x60\n\n证书 SHA-256 \x60{expected}\x60\n")
    print(REPO, head, version.tag, expected, hashes[apk.name], sep="\n")
    s.require(sys.stdin.isatty() and input("Type the exact tag to create and publish this release: ") == version.tag,
              "Not authorized")
    s.require(main_head() == head, "main changed")
    history(expected, version)
    subprocess.run(["gh", "release", "create", version.tag, "--draft", "--target", head, "--repo", REPO,
                    "--title", "DSH Stable " + version.name, "--notes-file", description, *assets], check=True)
    # A partial upload, bad digest, or changed main leaves the draft unpublished.
    drafts = [r for page in api("releases?per_page=100", "--paginate", "--slurp")
              for r in page if r["tag_name"] == version.tag]
    s.require(len(drafts) == 1 and drafts[0]["draft"] and drafts[0]["target_commitish"] == head,
              "Review existing draft")
    draft = drafts[0]
    s.require({a["name"]: a["digest"] for a in draft["assets"]} ==
              {name: "sha256:" + h for name, h in hashes.items()}, "Draft digest mismatch")
    s.require(main_head() == head and not api("git/matching-refs/tags/" + version.tag),
              "main or tags changed during upload")
    subprocess.run(["gh", "api", "--method", "PATCH", f"repos/{REPO}/releases/{draft['id']}",
                    "-F", "draft=false", "-f", "make_latest=true", "--silent"], check=True)
    s.require(api("commits/" + version.tag)["sha"] == head, "Published tag mismatch")
    with tempfile.TemporaryDirectory() as temp:
        for name, digest in hashes.items():
            download(version.tag, temp, name)
            s.require(s.sha(Path(temp) / name) == digest, "Published digest mismatch")
        s.require(s.signed(Path(temp) / version.asset, expected) == version, "Published signature mismatch")
    print(f"https://github.com/{REPO}/releases/tag/{version.tag}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["prepare", "publish"])
    parser.add_argument("run", type=int)
    parser.add_argument("path", type=Path, help="new directory for prepare, signed APK for publish")
    args = parser.parse_args()
    expected, version = s.pin(), s.project_version()
    head = main_head()
    last_code = history(expected, version)
    if args.action == "prepare":
        apk = fetch_candidate(args.run, head, args.path)
        (args.path / "approval.txt").write_text(f"{expected}\n{last_code}\n{args.run}\n{s.sha(apk)}\n")
        print("Main commit and candidate SHA-256", head, s.sha(apk))
    else:
        with tempfile.TemporaryDirectory() as temp:
            directory = Path(temp) / "source"
            fetch_candidate(args.run, head, directory)
            publish(args.run, head, directory, args.path.resolve(), expected, version)


if __name__ == "__main__":
    try:
        main()
    except s.Refused as error:
        sys.exit(str(error))
    except (OSError, subprocess.SubprocessError, ValueError, KeyError, zipfile.BadZipFile):
        sys.exit("Stopped. Inspect GitHub release and draft state before retrying.")
