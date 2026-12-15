import tempfile
import unittest
from pathlib import Path

import package_release as release


class PackageTests(unittest.TestCase):
    def test_round_trip_and_reproducibility(self):
        for target in release.TARGETS:
            with self.subTest(target=target), tempfile.TemporaryDirectory() as temp:
                filename = release.archive_name("0.1.0", target)
                files = {
                    release.binary_name(target): b"fixture binary",
                    "LICENSE": b"fixture license",
                    "README.md": b"fixture documentation",
                }
                first = Path(temp) / filename
                second = Path(temp) / ("second-" + filename)
                release.write_archive(first, target, files)
                release.write_archive(second, target, files)
                self.assertEqual(release.read_archive(first, target), files)
                self.assertEqual(first.read_bytes(), second.read_bytes())

    def test_archive_rejects_unexpected_members(self):
        for target in ("x86_64-unknown-linux-gnu", "x86_64-pc-windows-msvc"):
            with self.subTest(target=target), tempfile.TemporaryDirectory() as temp:
                archive = Path(temp) / release.archive_name("0.1.0", target)
                release.write_archive(archive, target, {"unexpected.txt": b"test"})
                with self.assertRaises(ValueError):
                    release.read_archive(archive, target)
