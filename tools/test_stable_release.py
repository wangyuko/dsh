#!/usr/bin/env python3
"""Disposable non-production fixtures. Never use the app APK or production keys."""
import os
from pathlib import Path
import secrets
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import stable_release as s
import publish_stable as p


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
            for code in ([31, 32, 33] if role == "test" else [34]):
                result = cls.folder / f"signed-{code}.apk"
                unsigned = s.probe(cls.folder, cls.package, code)
                subprocess.run([s.sdk() / "apksigner", "sign", "--ks", copy if code == 33 else store,
                                "--ks-pass", "env:FIXTURE_PASSWORD", "--v1-signing-enabled", "true",
                                "--v2-signing-enabled", "true", "--v3-signing-enabled", "true",
                                "--v4-signing-enabled", "false", "--out", result, unsigned], env=env, check=True)
                cls.signed[code] = result
                if p.payload(result) != p.payload(unsigned):
                    raise AssertionError("V1 metadata handling changed")
        cls.cert = s.signer(cls.signed[31])

    def test_two_consecutive_increases_and_restored_copy(self):
        with patch.object(s, "PACKAGE", self.package):
            for old, new in [(31, 32), (32, 33)]:
                self.assertEqual(new, s.signed(self.signed[new], self.cert, self.signed[old]).code)

    def test_reject_same_or_lower_code(self):
        with patch.object(s, "PACKAGE", self.package):
            for code in [32, 31]:
                with self.assertRaisesRegex(s.Refused, "increase"):
                    s.signed(self.signed[code], self.cert, self.signed[32])

    def test_wrong_key_or_wrong_package(self):
        with self.assertRaisesRegex(s.Refused, "package"):
            s.signed(self.signed[31], self.cert)
        with patch.object(s, "PACKAGE", self.package):
            with self.assertRaisesRegex(s.Refused, "certificate"):
                s.signed(self.signed[34], self.cert)
            with self.assertRaisesRegex(s.Refused, "certificate"):
                s.signed(self.signed[32], self.cert, self.signed[34])

    def test_tamper(self):
        tampered = self.folder / "damaged.apk"
        data = bytearray(self.signed[31].read_bytes())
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

    def test_history(self):
        origin = s.Version(31, "0.3.13")
        newer = s.Version(32, "0.3.14")
        p.advance(origin, [])
        p.advance(newer, [origin])
        for new, old in [(origin, [origin]), (newer, []), (origin, [newer]), (s.Version(32, origin.name), [origin]),
                         (newer, [origin, origin]), (s.Version(33, "0.3.15"), [origin, s.Version(34, "0.3.16")])]:
            with self.assertRaises(s.Refused):
                p.advance(new, old)

    def test_manual_main_only(self):
        repo = {"full_name": p.REPO}
        run = dict(head_repository=repo, repository=repo, head_branch="main", path=p.WORKFLOW,
                   head_sha="tested", event="workflow_dispatch", status="completed", conclusion="success")
        p.authorize(run, "tested")
        for key, value in dict(head_repository={"full_name": "untrusted/fork"}, head_branch="feature",
                               event="push", head_sha="old", path="other", status="queued", conclusion="failure").items():
            with self.assertRaises(s.Refused):
                p.authorize({**run, key: value}, "tested")


if __name__ == "__main__":
    unittest.main(verbosity=2)
