from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from xml.etree import ElementTree as ET

from generate_index_file import generate


class IndexTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.source = self.root / "participants"
        self.source.mkdir()
        self.index = self.root / "index.xml"
        self.index.write_bytes(b"<list/>")

    def test_repeatable_complete_index(self):
        for name in ('z&"name.xml', 'a.xml'):
            (self.source / name).write_text("<participant/>")
        (self.source / "unused.txt").touch()
        (self.source / "folder.xml").mkdir()
        generate(self.root)
        expected = self.index.read_bytes()
        with ThreadPoolExecutor(2) as writers:
            list(writers.map(generate, [self.root, self.root]))
        self.assertEqual(self.index.read_bytes(), expected)
        self.assertEqual([e.get("fileName") for e in ET.parse(self.index).getroot()],
                         ['participants/a.xml', 'participants/z&"name.xml'])

    def test_empty_and_malformed_inputs_keep_previous_output(self):
        with self.assertRaises(ValueError):
            generate(self.root)
        (self.source / "ok.xml").write_text("<participant/>")
        (self.source / "bad.xml").write_text("<participant></participants>")
        (self.source / "merge.xml").write_text("<<<<<<<\n=======\n>>>>>>>")
        with self.assertRaisesRegex(ValueError, "2 malformed"):
            generate(self.root)
        self.assertEqual(self.index.read_bytes(), b"<list/>")

    def test_write_failure_leaves_no_partial_file(self):
        (self.source / "ok.xml").write_text("<participant/>")
        with patch("generate_index_file.os.replace", side_effect=OSError("disk full")):
            with self.assertRaises(OSError):
                generate(self.root)
        self.assertEqual(self.index.read_bytes(), b"<list/>")
        self.assertEqual(set(self.root.iterdir()), {self.source, self.index})
