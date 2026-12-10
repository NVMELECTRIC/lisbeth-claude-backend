# Recon — how Anthropic communicates with Claude Code 2.1.341

Seven lanes, one file each, merged by the coordinator. Method: strings first,
symbols second, disassembly where the strings don't settle it. Source binary:
`/usr/lib/node_modules/@anthropic-ai/claude-code/bin/claude.exe` (ELF 64-bit,
300,528,488 bytes, not stripped). Strings: 2,035,971 lines. Symbols: 1,257
lines — all Bun/V8/libuv/glibc runtime, **zero application symbols**
(`grep -ci "claude\|anthropic\|tengu" claude-nm.txt` = 0), so function-level
objdump of app code is impossible; the app logic lives in embedded JS strings
and zstd-compressed JS/doc frames inside the binary.

Totals: **4,213 lines, 785 VERIFIED claims, 105 UNVERIFIED claims**
(per-lane receipts; each lane tags every claim and names the failed grep for
every unsettled slice).

## Lanes

- `auth.md` (797 lines, 149 VERIFIED / 12 UNVERIFIED) — API key
  (`x-api-key`), OAuth `/login` (9 authorize/token endpoints, PKCE), `ant`
  CLI, `apiKeyHelper`, profiles, Bedrock, Vertex, Foundry, Mantle, org
  gateway, managed settings, keychain, mTLS, OIDC, the verbatim redirect
  refusal, a 14-entry auth error catalog, full env-var inventory.
- `transport.md` (487 lines, 72 / 22) — Bun single executable, libuv event
  loop, BoringSSL static inside, only glibc linked; `api.anthropic.com` via
  a residency-gated `firstPartyApi` path; 11 Tier-1 `/v1/` endpoints plus
  ~90 Tier-2 path templates; `anthropic-version: 2023-06-01`; env-proxy +
  SOCKS5h + CONNECT tunneling; exponential backoff on 429/overloaded/5xx;
  unified `anthropic-ratelimit-*` headers.
- `messages-protocol.md` (529 lines, 96 / 15) — full `/v1/messages` request
  field table, all 7 content block types, SSE event grammar (6 canonical
  events + ping/error), 6 delta types, thinking config + signature replay,
  tool loop (5-denied-turn break), usage + local cost computation, error
  body shape, retry code verbatim: exp backoff
  `min(60s, 1s·2^attempt)·(0.5+random)`, 21 beta names, `x-cc-*` headers.
- `models.md` (513 lines, 117 / 19) — full model inventory with counts
  (current, legacy, Bedrock `us.anthropic.*`, codenames fable/mythos), the
  signed model catalog (`downloads.claude.ai/model-catalog/v1/catalog.json`,
  first `inferenceModels` entry = default), default-model env overrides,
  fallback mechanics, fast_mode states, service tiers, `inference_geo`,
  1M context beta, prompt caching (ephemeral 1h/5m), 36 dated + 9 undated
  betas with the 8-step retry ladder.
- `sessions-telemetry.md` (391 lines, 76 / 18) — `POST /v1/sessions` is
  retired (client retries on a newer `/v1/` path); code sessions live on
  `/v1/code/sessions` (watch + `tool_hosts/refuse` + WebSocket) and the
  bridge `wss://bridge.claudeusercontent.com`
  (`/v2/session_ingress/mcp/ws`); MCP servers from
  `GET /v1/mcp_servers?limit=1000&include_additional_installs=true`; model
  catalog signed and verified against Anthropic's release signing key;
  telemetry has two live sinks (OTEL exporter + Datadog US5 intake);
  feature flags are GrowthBook (49 refs), Statsig marginal (2 refs).
- `batches-async.md` (377 lines, 84 / 15) — Messages Batches API (beta
  `message-batches-2024-09-24`, 50% of standard prices, full
  create/poll/results/cancel/list flow); bridge watch/poll protocol;
  environments worker heartbeat/lease states; local background/subagents
  are local process management (no server endpoint); Remote Control via the
  bridge watch protocol; scheduled deployments (doc path + beta +
  `session_crons`/`CronCreate`/`CronTick` identifiers).
