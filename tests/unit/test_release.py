"""Release identity and path-only publication copies retain real measurements."""
import importlib.metadata
import json
from pathlib import Path
import tomllib
import unittest

import cryptocore
from tests.evidence import original_bytes
from tests.support import ROOT
from tools.publish_evidence import anonymize


class ReleaseTests(unittest.TestCase):
    def test_package_and_build_versions_agree(self):
        project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
        self.assertEqual(project["project"]["version"], "1.0.0")
        self.assertEqual(cryptocore.__version__, "1.0.0")
        self.assertEqual(importlib.metadata.version("cryptocore"), "1.0.0")

    def test_publication_changes_only_path_strings_in_historical_records(self):
        manifest = json.loads((ROOT / "verification/release_v1_publication_manifest.json").read_text(encoding="utf-8"))
        self.assertGreater(len(manifest["files"]), 0)
        for name in manifest["files"]:
            if Path(name).suffix == ".json":
                with self.subTest(file=name):
                    raw = json.loads(original_bytes(name).decode("utf-8-sig"))
                    public = json.loads((ROOT / name).read_text(encoding="utf-8"))
                    self.assertEqual(anonymize(raw, []), public)
