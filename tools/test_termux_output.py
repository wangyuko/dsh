#!/usr/bin/env python3
"""Test fail-closed output handling with harmless byte strings and no personal files."""
import hashlib
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import termux_owner as owner


class ExclusiveOutput(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name).resolve()
        self.source = self.home / "staged"
        self.source.write_bytes(b"synthetic" * 50_000)
        self.target = self.home / "result"
        self.patch(owner, "HOME", self.home)

    def patch(self, module, attribute, replacement):
        mocked = patch.object(module, attribute, replacement)
        self.addCleanup(mocked.stop)
        return mocked.start()

    def save(self):
        return owner.save_new(self.source, self.target)

    def test_exclusive_private_and_verified(self):
        expected = hashlib.sha256(self.source.read_bytes()).hexdigest()
        self.assertEqual(self.save(), expected)
        self.assertEqual(self.target.stat().st_mode & 0o777, 0o600)
        self.source.write_bytes(b"another")
        with self.assertRaises(FileExistsError):
            self.save()
        self.assertEqual(owner.sha(self.target), expected)

    def test_symlink_and_dangling_symlink(self):
        for referent in [self.source, self.home / "absent"]:
            self.target.symlink_to(referent)
            with self.assertRaises(FileExistsError):
                self.save()
            self.assertTrue(self.target.is_symlink())
            self.target.unlink()
        self.assertEqual(self.source.read_bytes(), b"synthetic" * 50_000)
        self.assertFalse((self.home / "absent").exists())

    def test_interrupt_cleanup(self):
        def interrupted(src, dst, **kwargs):
            dst.write(b"partial")
            raise KeyboardInterrupt
        self.patch(owner.shutil, "copyfileobj", interrupted)
        with self.assertRaises(KeyboardInterrupt):
            self.save()
        self.assertFalse(self.target.exists())
        self.assertTrue(self.source.exists())

    def test_replacement_survives_failed_write(self):
        def replaced(src, dst, **kwargs):
            self.target.unlink()
            self.target.write_bytes(b"someone else")
            raise OSError("interrupted")
        self.patch(owner.shutil, "copyfileobj", replaced)
        with self.assertRaises(OSError):
            self.save()
        self.assertEqual(self.target.read_bytes(), b"someone else")

    def test_corruption_cleanup(self):
        self.patch(owner.shutil, "copyfileobj", lambda src, dst, **kwargs: dst.write(b"wrong"))
        with self.assertRaisesRegex(SystemExit, "checksum"):
            self.save()
        self.assertFalse(self.target.exists())

    def test_sync_error_cleanup(self):
        def failure(fd):
            raise OSError("storage full")
        self.patch(os, "fsync", failure)
        with self.assertRaises(OSError):
            self.save()
        self.assertFalse(self.target.exists())

    def test_insecure_directory(self):
        self.home.chmod(0o755)
        with self.assertRaises(SystemExit):
            self.save()
        self.assertFalse(self.target.exists())

    def test_no_uid_no_write(self):
        self.patch(os, "getuid", None)
        self.patch(os, "geteuid", None)
        with self.assertRaisesRegex(SystemExit, "ownership"):
            self.save()
        self.assertFalse(self.target.exists())

    def test_path_replaced_before_final_check(self):
        def changed(fd):
            self.target.unlink()
            self.target.symlink_to(self.source)
        self.patch(os, "fsync", changed)
        with self.assertRaisesRegex(SystemExit, "path changed"):
            self.save()
        self.assertTrue(self.target.is_symlink())
        self.assertTrue(self.source.is_file())


if __name__ == "__main__":
    unittest.main(verbosity=2)
