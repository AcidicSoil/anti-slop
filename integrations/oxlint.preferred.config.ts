import { createRequire } from "node:module";
import { readFileSync } from "node:fs";
import { defineConfig } from "oxlint";
import { preferred } from "./tools/oxlint/preferred-base.ts";

const manifest = JSON.parse(readFileSync(new URL("./package.json", import.meta.url), "utf8"));
const configured = ["dependencies", "devDependencies"].some(
  (section) => typeof manifest[section]?.["@shadcn/lint"] === "string",
);
const require = createRequire(import.meta.url);
const shadcn = configured ? require("@shadcn/lint").plugin : undefined;

export default defineConfig({
  ...preferred,
  jsPlugins: [...(preferred.jsPlugins ?? []), ...(shadcn ? ["@shadcn/lint"] : [])],
  rules: {
    ...preferred.rules,
    ...Object.fromEntries(Object.keys(shadcn?.rules ?? {}).map((name) => [`shadcn/${name}`, "error"])),
  },
});
