import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from restoreproof import BackupError, create_backup, restore_backup, verify_backup


class RestoreProofTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name).resolve()
        self.source = self.root / "source"
        self.source.mkdir()
        (self.source / "one.txt").write_bytes(b"abc")
        (self.source / "nested").mkdir()
        (self.source / "nested" / "empty.dat").write_bytes(b"")
        (self.source / "nested" / "binary.dat").write_bytes(bytes(range(256)) * 9000)
        self.backup = self.root / "backup"
        self.restored = self.root / "restored"

    def make_backup(self):
        return create_backup(self.source, self.backup)

    def manifest(self):
        return json.loads((self.backup / "manifest.json").read_text(encoding="utf-8"))

    def save_manifest(self, data):
        (self.backup / "manifest.json").write_text(json.dumps(data), encoding="utf-8")

    def test_backup_hashes_count_bytes(self):
        report = self.make_backup()
        self.assertEqual(report["files"], 3)
        self.assertEqual(report["bytes"], 3 + 256 * 9000)
        self.assertTrue(report["ok"])
        records = {r["path"]: r for r in self.manifest()["files"]}
        self.assertEqual(records["one.txt"]["sha256"], hashlib.sha256(b"abc").hexdigest())

    def test_verify_clean(self):
        self.make_backup()
        self.assertEqual(verify_backup(self.backup)["issues"], [])
        self.assertTrue(verify_backup(self.backup)["ok"])

    def test_restore_does_not_change_source(self):
        self.make_backup()
        report = restore_backup(self.backup, self.restored)
        self.assertTrue(report["ok"])
        for original in self.source.rglob("*"):
            if original.is_file():
                self.assertEqual(original.read_bytes(), (self.restored / original.relative_to(self.source)).read_bytes())

    def test_modified_same_size(self):
        self.make_backup()
        (self.backup / "data" / "one.txt").write_bytes(b"abd")
        self.assertEqual(verify_backup(self.backup)["issues"], [{"path": "one.txt", "kind": "modified"}])

    def test_missing_and_unexpected(self):
        self.make_backup()
        (self.backup / "data" / "one.txt").unlink()
        (self.backup / "data" / "extra.txt").write_bytes(b"extra")
        report = verify_backup(self.backup)
        self.assertFalse(report["ok"])
        self.assertEqual({i["kind"] for i in report["issues"]}, {"missing", "unexpected"})

    def test_corrupted_backup_not_restored(self):
        self.make_backup()
        (self.backup / "data" / "one.txt").write_bytes(b"invalid")
        with self.assertRaises(BackupError):
            restore_backup(self.backup, self.restored)
        self.assertFalse(self.restored.exists())

    def test_refuse_existing_destination(self):
        self.make_backup()
        with self.assertRaises(BackupError):
            create_backup(self.source, self.backup)
        self.restored.mkdir()
        marker = self.restored / "untouched.txt"
        marker.write_bytes(b"keep")
        with self.assertRaises(BackupError):
            restore_backup(self.backup, self.restored)
        self.assertEqual(marker.read_bytes(), b"keep")

    def test_refuse_nested_paths(self):
        with self.assertRaises(BackupError):
            create_backup(self.source, self.source / "nested-backup")
        self.make_backup()
        with self.assertRaises(BackupError):
            restore_backup(self.backup, self.backup / "nested-restore")

    def test_manifest_traversal_and_windows_paths(self):
        self.make_backup()
        for name in ("../escape.txt", "/absolute", "C:/absolute", "dir\\..\\escape", "dir/NUL", "dir//double"):
            with self.subTest(name=name):
                manifest = self.manifest()
                manifest["files"][0]["path"] = name
                self.save_manifest(manifest)
                with self.assertRaises(BackupError):
                    verify_backup(self.backup)

    def test_manifest_invalid_hash_and_size(self):
        self.make_backup()
        manifest = self.manifest()
        for field, value in (("sha256", "invalid"), ("size", -1), ("size", True)):
            with self.subTest(field=field, value=value):
                corrupt = json.loads(json.dumps(manifest))
                corrupt["files"][0][field] = value
                self.save_manifest(corrupt)
                with self.assertRaises(BackupError):
                    verify_backup(self.backup)

    def test_manifest_case_collision(self):
        self.make_backup()
        manifest = self.manifest()
        new = dict(manifest["files"][0])
        new["path"] = new["path"].upper()
        manifest["files"].append(new)
        self.save_manifest(manifest)
        with self.assertRaises(BackupError):
            verify_backup(self.backup)

    def test_manifest_duplicate_json_key(self):
        self.make_backup()
        (self.backup / "manifest.json").write_text('{"version":1,"version":1}', encoding="utf-8")
        with self.assertRaises(BackupError):
            verify_backup(self.backup)

    def test_deep_manifest_is_reported_as_invalid_backup(self):
        self.make_backup()
        (self.backup / "manifest.json").write_text("[" * 10000 + "null" + "]" * 10000)
        with self.assertRaises(BackupError):
            verify_backup(self.backup)

    @unittest.skipUnless(os.name == "posix", "Requires POSIX byte filenames")
    def test_source_non_utf8_filename_refused_before_copy(self):
        raw = os.fsencode(self.source) + b"/invalid-\xff.txt"
        try:
            with open(raw, "xb") as output:
                output.write(b"content")
        except OSError as exc:
            self.skipTest(f"Filesystem requires UTF-8 filenames: {exc}")
        with self.assertRaises(BackupError):
            self.make_backup()
        self.assertFalse(self.backup.exists())

    def test_manifest_file_parent_conflict(self):
        self.make_backup()
        manifest = self.manifest()
        new = dict(manifest["files"][0])
        new["path"] = manifest["files"][0]["path"] + "/child"
        manifest["files"].append(new)
        self.save_manifest(manifest)
        with self.assertRaises(BackupError):
            verify_backup(self.backup)

    def test_symlink_rejected(self):
        link = self.source / "link"
        try:
            link.symlink_to(self.source / "one.txt")
        except (OSError, NotImplementedError):
            self.skipTest("Symlink creation is unavailable")
        with self.assertRaises(BackupError):
            self.make_backup()
        self.assertFalse(self.backup.exists())

    def test_symlink_inside_backup_rejected(self):
        self.make_backup()
        link = self.backup / "data" / "link"
        try:
            link.symlink_to(self.source / "one.txt")
        except (OSError, NotImplementedError):
            self.skipTest("Symlink creation is unavailable")
        with self.assertRaises(BackupError):
            verify_backup(self.backup)

    def test_empty_directory(self):
        empty = self.root / "empty"
        empty.mkdir()
        self.assertEqual(create_backup(empty, self.backup)["files"], 0)
        self.assertTrue(verify_backup(self.backup)["ok"])
        self.assertEqual(restore_backup(self.backup, self.restored)["files"], 0)

    def test_cli_end_to_end_and_return_codes(self):
        def run(*args):
            return subprocess.run([sys.executable, "-m", "restoreproof", *map(str, args)], capture_output=True, text=True)
        result = run("backup", self.source, self.backup)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["files"], 3)
        self.assertEqual(run("verify", self.backup).returncode, 0)
        self.assertEqual(run("restore", self.backup, self.restored).returncode, 0)
        self.assertEqual(run("restore", self.backup, self.restored).returncode, 2)
        (self.backup / "data" / "one.txt").write_bytes(b"bad")
        result = run("verify", self.backup)
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertFalse(json.loads(result.stdout)["ok"])


if __name__ == "__main__":
    unittest.main()
