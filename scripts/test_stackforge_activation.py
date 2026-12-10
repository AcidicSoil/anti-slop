"""Check all Stackforge setup activation declarations and distributable assets."""

import json
import os
import shutil
import subprocess
import tempfile
import tomllib
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "stackforge.setups.toml"

NODE_SETUPS = {"typescript", "effect", "stylex"}
NATIVE_SETUPS = {"python", "rust", "go"}


class StackforgeActivationTest(unittest.TestCase):
    def setUp(self):
        self.setups = tomllib.loads(MANIFEST.read_text())["setups"]

    def test_every_setup_has_verification_and_existing_assets(self):
        self.assertEqual(set(self.setups), NODE_SETUPS | NATIVE_SETUPS | {"codehygiene"})
        for name, setup in self.setups.items():
            with self.subTest(name=name):
                self.assertTrue(setup["activation"]["verify"])
                self.assertTrue(setup["files"])
                for source in setup["files"].values():
                    self.assertTrue((ROOT / source).exists(), (name, source))

    def test_node_checks_are_declared_and_connected_to_lint(self):
        for name in NODE_SETUPS:
            with self.subTest(name=name):
                setup = self.setups[name]
                (check,) = setup["activation"]["scripts"]["lint"]
                self.assertIn(check, setup["package_json"]["scripts"])
                self.assertEqual(
                    setup["activation"]["verify"],
                    [["node-package-manager", "run", check]],
                )

    def test_every_setup_registers_an_executable_mise_task(self):
        for name, setup in self.setups.items():
            with self.subTest(setup=name):
                advisory = name == "codehygiene"
                task_name = f"review:{name}" if advisory else f"lint:{name}"
                directory = "review" if advisory else "lint"
                task_file = f".mise/tasks/{directory}/{name}.toml"
                self.assertIn(task_file, setup["files"])
                file = ROOT / setup["files"][task_file]
                task = tomllib.loads(file.read_text())
                self.assertEqual(
                    set(task),
                    {task_name},
                    f"{name} must expose its named Mise task",
                )
                invocation = task[task_name]["run"]
                if name in NODE_SETUPS:
                    (child,) = setup["activation"]["scripts"]["lint"]
                    self.assertEqual(invocation, f"{'pnpm' if name.startswith('preferred-lint') else 'npm'} run {child}")
                elif advisory:
                    self.assertEqual(
                        invocation,
                        "bash tools/anti-slop/codehygiene/run.sh",
                    )
                else:
                    self.assertEqual(invocation, " ".join(setup["activation"]["verify"][0][:2]))

    def test_superseded_setups_and_assets_are_removed(self):
        for name in ("shadcn", "preferred-lint-shadcn", "css-tailwind", "css"):
            self.assertNotIn(name, self.setups)
        for path in ("integrations/shadcn-lint", "languages/shadcn",
                     "integrations/mise-tasks/css-tailwind", "integrations/mise-tasks/css",
                     "languages/css", "skills/install-anti-slop-css"):
            self.assertFalse((ROOT / path).exists(), path)
        self.assertNotIn("@shadcn/lint", json.loads((ROOT / "package.json").read_text())["devDependencies"])

    def test_upstream_quality_has_single_owner(self):
        names = {
            "no-array-filter-map", "no-chained-type-assertions",
            "no-conditional-empty-object-spread", "no-known-value-widening",
            "no-object-parameters", "no-reduce-accumulator-copy",
            "no-reflect-apply", "no-reflect-get", "no-unknown-returns",
            "no-unknown-type-aliases", "no-unsafe-dictionary-type",
            "no-widen-then-assert",
        }
        for name in names:
            self.assertFalse((ROOT / "src/rules" / f"{name}.ts").exists(), name)
            self.assertFalse((ROOT / "skills/install-anti-slop/assets/anti-slop/rules" / f"{name}.ts").exists(), name)
            for path in ("src/index.ts", "integrations/oxlint.config.ts"):
                self.assertNotIn(f'"{name}"', (ROOT / path).read_text())
                self.assertNotIn(f'"anti-slop/{name}"', (ROOT / path).read_text())
        for name in ("cloudflare", "landmines", "preferred-lint"):
            self.assertNotIn(name, self.setups)

    def test_published_quality_rule_contracts(self):
        fixture = os.environ.get("SYSTOMIC_TEST_PROJECT")
        if not fixture:
            self.skipTest("set SYSTOMIC_TEST_PROJECT to the published lint fixture")
        with tempfile.TemporaryDirectory(prefix="upstream-quality-") as directory:
            project = Path(directory)
            (project / "node_modules").symlink_to(Path(fixture).resolve() / "node_modules")
            tests = project / "tests"
            shutil.copytree(ROOT / "scripts/upstream-quality", tests)
            for test in sorted(tests.glob("*.test.ts")):
                with self.subTest(rule=test.stem):
                    result = subprocess.run(["node", str(test)], cwd=project, capture_output=True, text=True, timeout=30)
                    self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_typescript_setup_enforces_suppression_preflight(self):
        setup = self.setups["typescript"]
        command = setup["package_json"]["scripts"]["lint:anti-slop"]
        self.assertEqual(
            command.split(" && ", 1)[0],
            "node tools/oxlint/anti-slop/check-suppressions.mjs",
        )
        self.assertIn("oxc-parser", setup["package_json"]["devDependencies"])
        self.assertTrue((ROOT / "src/check-suppressions.mjs").exists())

    def test_effect_is_the_specialized_baseline(self):
        self.assertEqual(self.setups["effect"]["recommendation"]["dependencies"], ["effect"])
        self.assertNotIn("recommendation", self.setups["typescript"])
        self.assertNotIn("preferred-lint", self.setups)

    def test_stylex_does_not_pin_oxlint(self):
        self.assertIs(self.setups["stylex"]["package_json"]["devDependencies"]["oxlint"], True)

    def test_effect_setup_uses_existing_plugin_and_official_diagnostics_in_one_pass(self):
        setup = self.setups["effect"]
        files = setup["files"]
        self.assertEqual(files["tools/oxlint/anti-slop"], "src")
        self.assertEqual(files["oxlint.anti-slop.config.ts"], "integrations/oxlint.config.ts")
        config = (ROOT / files["oxlint.anti-slop.effect.config.ts"]).read_text()
        self.assertIn('from "@effect/tsgo/oxlint-presets"', config)
        self.assertIn("...baseConfig,", config)
        self.assertIn("extends: [recommended]", config)
        self.assertIn("...(baseConfig.jsPlugins ?? [])", config)
        self.assertIn("...baseConfig.rules", config)
        self.assertIn('specifier: "./tools/oxlint/anti-slop/effect/index.ts"', config)
        for rule in (
            "no-manual-effect-error-tag",
            "no-manual-tag-comparison",
            "no-manual-tagged-construction",
            "no-service-constructor-imports",
            "prefer-effect-match",
        ):
            self.assertIn(f'"anti-slop-effect/{rule}": "error"', config)
        deps = setup["package_json"]["devDependencies"]
        for package in ("@effect/tsgo", "oxlint", "oxlint-tsgolint", "@oxlint/plugins", "typescript"):
            self.assertIn(package, deps)
        command = setup["package_json"]["scripts"]["lint:anti-slop"]
        self.assertEqual(
            command,
            "node tools/oxlint/anti-slop/check-suppressions.mjs && "
            "effect-tsgo oxlint --config oxlint.anti-slop.effect.config.ts .",
        )
        self.assertNotIn("prepare", setup["package_json"]["scripts"])

    def test_codehygiene_keeps_advisory_semantics(self):
        setup = self.setups["codehygiene"]
        self.assertNotIn("package_json", setup)
        self.assertNotIn("scripts", setup["activation"])
        self.assertEqual(setup["activation"]["verify"][0][-1], "--help")


if __name__ == "__main__":
    unittest.main()
