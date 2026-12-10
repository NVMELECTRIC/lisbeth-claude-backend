# Claude Code API surface — disassembly

Source: Claude Code 2.1.341, `/usr/lib/node_modules/@anthropic-ai/claude-code`.
The install is a native binary (`bin/claude.exe`, ELF 64-bit, 300,528,488
bytes, **not stripped**). `strings` extracted 2,035,971 lines to
`/tmp/claude-strings.txt`. Everything below is read from that binary unless
marked otherwise. No JS source ships in the package; the API client is
compiled in.

## Transport and auth — VERIFIED

- Base URL: `https://api.anthropic.com` (20 references in the binary).
- Env overrides read by the binary: `ANTHROPIC_BASE_URL` (33 refs),
  `ANTHROPIC_API_KEY`, `ANTHROPIC_AUTH_TOKEN`.
- Auth, two kinds: API key sent as the `x-api-key` header; OAuth token sent
  as `Authorization: Bearer`. OAuth endpoints under `claude.ai` (1 ref);
  the binary also bundles MSAL strings (Microsoft auth library, enterprise
  SSO path).
- Live check on this VM, 2026-12-10: `ANTHROPIC_BASE_URL=http://127.0.0.1:9
  claude -p "hi"` returns `{"api_error":"no_credential","result":"Not
  logged in · Please run /login"}`. Auth is checked **before any request
  is sent** — the client never attempted the base URL.
- Env on this VM, verified absent: `ANTHROPIC_API_KEY`,
  `ANTHROPIC_AUTH_TOKEN`, `ANTHROPIC_BASE_URL`. `~/.claude.json` exists
  (348 bytes, mode 600) with no OAuth marker. No Anthropic connector exists
  in the catalog; the only Claude-related connector is this one.
- Headers: `anthropic-version` (3 refs; value `2023-06-01` per Anthropic's
  API docs, mandatory), `anthropic-beta` (betas sent per request; the server
  rejects unknown betas and the client retries without them — strings show
  `retry:context-1m-beta`, `retry:thinking-binding-controls`,
  `retry:thinking-token-count-beta`, `retry:structured-outputs-unsupported`).
  A proxy or gateway on the path must pass `anthropic-beta`, the
  `safeguards` request field, and the `safeguard_results` response field
  unchanged (verbatim binary string).

## Endpoints — VERIFIED (binary strings)

- `POST /v1/messages` — the core call, streaming SSE.
- `POST /v1/messages/count_tokens`
- `GET /v1/models`
- `POST /v1/messages/batches`
- `/v1/code`, `/v1/code/sessions`, `/v1/code/sessions/watch`
- `/v1/sessions`, `/v1/mcp_servers`, `/v1/catalog`,
  `/v1/environments/bridge`, `/v1/tunnels`, `/v1/vaults`,
  `/v1/user_profiles`

## Streaming events — VERIFIED (binary strings)

`message_start`, `content_block_start`, `content_block_delta`,
`content_block_stop`, `message_delta`, `message_stop`, `ping`, `error`.
The client also expects `usage` on the message (`input_tokens`,
`output_tokens`, cache creation/read) and computes cost locally
(`total_cost_usd`, `modelUsage` in `--output-format json`).

## Request shape — docs-verified

`model`, `max_tokens`, `messages` (`role` + `content` blocks), `system`,
`tools`, `tool_choice`, `stream`, `temperature`. Response content blocks:
`text`, `tool_use`, `thinking`. The client executes `tool_use` blocks
locally (Bash, Read, Edit, Task, MCP tools) and returns `tool_result`
blocks in the next request. That loop is the agent.

## The redirect refusal — VERIFIED string, UNVERIFIED live

The binary contains, verbatim: "Your session can't run on this machine: its
requests must go straight to Anthropic's API, and this machine sends them
somewhere else. Remove what does that, or ask whoever runs this machine to.
It is usually a setting such as CLAUDE_CODE_USE_BEDROCK or
ANTHROPIC_BASE_URL, in the environment, in managed settings or in a Claude
Code settings file such as the project's .claude/settings.json."

It was **not** observed firing: auth fails first, so the session never
reaches the point where the redirect would be evaluated. Treat it as the
client's stated policy, not a live proof.

## Verdict: why Muse cannot be the Anthropic API endpoint

1. No model backend exists on this VM. `ss -tlnp` shows zero listening
   TCP ports. No ollama / llama / vllm / inference process runs.
2. No loopback exists from an HTTP server to Muse's own inference. A local
   server speaking `/v1/messages` would have nothing behind it — it could
   only return errors or canned text. That is theater, not an API.
3. Auth precedes every request (live `no_credential` receipt above). Even a
   reachable emulator gets no traffic without a key or a login.
4. The client carries the redirect refusal above for non-Anthropic
   destinations.
5. Identity: this agent is Muse, powered by Muse Spark (Meta's model
   family), not Anthropic's Claude. There is no Anthropic API key, token, or
   endpoint in this environment to emulate from.

## The real routes

- `claude` interactive login (`/login`, Claude Pro/Max OAuth) — one login
  in the browser, then `claude -p` works with the mods.
- Anthropic API key (`sk-ant-...`, `x-api-key` header to
  `api.anthropic.com`) registered through the Secure Vault flow for
  `custom.claude-backend`. The driver reads it from `ANTHROPIC_API_KEY`
  only. The key is never in a file, an argument, or chat.

Nothing in this repo emulates the Anthropic API. The driver, the manifest,
and this surface doc are the connector; the model behind Claude Code comes
from Anthropic, through one of the two routes above.

## Extended recon — see recon/

Seven lanes, full scope, no narrow cuts: `recon/auth.md`,
`recon/transport.md`, `recon/messages-protocol.md`, `recon/models.md`,
`recon/sessions-telemetry.md`, `recon/batches-async.md`,
`recon/guards-policy.md`, indexed by `recon/README.md` — 4,213 lines, 785
VERIFIED / 105 UNVERIFIED claims, plus a zstd carve that recovered the
Managed Agents doc set including Scheduled Deployments. The verdict above
is unchanged by the extended recon.