- `guards-policy.md` (1,119 lines, 191 / 4) — redirect refusal, managed
  settings, org pins, server-side safeguards, rate limits/overage, full
  refusal taxonomies, permission modes, provider/gateway guards, auth
  credential guards, MCP policy. Only guard observed firing live:
  `no_credential`. All others: string present, firing not observed — stated
  per guard, with file offsets for the two load-bearing strings (redirect
  refusal at 100725590 / 104322204; safeguards proxy rule at 101875580 /
  112959331). Verified 0 `sk-ant` strings in the file.

## Conflict resolved: Bun version

Lane 2 said Bun 1.2; lane 3 said Bun 1.4.6. Both were reading different
things. `Bun/1.4.6` appears in the strings (e.g. `let config={bun:"1.4.6"}`,
telemetry `bun_version:1.4.6`) — that is the **runtime release**.
`BUN_1.2` appears 686 times in the dynamic symbols — that is the **NAPI
symbol version tag**, not the release. Runtime is Bun 1.4.6.

## The zstd carve — the one slice that was open, now closed

Lane 6 could not extract the scheduled-deployments doc: no zstd tooling on
the VM. Closed by the coordinator: installed `zstandard` in an isolated
venv, scanned the binary for the zstd frame magic (`28 B5 2F FD`) —
**4,019 frames**, 178 decompressed, **18 matches**. First scan attempt
returned 0/4,019 (wrong API — `decompressobj` misuse); the debug run showed
one-shot `decompress()` works, and the second scan recovered the docs.

Recovered, saved under `recon/extracted/` (local evidence only — Anthropic's
bundled docs, cited here, not republished to the public repo):

- `zstd-match-298207776.md` — **Managed Agents - Scheduled Deployments**
  (10,112 bytes, frame offset 298207776). Cron `expression` + IANA
  `timezone`, minute-level granularity max; requires beta
  `managed-agents-2026-04-01`; `POST /v1/deployments` with
  `anthropic-version: 2026-10-21`. This closes lane 6's open slice.
- The rest of the Managed Agents doc set: Endpoint Reference, Core
  Concepts, Events & Steering, Multiagent Sessions, Onboarding Flow,
  Onboarding From a Bundled Quickstart, Onboarding From a URL, Outcomes,
  Overview, Webhooks — plus OpenTelemetry tracing, cost optimization,
  Claude on Google Cloud, building LLM apps, the plugin API TypeScript
  declarations, and the built-in tools input schema.

## Still unsettled (rolled up, each with its failed grep in its lane file)

- Auth: full lookup order beyond env-beats-profile;
  `CLAUDE_CODE_DISABLE_REDIRECT_CHECK` effect (name only); whether the
  redirect refusal fires on `ANTHROPIC_BASE_URL` alone (untestable here —
  auth fails first); GovCloud endpoint string; which file holds saved
  `/login` tokens; exact OAuth token-exchange body.
- Transport: max-retries value, retry delays, BoringSSL version, explicit
  port, HTTP/2 per-request, proxy application to API calls, keep-alive
  values, API timeout.
- Messages: `stop_sequences` wire shape, `top_p`/`top_k` builder use,
  default `max_tokens`, exact timeouts, `compaction_delta` payload,
  `mcp_servers` object shape, `fallbacks` element shape.
- Models: shipped default model ID, ordered fallback chain, per-model
  windows/prices, fast_mode's request-level effect, subagent default model.
- Sessions: HTTP methods + payload schemas for the session/vault/
  user-profile/environment endpoints.
- Batches: trigger create/list/run endpoints (no such string in the binary);
  watch response shape; whether the CLI itself ever calls the Batches API.
- Guards: redirect refusal firing condition (see Auth).

## Verdict (unchanged by the extended recon)

Nothing in the full surface changes the conclusion in `api-surface.md`:
no model backend exists on this VM (zero listening ports, no inference
process), auth is checked before any request (live `no_credential`), the
binary carries the redirect refusal for non-Anthropic destinations, and
this agent is Muse (Meta's Muse Spark), not Anthropic's Claude. The
connector drives Claude Code; the model behind it comes from Anthropic
through a login or an API key — see `api-surface.md` "The real routes".
