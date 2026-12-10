"""Validate the reusable Landmines setup contract."""

import json
import tomllib
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONFIG_PATH = "integrations/landmines/recommended.json"


class LandminesSetupTest(unittest.TestCase):
    def test_setup_activates_companion_without_overwriting_consumer_config(self):
        manifest = tomllib.loads((ROOT / "stackforge.setups.toml").read_text())
        self.assertNotIn("landmines", manifest["setups"])
        self.assertNotIn("preferred-lint", manifest["setups"])

        selected = json.loads((ROOT / CONFIG_PATH).read_text())
        self.assertEqual(selected["jsPlugins"], [
            {"name": "landmines", "specifier": "@interfere/landmines"},
        ])
        for rule in ("no-test-doubles", "no-fixed-sleep", "no-flake-masking",
                     "no-unsignaled-poll", "strict-msw", "colocated-tests",
                     "package-exports", "test-file-names", "no-conditional-expect",
                     "no-silent-catch", "no-shared-signal"):
            self.assertEqual(selected["rules"][f"landmines/{rule}"], "error")
        self.assertNotIn("landmines/no-comments", selected["rules"])
        self.assertNotIn("landmines/no-explicit-return-types", selected["rules"])


if __name__ == "__main__":
    unittest.main()
