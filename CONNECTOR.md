# Claude Backend

- `custom.claude-backend` drives Claude Code 2.1.341 from the terminal as
  Muse's backend worker, with the Tryton method mods loaded and the Trytond
  surface MCP server attached.

- Muse is the backend. Claude Code is the fast terminal worker. The mods are
  the method. Tryton is the system of record. The mods never decide whether a
  mutation is legal; only the live Tryton record does, through
  `check_patch_fit` and the surface server pre-flight.

- The driver is `bin/claude-backend.py` in this repo. The manifest is
  `mods.json` (28 mods validated 2026-12-10: 27 pass, 1 fails). The governing
  rules for every backend session are `tryton-system-prompt.md`. The MCP
  wiring template is `mcp-config.json`.

## Connect

- The Anthropic API key is the only credential. It comes from the
  `ANTHROPIC_API_KEY` environment variable. The driver reads nothing else and
  fails fast without it.

- The key is an Anthropic Console API key (`sk-ant-...`), header `x-api-key`
  against `https://api.anthropic.com`. It is shown once at creation. It never
  goes in this repo, in a file, in a command argument, or in chat. Register it
  through the Secure Vault API flow for `custom.claude-backend`
  (`api.anthropic.com`, `api_key`, `x-api-key` header) or export it in the
  shell that runs the driver.

- There is no registered hosted connection yet and no run has completed: auth
  is UNVERIFIED. The first real run is the proof. `claude --version` proves
  the binary only.

- Claude Code also accepts OAuth login (`claude` interactive login, Pro/Max
  subscription) instead of an API key. The driver does not drive that flow;
  run it once by hand if that is the route.

## Validate the mods

- Validate every required mod against the installed Claude Code. This is a
  read. It runs `claude plugin validate` per mod dir from `mods.json`.

```text
python3 bin/claude-backend.py --validate-mods
```

- Verified 2026-12-10 against Claude Code 2.1.341: 27 pass (10 clean, 17
  with warnings), 1 fails. `claude-security` fails because the name is
  reserved (`claude-` prefix); the validator says to validate the marketplace
  that lists it. It installs from `claude-plugins-official` marketplace only,
  never via `--plugin-dir`, and is excluded from the driver default.

## Run a job

- Run one frozen brief in a backend session. This calls the Anthropic API and
  bills the key owner. It loads the required mods, attaches the Trytond
  surface MCP, appends the governing prompt, and writes a JSONL receipt.

```text
export ANTHROPIC_API_KEY="sk-ant-..."
python3 bin/claude-backend.py "Extract the live surface for account_invoice and report the fit-check coverage per model"
```

- Dry run: print the exact `claude` command without running it.

```text
python3 bin/claude-backend.py --dry-run "Extract the live surface for account_invoice"
```

- A run with no key exits 2 with the auth instruction. A run with a missing
  plugin dir exits 2 naming the dir. A run that times out kills the child and
  records `timeout` in the receipt.

- The receipt is `receipts/receipts.jsonl` next to the driver. It records
  run id, prompt SHA-256 (never the prompt text), mods, model, exit code,
  duration and output size. No secrets in the receipt, ever.

## What the session can do

- The backend session gets the Trytond surface MCP server (stdio, local):
  `describe`, `search`, `create`, `write`, `workflow`, `pin`,
  `extract_module`, `check_patch_fit`. Server command is the Tryton venv
  python at
  `/home/hatch/workspace/tryton-surface-test/.venv/bin/python` running
  `trytond_patch_mcp.py`, with `TRYTOND_CONFIG`, `TRYTOND_DB`,
  `TRYTOND_USER_ID` and `SURFACES_DIR` from the environment (defaults in the
  driver: trytond.conf, `trytond_agent`, user 1, the surfaces dir).

- The session may read the workspaces passed with `--add-dir` (default: the
  current directory plus the surfaces dir) and the RAG through the paths the
  prompt names. Mutations go through the surface tools only, after
  `check_patch_fit`. The surface server allowlist still applies
  (`party.party` create/write; `account.invoice` create/write/post/cancel/
  draft; `account.invoice.line` create/write).

- The governing prompt (`tryton-system-prompt.md`) binds the session to the
  Lisbeth rules: live record wins, provenance on every number, count the gap,
  stop after 3 attempts with no new discriminating observation.

## Recover from errors

- `ANTHROPIC_API_KEY is not set` means no key in the environment. Set it or
  run the OAuth login. The driver never prints a key value.

- `plugin dir missing: <path>` means the mod clones are not at
  `~/workspace/claude-mods` or the path in `mods.json` moved. Re-clone from
  the pins in `mods.json` or pass `--clones-root`.

- A `claude` 401 means the key is wrong or billing is not set up on the
  Anthropic account. Check the key in the Console; the driver cannot fix it.

- A fits false result from `check_patch_fit` is a successful check, not a
  transport error. Stop the line, report the reason and the affordances.

- After a failed or timed-out run, check the current state with a read before
  trying again, because the first run may have completed.

## Limits

- The driver runs only on this VM. It cannot reach Jessica's NVMElectric
  Tryton, any hosted Tryton, or any other database; the surface MCP is local
  stdio only.

- The mods are upstream code owned by their authors (ruflo, YeonwooSung,
  hamzafer, Anthropic, karanb192). This repo holds no mod code, only the
  manifest with pins. A pin that moves means re-validate before running.

- Validation is a static check, not a runtime proof. A passing mod can still
  fail live. The first real backend run is the proof, and it needs the key.

- Cost: every run bills the Anthropic key owner. Keep the brief frozen and
  the job bounded; the burn-meter rule applies (state the budget before a
  long run, report elapsed time and output at checkpoints, stop at budget).

## Related skills

- [Unblocking](~/workspace/custom-skills/unblocking/SKILL.md)

- Use `muse.skill_search` to find other skills and `muse.connector_search`
  to find other connectors.
