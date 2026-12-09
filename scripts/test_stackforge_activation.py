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

NODE_SETUPS = {"typescript", "effect", "stylex", "preferred-lint"}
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
        config = (ROOT / "integrations/oxlint.preferred.config.ts").read_text()
        self.assertNotIn("@shadcn/lint", config)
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
        for name in ("cloudflare", "landmines"):
            self.assertNotIn(name, self.setups)
        self.assertIn("@cloudflare/oxlint-config", self.setups["preferred-lint"]["package_json"]["devDependencies"])
        self.assertIn("@interfere/landmines", self.setups["preferred-lint"]["package_json"]["devDependencies"])

    def test_preferred_native_design_plugins_and_correctness(self):
        fixture = os.environ.get("SYSTOMIC_TEST_PROJECT")
        if not fixture:
            self.skipTest("set SYSTOMIC_TEST_PROJECT to a project with the native lint dependencies")
        with tempfile.TemporaryDirectory(prefix="preferred-lint-") as directory:
            project = Path(directory)
            (project / "node_modules").symlink_to(Path(fixture).resolve() / "node_modules")
            (project / "tools/oxlint").mkdir(parents=True)
            (project / "src").mkdir()
            for target, source in self.setups["preferred-lint"]["files"].items():
                if target.startswith(".mise/"):
                    continue
                shutil.copy2(ROOT / source, project / target)
            (project / "package.json").write_text(json.dumps({
                "name": "fixture", "private": True, "type": "module",
                "devDependencies": {"systomic": "0.4.0", "outtrue": "0.7.0", "@shadcn/lint": "legacy"},
            }))
            (project / "src/component.tsx").write_text(
                'export function Component() { debugger; Reflect.get({}, "name"); return <button className="p-[13px] focus:ring-2">Save</button>; }')
            command = [str(project / "node_modules/.bin/oxlint"), "--config",
                       "oxlint.config.ts", "-f", "json", "src"]
            missing = subprocess.run(command, cwd=project, capture_output=True, text=True, check=False, timeout=30)
            self.assertNotEqual(missing.returncode, 0)
            self.assertIn("Systomic requires reviewed project settings", missing.stdout + missing.stderr)
            (project / "oxlint.systomic.config.mjs").write_text(
                'import recommended from "systomic/configs/recommended.json" with { type: "json" };\n'
                'export default { jsPlugins: ["systomic"], rules: recommended.rules, '
                'settings: { systomic: { alias: {"@/": "src/"}, packages: [], stylesheets: [] } } };\n')
            missing = subprocess.run(command, cwd=project, capture_output=True, text=True, check=False, timeout=30)
            self.assertNotEqual(missing.returncode, 0)
            self.assertIn("Outtrue requires reviewed project settings", missing.stdout + missing.stderr)
            (project / "oxlint.outtrue.config.mjs").write_text(
                'import recommended from "outtrue/configs/recommended.json" with { type: "json" };\n'
                'export default { ...recommended, settings: { "design-system": '
                '{ primitives: "src/components/ui", alias: {"@/": "src/"} } } };\n')
            result = subprocess.run(command, cwd=project, capture_output=True, text=True, check=False, timeout=30)
            self.assertNotEqual(result.returncode, 0)
            codes = {row["code"] for row in json.loads(result.stdout)["diagnostics"]}
            self.assertIn("eslint(no-debugger)", codes)
            self.assertIn("quality(no-reflect-get)", codes)
            self.assertIn("systomic(focus-visible)", codes)
            self.assertIn("systomic(no-hardcoded-values)", codes)
            self.assertIn("design-system(no-raw-values)", codes)
            self.assertFalse(any(code.startswith("shadcn(") for code in codes))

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

    def test_effect_and_standard_lint_are_mutually_exclusive(self):
        effect = self.setups["effect"]["recommendation"]
        standard = self.setups["preferred-lint"]["recommendation"]
        self.assertEqual(effect["dependencies"], ["effect"])
        self.assertEqual(standard["exclude_dependencies"], ["effect"])
        self.assertEqual(standard["files"], ["package.json"])
        self.assertEqual(effect.get("root_only", False), standard.get("root_only", False))
        self.assertNotIn("@cloudflare/oxlint-config", self.setups["effect"]["package_json"]["devDependencies"])
        self.assertNotIn("@effect/tsgo", self.setups["preferred-lint"]["package_json"]["devDependencies"])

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
