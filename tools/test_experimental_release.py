#!/usr/bin/env python3
"""Disposable non-production fixtures. Never use the app APK or production keys."""
import contextlib
import io
import json
import os
from pathlib import Path
import secrets
import shutil
import subprocess
import tempfile
import unittest
import zipfile
from unittest.mock import patch

import experimental_release as s
import publish_experimental as p


class IdentityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.temp.cleanup)
        cls.folder = Path(cls.temp.name)
        cls.package = "org.example.dsh.upgradetest"
        env = dict(os.environ, FIXTURE_PASSWORD=secrets.token_hex(24))
        cls.signed = {}
        for role in ("test", "wrong"):
            store = cls.folder / (role + ".p12")
            subprocess.run(["keytool", "-genkeypair", "-alias", "fixture", "-keyalg", "RSA", "-keysize", "2048",
                            "-validity", "3", "-dname", "CN=Temporary upgrade test only", "-storetype", "PKCS12",
                            "-keystore", store, "-storepass:env", "FIXTURE_PASSWORD"], check=True, env=env,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            if role == "test":
                copy = cls.folder / "restored-fixture.p12"
                shutil.copyfile(store, copy)
            for code in ([33, 34, 35] if role == "test" else [36]):
                result = cls.folder / f"signed-{code}.apk"
                unsigned = s.probe(cls.folder, cls.package, code)
                subprocess.run([s.sdk() / "apksigner", "sign", "--ks", copy if code == 35 else store,
                                "--ks-pass", "env:FIXTURE_PASSWORD", "--v1-signing-enabled", "true",
                                "--v2-signing-enabled", "true", "--v3-signing-enabled", "true",
                                "--v4-signing-enabled", "false", "--out", result, unsigned], env=env, check=True)
                cls.signed[code] = result
                if p.payload(result) != p.payload(unsigned):
                    raise AssertionError("V1 metadata handling changed")
        cls.cert = s.signer(cls.signed[33])

    def test_two_consecutive_increases_and_restored_copy(self):
        with patch.object(s, "PACKAGE", self.package):
            for old, new in [(33, 34), (34, 35)]:
                self.assertEqual(new, s.signed(self.signed[new], self.cert, self.signed[old]).code)

    def test_reject_same_or_lower_code(self):
        with patch.object(s, "PACKAGE", self.package):
            for code in [34, 33]:
                with self.assertRaisesRegex(s.Refused, "increase"):
                    s.signed(self.signed[code], self.cert, self.signed[34])

    def test_wrong_key_or_wrong_package(self):
        with self.assertRaisesRegex(s.Refused, "package"):
            s.signed(self.signed[33], self.cert)
        with patch.object(s, "PACKAGE", self.package):
            with self.assertRaisesRegex(s.Refused, "certificate"):
                s.signed(self.signed[36], self.cert)
            with self.assertRaisesRegex(s.Refused, "certificate"):
                s.signed(self.signed[34], self.cert, self.signed[36])

    def test_tamper(self):
        tampered = self.folder / "damaged.apk"
        data = bytearray(self.signed[33].read_bytes())
        data[60] ^= 1
        tampered.write_bytes(data)
        with self.assertRaises((s.Refused, subprocess.CalledProcessError)):
            s.signer(tampered)

    def test_fail_closed(self):
        missing = self.folder / "absent"
        with self.assertRaises(s.Refused):
            s.pin(missing)
        with self.assertRaises(s.Refused):
            s.private_key(missing)
        for bad in ("UNCONFIGURED", "", "0" * 64, *s.OLD):
            missing.write_text(bad)
            with self.assertRaises(s.Refused):
                s.pin(missing)
        missing.write_text(self.cert)
        self.assertEqual(s.pin(missing), self.cert)

    def test_offline_candidate_must_match_independent_digest_and_head(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            original = folder / "candidate.apk"
            original.write_bytes(b"synthetic")
            digest = s.sha(original)
            approved = folder / "approval.txt"
            approved.write_text(f"{self.cert}\n32\n123\n{digest}\n")
            (folder / "candidate.sha256").write_text(f"{digest}  candidate.apk\n")
            (folder / "candidate.commit").write_text("reviewed\n")
            dest = folder / "snapshot"
            for result in (["other"], ["reviewed", "modified"]):
                with patch.object(s, "output", side_effect=result), self.assertRaises(s.Refused):
                    s.verified_copy(folder, dest, self.cert, digest)
            with patch.object(s, "output", side_effect=["reviewed", ""]):
                s.verified_copy(folder, dest, self.cert, digest)
            original.write_bytes(b"changed")
            self.assertEqual(s.sha(dest), digest)
            with patch.object(s, "output", side_effect=["reviewed", ""]), self.assertRaises(s.Refused):
                s.verified_copy(folder, folder / "second", self.cert, digest)
            # Replacing the receipt and checksum as well cannot override the external digest.
            approved.write_text(f"{self.cert}\n32\n123\n{s.sha(original)}\n")
            (folder / "candidate.sha256").write_text(f"{s.sha(original)}  candidate.apk\n")
            with self.assertRaises(s.Refused):
                s.verified_copy(folder, folder / "third", self.cert, digest)

    def test_artifact_from_experimental_run_only(self):
        repo = {"full_name": p.REPO}
        run = dict(head_repository=repo, repository=repo, head_branch="release/experimental", path=p.WORKFLOW,
                   head_sha="reviewed", event="push", status="completed", conclusion="success")
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            fixture = self.signed[33]
            archive = folder / "transfer.zip"
            with zipfile.ZipFile(archive, "w") as z:
                z.write(fixture, "candidate.apk")
                z.writestr("candidate.commit", "reviewed\n")
                z.writestr("candidate.sha256", s.sha(fixture) + "  candidate.apk\n")
                z.writestr("notices.zip", b"synthetic")
            record = dict(id=42, name="experimental-unsigned", expired=False, workflow_run={"head_sha": "reviewed"},
                          size_in_bytes=archive.stat().st_size, digest="sha256:" + s.sha(archive))
            def download(cmd, stdout, check):
                self.assertEqual(cmd[-1], f"repos/{p.REPO}/actions/artifacts/42/zip")
                stdout.write(archive.read_bytes())
            def fetch(records):
                with patch.object(p, "api", side_effect=[run, {"artifacts": records}]), \
                        patch.object(subprocess, "run", side_effect=download), patch.object(s, "candidate") as check:
                    found = p.fetch_candidate(123, "reviewed", folder / "output")
                    check.assert_called_once_with(found)
                    self.assertEqual(s.sha(found), s.sha(fixture))
            for records in [[], [record, record], [{**record, "digest": "bad"}],
                            [{**record, "expired": True}], [{**record, "workflow_run": {"head_sha": "other"}}]]:
                with self.assertRaises(s.Refused):
                    fetch(records)
            fetch([record])

    def test_publication_dry_run_and_history(self):
        # GitHub is simulated in memory. Only real SDK verification and the
        # manifest CLI run in subprocesses. Never use the application identity.
        with tempfile.TemporaryDirectory() as tmp, contextlib.ExitStack() as stack:
            folder = Path(tmp)
            for name in ["tools", "release", "work"]:
                (folder / name).mkdir()
            script = Path("tools/make-update-manifest.py")
            (folder / script).write_text((s.ROOT / script).read_text().replace(s.PACKAGE, self.package))
            (folder / "release/experimental-signer.sha256").write_text(self.cert)
            (folder / "release/notes.md").write_text("Synthetic")
            work = folder / "work"
            (work / "notices.zip").write_bytes(b"notices")
            version = s.Version(33, "0.0.33")
            apk = folder / version.asset
            shutil.copyfile(self.signed[33], apk)
            shutil.copyfile(self.folder / "probe-33.apk", work / "candidate.apk")
            stack.enter_context(patch.object(s, "ROOT", folder))
            stack.enter_context(patch.object(s, "PACKAGE", self.package))
            stack.enter_context(patch.object(s, "check_package"))  # Fixture has no ARM libraries.
            stack.enter_context(patch.object(p, "experimental_head", return_value="reviewed"))
            stack.enter_context(patch("sys.stdin.isatty", return_value=True))
            stack.enter_context(patch("builtins.input", return_value=version.tag))
            stack.enter_context(contextlib.redirect_stdout(io.StringIO()))
            releases, uploaded, tags = [], {}, []
            corrupt = True
            def api(path, *args):
                if path == "releases?per_page=100":
                    return [releases]
                if path.startswith("git/matching-refs/tags/"):
                    return tags
                self.assertEqual(path, "commits/" + version.tag)
                return {"sha": "reviewed"}
            real_run = subprocess.run
            def command(cmd, *args, **kwargs):
                if cmd[0] != "gh":
                    if cmd[0] == p.sys.executable:
                        self.assertEqual(cmd[1], folder / script)
                        kwargs["capture_output"] = True
                    else:
                        self.assertIn(cmd[0], [s.sdk() / "apksigner", s.sdk() / "aapt2"])
                    return real_run(cmd, *args, **kwargs)
                if cmd[1:3] == ["release", "create"]:
                    self.assertIn("--draft", cmd)
                    self.assertIn("--prerelease", cmd)
                    self.assertEqual(cmd[cmd.index("--target") + 1], "reviewed")
                    self.assertFalse(releases)
                    assets = []
                    for f in cmd[cmd.index("--notes-file") + 2:]:
                        uploaded[f.name] = f.read_bytes()
                        assets.append({"name": f.name, "digest": "sha256:" + s.sha(f)})
                    if corrupt:
                        assets[0]["digest"] = "incorrect"
                    releases.append(dict(tag_name=version.tag, target_commitish="reviewed", draft=True,
                                         prerelease=True, id=42, assets=assets))
                elif cmd[1] == "api":
                    self.assertIn("draft=false", cmd)
                    self.assertIn("make_latest=false", cmd)
                    self.assertIn(f"repos/{p.REPO}/releases/42", cmd)
                    releases[0]["draft"] = False
                    tags.append({"ref": "refs/tags/" + version.tag})
                else:
                    self.assertEqual(cmd[1:3], ["release", "download"])
                    name = cmd[cmd.index("--pattern") + 1]
                    (Path(cmd[cmd.index("--dir") + 1]) / name).write_bytes(uploaded[name])
            stack.enter_context(patch.object(p, "api", side_effect=api))
            stack.enter_context(patch.object(subprocess, "run", side_effect=command))
            with self.assertRaisesRegex(s.Refused, "Draft digest"):
                p.publish(123, "reviewed", work, apk, self.cert, version)
            self.assertTrue(releases[0]["draft"])
            self.assertFalse(tags)
            releases.clear()
            corrupt = False
            p.publish(123, "reviewed", work, apk, self.cert, version)
            self.assertFalse(releases[0]["draft"])
            self.assertEqual(len(uploaded), 5)
            manifest = json.loads(uploaded["update.json"])
            self.assertEqual(manifest["signerSha256"], self.cert)
            self.assertEqual(manifest["apk"]["sha256"], s.sha(apk))
            self.assertEqual(p.history(self.cert, s.Version(34, "0.0.34")), 33)
            with self.assertRaisesRegex(s.Refused, "identity"):
                p.history("1" * 64, s.Version(34, "0.0.34"))
            with self.assertRaisesRegex(s.Refused, "non-increasing"):
                p.history(self.cert, version)

    def test_history(self):
        origin = s.Version(33, "0.3.15")
        newer = s.Version(34, "0.3.16")
        p.advance(origin, [])
        p.advance(newer, [origin])
        for new, old in [(origin, [origin]), (newer, []), (origin, [newer]), (s.Version(34, origin.name), [origin]),
                         (newer, [origin, origin]), (s.Version(35, "0.3.17"), [origin, s.Version(36, "0.3.18")])]:
            with self.assertRaises(s.Refused):
                p.advance(new, old)

    def test_experimental_branch_only(self):
        repo = {"full_name": p.REPO}
        run = dict(head_repository=repo, repository=repo, head_branch="release/experimental", path=p.WORKFLOW,
                   head_sha="tested", event="push", status="completed", conclusion="success")
        p.authorize(run, "tested")
        for key, value in dict(head_repository={"full_name": "untrusted/fork"}, head_branch="feature",
                               event="workflow_dispatch", head_sha="old", path="other", status="queued", conclusion="failure").items():
            with self.assertRaises(s.Refused):
                p.authorize({**run, key: value}, "tested")


if __name__ == "__main__":
    unittest.main(verbosity=2)
