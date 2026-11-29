import cloudflare from "@cloudflare/oxlint-config";
import { defineConfig } from "oxlint";
import landmines from "./landmines-recommended.json" with { type: "json" };

export const preferred = defineConfig({
  ...cloudflare,
  jsPlugins: [...(cloudflare.jsPlugins ?? []), ...landmines.jsPlugins],
  rules: { ...cloudflare.rules, ...landmines.rules },
  overrides: [
    ...(cloudflare.overrides ?? []),
    {
      files: ["**/src/**/*.{js,jsx,ts,tsx,mjs,mts,cjs,cts}"],
      rules: {
        "no-restricted-imports": ["error", { patterns: [{ regex: "^\\.\\./", message: "Use @/* for cross-directory application imports." }] }],
      },
    },
  ],
  ignorePatterns: [
    ...cloudflare.ignorePatterns,
    ".agents/**",
    ".claude/**",
    ".codex/**",
    ".stackforge/**",
    ".repowise/**",
    "**/dist/**",
    "**/coverage/**",
    "tools/oxlint/**",
  ],
});
