# MEMORY — hermes-jev-skills

Notes on changes made to this repo. Living document; dated entries.

## 2026-11-30 → 2026-12-02 — PR #68: custom-provider effort capability map

Branch: `fix/effort-custom-provider-capability-map` (phaze9 fork; upstream push
denied, branch lives on the fork). PR #68 targets `kerpopule/hermes-jev-skills`.

**Problem.** The routing path resolves `provider_aliases.custom` before
choosing a model, but the effort path keyed its capability map on a
never-matching `custom:<model>` entry. Every exact-model capability lookup
missed, so no reasoning-effort level — including `high` — could ever be
applied for a custom endpoint.

**Commit a15c065** — `_catalog_provider()` is now a single helper used by both
the routing and effort paths: for a custom provider it reads
`provider_aliases.custom` from routing.json (same validation as before: a plain
string, not `alias:model`) and returns it; otherwise it falls back to
`catalog.HERMES_ALIASES` / the raw provider. The effort capability map is
keyed on `<alias>:<model>` (e.g. `omlx:inkling-2-mini`). 2 regression tests
(`EffortCustomProviderTests::test_effort_resolves_through_the_declared_provider_alias`,
`test_effort_respects_an_unsupported_level_for_the_endpoint_model`).

**Review round (2026-11-30, kerpopule / DevBot, CHANGES_REQUESTED).** One
supported input spelling still missed: an unchanged request carrying
`model="custom:inkling-2-mini"` built `omlx:custom:inkling-2-mini`, and an
already alias-prefixed model built `omlx:omlx:inkling-2-mini`.

**Commit d595e3e (2026-12-02)** — new `_effort_model_key()` helper strips only
a recognized custom/provider prefix before constructing the capability key,
mirroring the routing path: bare, `custom:<model>` and `<alias>:<model>`
spellings all resolve to the same `<alias>:<model>` key. Meaningful model
colons (e.g. Ollama tags like `huihui-qwen38-abli:latest`) are preserved.
New regressions: bare / custom-prefixed / alias-prefixed unchanged requests,
unsupported levels for both prefixed spellings, explicit user effort left
untouched, and colon preservation. CHANGELOG entry credits @phaze9.

**Local compatibility.** `~/.hermes/jev/routing.json` (mirrored in
hermes-config-sync/state/jev/) declares `effort.models` keyed on
`omlx:inkling-2-mini` with `provider_aliases.custom: omlx` and unchanged
requests carrying `custom:inkling-2-mini` (Hermes' default is
`inkling-2-mini` via `custom:bby:8000`). All three spellings resolve to the
same capability key, so the local setup is unaffected by the fix.

**Tests.** EffortCustomProviderTests: 7/7. Full suite: 1658 tests, 16
pre-existing failures/errors (network/key-dependent, e.g. jevkit client/Zen
provider/video_qa) — same 16 as baseline; 16 pre-existing, not regressions.

**Status.** CI 6/6 green on d595e3e. PR #68 open, awaiting re-review (review
state CHANGES_REQUESTED at push time). Not yet merged. The running gateway
loads the pre-fix plugin; a restart is required to apply.

**Known divergence (local only, not upstream).** The local plugin
(`~/.hermes/plugins/hermes-jev/jevkit/effort.py`) declares `KNOWN_LEVELS`
including `"minimal"`; this repo's `jevkit/effort.py` does not (minimal is
deliberately omitted upstream — rejected by Codex/Responses wires; the
comment there explains). The local routing.json's 4-bucket table
(`["minimal","medium","high","xhigh"]`) therefore relies on the local plugin
for `minimal`; upstream PR #68 covers the capability-map fix only, not
`minimal`. Do not "fix" the upstream `KNOWN_LEVELS` to match the local one
without an explicit upstream decision.

## Process notes

- Branch lives on the phaze9 fork (push to origin denied). Fork push:
  `git push fork fix/effort-custom-provider-capability-map`.
- `CHANGELOG.md` Unreleased entry tracks this PR; keep it current with each
  review round.
- `scripts/nightly-handoff.py` and installer behavior are untouched by this
  PR (boundary review confirmed: no new destination, headers, credentials or
  installer edits; only the optional `reasoning_effort` field sent to the
  existing model provider).
