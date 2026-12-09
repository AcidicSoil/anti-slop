# Upstream quality ownership

Cloudflare `@cloudflare/oxlint-config@0.2.0` uses `@nkzw/oxlint-config@4.1.0` and enables all twelve inherited rules at error severity. The published plugin identifies its Anti-slop origin at commit `13909c9e07590f5a85d93c62712259fe14a883f7`.

For each of the following names, replace `anti-slop/<name>` with the published `quality/<name>` in the single active lint configuration; prefer the inherited Cloudflare preset rather than explicitly duplicating its rules:

- `no-array-filter-map`
- `no-chained-type-assertions`
- `no-conditional-empty-object-spread`
- `no-known-value-widening`
- `no-object-parameters`
- `no-reduce-accumulator-copy`
- `no-reflect-apply`
- `no-reflect-get`
- `no-unknown-returns`
- `no-unknown-type-aliases`
- `no-unsafe-dictionary-type`
- `no-widen-then-assert`


All twelve original RuleTester suites (accepted and rejected cases) pass against the published plugin with Oxlint 1.94.0. Their fixtures are preserved in `scripts/upstream-quality/` and exercise the plugin registered by Cloudflare, not a local copy. Run them with:

```sh
SYSTOMIC_TEST_PROJECT=/path/to/published-lint-fixture python3 scripts/test_stackforge_activation.py
```

The fixture must install the preferred-lint dependencies and, for the design integration test, Systomic and Outtrue. Seven unique generic checks and five specialized Effect rules remain locally maintained. Effect projects select their own baseline instead of preferred-lint through complementary recommendation rules. They do not inherit Cloudflare’s quality rules.

The producer no longer distributes standalone `cloudflare` or `landmines` setups: use `preferred-lint`. Consumer-owned copies and old setup records require explicit migration. Preserve any unique local policies and verify the active lint command before deleting assets; do not restore retired duplicate implementations.
