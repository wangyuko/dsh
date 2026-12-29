"""Offline tests. Synthetic documents only. Run python3 -B tools/test_dsh_transfer.py."""
import hashlib
import os
from pathlib import Path
import tempfile
import unittest
from unittest import mock

from cryptography.exceptions import InvalidTag

import dsh_workspace as ws
from dsh_upgrade import Apk, gate


class Transfer(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.source = self.root / "selected"
        self.source.mkdir()
        (self.source / "notes").mkdir()
        (self.source / "notes" / "测试.md").write_bytes(b"demo ordinary document")
        (self.source / "fig.png").write_bytes(bytes(range(256)))
        (self.source / "empty.txt").touch()
        self.archive = self.root / "export.dshw"
        self.target = self.root / "new"
        self.password = os.urandom(20).hex()
        self.entries, self.data = ws.snapshot(self.source)

    def encrypted(self):
        return ws.seal(self.entries, self.data, self.password)

    def test_round_trip(self):
        ws.export(self.source, self.archive, self.password, self.entries, self.data)
        blob = self.archive.read_bytes()
        self.assertNotIn("测试.md".encode(), blob)
        self.assertNotIn(b"demo ordinary document", blob)
        self.assertNotIn(self.password.encode(), blob)
        entries, data = ws.unlock(blob, self.password)
        ws.restore(entries, data, self.target)
        ws.compare(self.entries, self.target / "files")
        ws.compare(entries, self.source)
        self.assertEqual((self.target / "files/fig.png").read_bytes(), bytes(range(256)))
        self.assertEqual((self.target / "files/empty.txt").stat().st_size, 0)

    def test_duplicate_import(self):
        ws.restore(self.entries, self.data, self.target)
        with self.assertRaises(FileExistsError):
            ws.restore(self.entries, self.data, self.target)
        ws.compare(self.entries, self.target / "files")

    def test_no_archive_overwrite(self):
        self.archive.write_bytes(b"existing")
        with self.assertRaises(FileExistsError):
            ws.export(self.source, self.archive, self.password, self.entries, self.data)
        self.assertEqual(self.archive.read_bytes(), b"existing")

    def test_no_export_into_source(self):
        with self.assertRaises(ws.Stop):
            ws.export(self.source, self.source / "archive.dshw", self.password, self.entries, self.data)

    def test_corruption_and_wrong_password(self):
        blob = self.encrypted()
        for changed in (blob[:-1], blob[:-1]+bytes([blob[-1]^1]), blob+b"x"):
            with self.assertRaises(InvalidTag):
                ws.unlock(changed, self.password)
        with self.assertRaises(InvalidTag):
            ws.unlock(blob, self.password + "x")

    def test_version_and_length(self):
        blob = self.encrypted()
        changed = ws.MAGIC + b"\x02" + blob[len(ws.MAGIC)+1:]
        for invalid in (changed, b"", blob[:16]):
            with self.assertRaises(ws.Stop):
                ws.unlock(invalid, self.password)

    def test_reject_bad_paths_and_collisions(self):
        def entry(name):
            return [name, 0, hashlib.sha256(b"").hexdigest()]
        for name in ("", ".", "../a.txt", "/a.txt", "a\\b.txt", "d:/a.txt",
                     ".env.txt", "A//a.md", "a.\x00.txt", "dsh-home/a.txt", "con.pdf",
                     "plugins/script.js", "secret.key", "a/\u202eb.txt", "a/\uff0e\uff0e/b.txt"):
            with self.subTest(name=name), self.assertRaises(ws.Stop):
                ws.validate([entry(name)])
        for a, b in (("a.txt", "A.txt"), ("a.txt", "a.txt"), ("a.txt", "a.txt/x.txt"),
                     ("e\u0301.txt", "é.txt"), ("X/a.md", "x/b.md")):
            with self.assertRaises(ws.Stop):
                ws.validate([entry(a), entry(b)])

    def test_links_not_followed(self):
        outside = self.root / "outside.txt"
        outside.write_text("excluded")
        link = self.source / "innocent.txt"
        link.symlink_to(outside)
        with self.assertRaises(ws.Stop):
            ws.snapshot(self.source)
        link.unlink()
        os.link(outside, link)
        with self.assertRaises(ws.Stop):
            ws.snapshot(self.source)

    def test_size_and_count_limits(self):
        for key, value in (("MAX_DATA", 100), ("MAX_FILES", 2)):
            with mock.patch.object(ws, key, value), self.assertRaises(ws.Stop):
                ws.snapshot(self.source)

    def test_io_failure_rolls_back(self):
        written = []
        original = ws.exclusive

        def fail_second(path, data):
            if written:
                raise OSError("simulated disk full")
            original(path, data)
            written.append(path)

        with mock.patch.object(ws, "exclusive", fail_second), self.assertRaises(OSError):
            ws.restore(self.entries, self.data, self.target)
        self.assertFalse(self.target.exists())
        self.assertFalse(written[0].exists())
        ws.compare(self.entries, self.source)

    def test_readback_detects_changes_and_rolls_back(self):
        self.data[0] ^= 1
        with self.assertRaises(ws.Stop):
            ws.restore(self.entries, self.data, self.target)
        self.assertFalse(self.target.exists())
        ws.compare(self.entries, self.source)

    def test_changed_source(self):
        (self.source / "fig.png").write_bytes(b"changed after selection")
        with self.assertRaises(ws.Stop):
            ws.export(self.source, self.archive, self.password, self.entries, self.data)
        self.assertFalse(self.archive.exists())

    def test_empty_and_short_password(self):
        with self.assertRaises(ws.Stop):
            ws.validate([])
        with self.assertRaises(ws.Stop):
            ws.seal(self.entries, self.data, "short")


class Upgrade(unittest.TestCase):
    def test_require_matching_identity_and_increase(self):
        old = Apk("app.test", 29, "first")
        gate(old, Apk("app.test", 30, "first"))
        for new in (old, Apk("app.test", 28, "first"), Apk("app.other", 30, "first"),
                    Apk("app.test", 30, "second")):
            with self.assertRaises(ValueError):
                gate(old, new)


if __name__ == "__main__":
    unittest.main(verbosity=2)
