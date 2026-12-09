import { existsSync, readFileSync } from "node:fs";
import { defineConfig } from "oxlint";
import { preferred } from "./tools/oxlint/preferred-base.ts";

const manifest = JSON.parse(readFileSync(new URL("./package.json", import.meta.url), "utf8"));
const dependencies = { ...manifest.dependencies, ...manifest.devDependencies };
const systomic = typeof dependencies.systomic === "string";
const outtrue = typeof dependencies.outtrue === "string";
async function reviewedConfig(enabled: boolean, name: string, label: string) {
  if (!enabled) return [];
  const config = new URL(`./oxlint.${name}.config.mjs`, import.meta.url);
  if (!existsSync(config)) {
    throw new Error(`${label} requires reviewed project settings in oxlint.${name}.config.mjs; see docs/stackforge-tooling.md.`);
  }
  return [(await import(config.href)).default];
}
const design = [
  ...await reviewedConfig(systomic, "systomic", "Systomic"),
  ...await reviewedConfig(outtrue, "outtrue", "Outtrue"),
];
export default defineConfig({
  ...preferred,
  extends: [...(preferred.extends ?? []), ...design],
});
