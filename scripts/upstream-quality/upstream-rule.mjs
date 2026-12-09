import assert from "node:assert/strict";
import cloudflare from "@cloudflare/oxlint-config";

const registration = cloudflare.jsPlugins.find((plugin) => plugin.name === "quality");
assert.ok(registration, "Cloudflare must register its published quality plugin");
const { default: quality } = await import(registration.specifier);

export function upstreamRule(name) {
  assert.equal(cloudflare.rules["quality/" + name], "error");
  assert.ok(quality.rules[name], name);
  return quality.rules[name];
}
