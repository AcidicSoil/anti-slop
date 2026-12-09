# StyleX lint

The `anti-slop/stylex` Stackforge setup installs the standalone
`eslint-plugin-stylex-design-system` package and official `@stylexjs/eslint-plugin`
checks. The standalone plugin owns the five custom design-system rules.
Anti-slop stages and configures it; it has no separate StyleX rule implementation.

## Install

1. Review `stackforge setup apply anti-slop/stylex --dry-run`.
2. Apply the setup; Stackforge installs dependencies and
   `oxlint.stylex.config.ts`, links `lint:stylex` into the existing `lint`,
   and runs its verification.
3. Customize `componentImports` and `tokenModules` when the target's actual
   module paths differ from the supplied defaults, then rerun `lint:stylex`.
4. Retain the target's other Oxlint checks and existing CI commands.


Oxlint runs all nine rules, four official and five custom:

| Official StyleX | Design-system plugin |
| --- | --- |
| `valid-styles` | `no-component-restyle` |
| `valid-shorthands` | `require-color-tokens` |
| `no-conflicting-props` | `require-scale-tokens` |
| `no-lookahead-selectors` | `no-inline-styles` |
| | `require-analyzable-styles` |

Approved StyleX tokens are accepted; raw colors and `var(--...)` references are
rejected by `require-color-tokens`. Configure approved token modules; there is
no CSS-variable prefix exemption.

## Framework templates

Vue and Svelte template rules need ESLint with their framework parsers.
The [ESLint configuration](eslint.config.example.mjs) covers JS/TS. For
Vue/Svelte, use the corresponding ESLint template parser with the same custom
rules. Do not run duplicate StyleX lint passes against the same files.

## Boundaries

- `anti-slop/stylex` owns StyleX lint configuration and installation.
- Systomic and Outtrue own reviewed web design-system lint in the preferred Stackforge pack.
- `stackforge/stylelint` owns authored CSS via the published Systomic and native Stylelint presets; review syntax support for SCSS.
- The StyleX compiler remains responsible for generating CSS.
- Preserve reviewed inline-style and token constraints in mixed Tailwind/StyleX projects.
- Do not migrate frameworks or styling systems as part of lint installation.

The [tests](tests/) cover the authoritative package, native rules,
StyleX properties, token enforcement, and mixed Tailwind JSX.
