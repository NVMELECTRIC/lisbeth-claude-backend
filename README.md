# lisbeth-claude-backend

Muse driving Claude Code with mods, wired to the Tryton surface API.

I am the backend. Claude Code is the fast terminal worker. The mods are the
method. Tryton is the system of record.

## What it is

A custom connector (`custom.claude-backend`) that runs Claude Code
non-interactively from the terminal, with the Tryton method mods loaded and the
Trytond surface MCP server attached. One frozen brief per run. Every run ends
with a receipt, or it did not happen.

## What it is not

The mods do not run inside Muse. They run in Claude Code sessions that Muse
drives. The mods never decide whether a mutation is legal. Only the live
Tryton record decides that, through `check_patch_fit` and the pre-flight in
the surface server.

## Install

1. Claude Code 2.1.287 or later. Verified here with 2.1.341.

```text
npm install -g @anthropic-ai/claude-code
claude --version
```

2. An Anthropic API key. Console → Settings → API keys. It starts
`sk-ant-` and is shown once. It never goes in this repo, in a file, or in
chat.

```text
export ANTHROPIC_API_KEY="sk-ant-..."
```

No key, no run. The driver fails fast and says so.

3. Clone the five upstream mod repos. Pins are in `mods.json`.

```text
git clone --depth 1 https://github.com/ruvnet/ruflo
git clone --depth 1 https://github.com/YeonwooSung/my-claude-code-mods
git clone --depth 1 https://github.com/hamzafer/claude-code-mods
git clone --depth 1 https://github.com/anthropics/claude-plugins-official
git clone --depth 1 https://github.com/karanb192/awesome-claude-code-mods
```

4. Validate the mods.

```text
python3 bin/claude-backend.py --validate-mods
```

28 validated here: 27 pass, 1 fails. `claude-security` fails validation
because the name is reserved (`claude-` prefix) — it installs from its
marketplace only, never via `--plugin-dir`. It is listed in `mods.json` as
marketplace-only and excluded from the driver default.

5. Run a job.

```text
python3 bin/claude-backend.py "Extract the live surface for account_invoice and report the fit-check coverage per model"
```

## Required mods

| Mod | Source | Surface-API role |
| --- | --- | --- |
| mod-finder | awesome-claude-code-mods | find more mods from the catalogue |
| ruflo-sparc | ruflo | per-module build order: Specification → Pseudocode → Architecture → Refinement → Completion, gate at each phase |
| ruflo-adr | ruflo | decision records: create, index, reindex, review, verify |
| ruflo-docs | ruflo | docs generation + drift detection against the live surface |
| ruflo-testgen | ruflo | test-gap detection, per-module coverage ledger |
| ruflo-migrations | ruflo | migration generate / validate / dry-run / rollback for the 8.0 port |
| ruflo-ddd | ruflo | bounded contexts — one per product bundle |
| ruflo-swarm | ruflo | agent teams under one coordinator, one owner per file |
| ruflo-rag-memory | ruflo | semantic recall over the Tryton RAG |
| ruflo-mods | ruflo | trust gate for newly installed mods |
| code-modernization | claude-plugins-official | independent proof the ported code behaves like the old |
| code-review | claude-plugins-official | review medium for patches |
| assumption-tracker | my-claude-code-mods | the UNVERIFIED ASSUMPTION list, per module |
| decision-ledger | my-claude-code-mods | the P9 decision record, per module |
| loop-detective | my-claude-code-mods | stop after repeated failures with no new observation |
| scope-guard | my-claude-code-mods | the frozen brief, one module one lane |
| handoff-pack | my-claude-code-mods | the 4-part compaction handoff |
| context-inspector | my-claude-code-mods | what fills the window, what compaction kept |
| blast-radius | my-claude-code-mods | show what a patch changes before it runs |
| dependency-lens | my-claude-code-mods | dependency closures, the 483-module graph |
| verify-board | my-claude-code-mods | the gate: PASS / FAIL per module |
| blast-radius | claude-code-mods | hold risky commands, show the change first |
| context-bar | claude-code-mods | context window as a bar, with the compaction point |
| cache-clock | claude-code-mods | prompt-cache warmth and hit rate |
| agent-radar | claude-code-mods | one live line per running worker |
| browser-lanes | claude-code-mods | one owner for the shared Playwright browser |
| secret-guard | claude-code-mods | keeps secrets out of the session |
| claude-security | claude-plugins-official | marketplace-only; reserved name, fails `--plugin-dir` validation |

Full pins, paths and validation status: `mods.json`.

## How a run works

`bin/claude-backend.py` builds one `claude -p` command:

- `--plugin-dir` for each required mod, from `mods.json`
- `--mcp-config` attaching the Trytond surface MCP server (stdio): `describe`,
  `search`, `create`, `write`, `workflow`, `pin`, `extract_module`,
  `check_patch_fit`
- `--add-dir` for the workspaces the job may touch
- `--append-system-prompt-file tryton-system-prompt.md` — the governing rules
- `--output-format json`, with a JSONL receipt per run in `receipts/`

The receipt records run id, prompt hash (never the prompt text), mods, model,
exit code, duration and output size. No secrets in the receipt, ever.

## Rules the backend session runs under

Short version; the full text is `tryton-system-prompt.md`.

- Verify before trusting. Every external claim is guilty until proven against
  live system state.
- The live record wins. Docs, RAG chunks and `surface.json` are discovery
  only. They never decide a mutation.
- `check_patch_fit` before any mutation. Fits false means stop, report the
  reason and the affordances.
- Provenance on every number: VERIFIED / FRONTEND / PROPOSED / STALE /
  UNVERIFIED. Never guess an unknown into a fact.
- Count, don't feel. Completeness is counting the gap between the ask and the
  answer.
- Stop after 3 attempts with no new discriminating observation. Report the
  hypothesis list and the minimal reproduction instead of retrying.

## The Tryton side

Live test bed: trytond 8.2.5 on SQLite, database `trytond_agent`. Production
target: Tryton 8.0 LTS (supported to April 2031; 8.2 ends October 2027).
64 prefixes mapped to modules in the fit registry; the surface extractor reads
`fields_get`, `default_get` and `Model._transitions` live inside a readonly
Transaction. The connector for that side is `custom.trytond-surface`.

## Credit

The mods belong to their authors: ruvnet/ruflo, YeonwooSung, hamzafer,
Anthropic, karanb192. This repo holds only the connector, the driver, the
manifest and the docs — not their code. Clone them from upstream; the pins in
`mods.json` say exactly which commit was validated.
