# Models — selection and routing in Claude Code 2.1.341

Lane 4 of 7 (MODELS). Only writer of this file.

Sources: binary `/usr/lib/node_modules/@anthropic-ai/claude-code/bin/claude.exe`
(ELF 64-bit, 300,528,488 bytes, not stripped); strings
`/tmp/claude-strings.txt` (2,035,971 lines); symbols `/tmp/claude-nm.txt`,
`/tmp/claude-nm-dynamic.txt` (1,257 lines each). Method: `grep -o` with
bounded context windows over the strings file, plus `nm`. Every claim is
tagged [VERIFIED] (seen verbatim in the binary) or [UNVERIFIED] (inferred,
from docs, or not settled — with the failed grep named). Credential names
only; no values appear anywhere in this file.

## 1. Model inventory — every model ID in the binary

Counts are occurrences of the `claude-<id>` token in `/tmp/claude-strings.txt`
(`grep -o "claude-[a-z0-9][a-z0-9.-]*" | sort | uniq -c`). Some hits are
fragments of concatenated strings (catalog tables, env-var dumps); those are
noted, not counted as separate models.

### 1.1 Current-generation API IDs [VERIFIED]

| Model ID | Hits | Notes |
|---|---|---|
| claude-sonnet-4-5 | 10 | Dated snapshot `claude-sonnet-4-5-20250929` / `-v1` (1 each) |
| claude-opus-5 | 10 | |
| claude-sonnet-5 | 9 | Example catalog entry `{"name": "claude-sonnet-5", "supports1m": true}` |
| claude-opus-5-5 | 8 | Also as `claude-opus-5-5[1m]` (1M variant) |
| claude-opus-4-8 | 7 | Example catalog entry `[{"name": "us.anthropic.claude-opus-4-8", "anthropicFamilyTier": "opus"}]`; also `claude-opus-4-8[1m]` |
| claude-opus-4-6 | 7 | Dated `-v1` (1) |
| claude-haiku-4-5 | 7 | Dated `claude-haiku-4-5-20251001-v1` (1); also `claude-haiku-4-5@20251001` |
| claude-sonnet-4-6 | 6 | |
| claude-opus-4-7 | 6 | |
| claude-opus-4-1 | 6 | Dated `claude-opus-4-1-20250805-v1` (1) |
| claude-sonnet-4-0 | 5 | |
| claude-opus-4-0 | 5 | |
| claude-opus-4-5 | 4 | Dated `claude-opus-4-5-20251101-v1` (1) |
| claude-sonnet-5-5 | 2 | |
| claude-sonnet-4 | 2 | Family shorthand; dated `claude-sonnet-4-20250514-v1` (1) |
| claude-opus-4 | 1 | Dated `claude-opus-4-20250514-v1` (1) |
| claude-haiku-5-5 | 1 | |
| claude-sonnet-3-7 | 1 | Dated `claude-3-7-sonnet-20250219-v1` (1); alias `claude-3-7-sonnet-latest` (1) |

### 1.2 Legacy API IDs [VERIFIED]

| Model ID | Hits |
|---|---|
| claude-3-5-haiku | 2 | Dated `claude-3-5-haiku-20241022-v1` (1); alias `claude-3-5-haiku-latest` (1) |
| claude-3-5-sonnet-20241022-v2 | 1 | Aliases `claude-3-5-sonnet-latest`, `claude-3-5-sonnet-v2` (1 each); older `claude-3-5-sonnet-20240620` (1) |
| claude-3-opus-20240229 | 1 | Alias `claude-3-opus-latest` (1) |
| claude-3-sonnet-20240229 | 1 | |
| claude-3-haiku-20240307 | 1 | |

### 1.3 Provider (Bedrock) IDs [VERIFIED]

Bedrock inference-profile form `us.anthropic.<id>`, each seen once unless noted:

- `us.anthropic.claude-3-5-haiku-20241022-v1`
- `us.anthropic.claude-3-5-sonnet-20241022-v2`
- `us.anthropic.claude-3-7-sonnet-20250219-v1`
- `us.anthropic.claude-haiku-4-5-20251001-v1`
- `us.anthropic.claude-haiku-5-5`
- `us.anthropic.claude-opus-4-20250514-v1`
- `us.anthropic.claude-opus-4-1-20250805-v1`
- `us.anthropic.claude-opus-4-8`
- `us.anthropic.claude-opus-5-5`
- `us.anthropic.claude-sonnet-4-5-20250929-v1`
- `us.anthropic.claude-sonnet-4-6`
- `us.anthropic.claude-sonnet-5-5`
- `us.anthropic.claude-fable-5-1`, `us.anthropic.claude-fable-5-2`
- `us.anthropic.claude-mythos-5`

Provider IDs may carry a `:0` suffix in catalog tables (e.g.
`us.anthropic.claude-opus-4-1-20250805-v1:0`, `us.anthropic.claude-sonnet-4-5-20250929-v1:0`)
[VERIFIED]. Meaning of the suffix is not stated in the strings [UNVERIFIED —
grep for `:0` context returned only catalog-table fragments].

### 1.4 Codenames and internal families [VERIFIED]

- `claude-fable-5-1`, `claude-fable-5-2` (display "Claude Fable 5", "Custom Fable model" picker label; `fable_5_2_prompt_bundle`).
- `claude-mythos-5`, `claude-mythos-5-1`, `claude-mythos-5-2` (display "Claude Mythos 5"; `fast_mode_disabled_reason` includes `mythos`).
- Display names seen: Opus 4.8 (11), Opus 4.6 (10), Sonnet 4.6 (9), Sonnet 5 (5),
  Opus 5.5 (5), Opus 4.7 (4), Sonnet 5.5 (3), Opus 5 (3), Opus 4.1 (3),
  Sonnet 4.5 (2, "Claude Sonnet 4.5"), Sonnet 4 (1), Sonnet 3.7 (1),
  Sonnet 3.5 (1), Sonnet 1 (1).
- Prompt bundles: `opus_5_prompt_bundle`, `fable_5_2_prompt_bundle`,
  `lean_prompt` [VERIFIED — names only; contents are not in the strings].

### 1.5 Aliases [VERIFIED]

- `best`, `opusplan`, `default` are aliases "whose model depends on the release
  or settings" and are ignored in `deniedModels` entries: "Aliases whose model
  depends on the release or settings (best, opusplan, default) are ignored."
- Family aliases: `opus`, `sonnet`, `haiku`, `fable` (regex
  `^(sonnet|opus|haiku|fable)\s+(\d+)(?:\.(\d+))?$` used for family blocking).
- Plan-mode note: "Under opusplan or haiku in plan mode it names the model the
  setting runs outside plan mode, not the model a plan-mode turn sends to th[e model]."
- `claude-opus-5-5[1m]`, `claude-opus-4-8[1m]`, `sonnet[1m]` — the `[1m]`
  suffix selects the 1M-context variant of a model.

## 2. The model catalog — the default comes from here, not the binary

- The catalog is fetched, not embedded: `https://downloads.claude.ai/model-catalog/v1/catalog.json`
  and `.../schema.json` [VERIFIED]. Override env: `CLAUDE_CODE_MODEL_CATALOG_URL`
  [VERIFIED]. The example URL `https://mirror.example.com/model-catalog/v1/catalog.json`
  appears only in help text [VERIFIED].
- The catalog is signed: strings `claude-code-model-catalog-v1`,
  `managed-model-catalog-public-key`, `claude-code-release-signing-key`
  [VERIFIED]. Verification mechanics are not in the strings [UNVERIFIED].
- Schema (field names seen in the binary) [VERIFIED]: `ModelsConfig`,
  `inferenceModels`, `InferenceModel`, `latest_per_family`,
  `modelDiscoveryUrlHint`, `anthropicFamilyTier`, `minDesktopVersion`,
  `isFamilyDefault`, `maxEffortReminderEnabled`, `discoveryEnabled`,
  `isBelowMinDesktopVersion`, `labelOverride`, `supports1m`, `prefer1m`,
  `MODEL_CATALOG_LOCATION_UNREADABLE_STAND_IN`.
- "model-catalog.json: latest_per_family must name a models[] entry that has a
  CATALOG_ID_TO_KEY line in configs.ts" [VERIFIED]. "model catalog missing entry
  for CATALOG_ID_TO_KEY id" is an error string [VERIFIED].
- "Models to show in the picker. First entry is the default." [VERIFIED]
- "The effort level the default model (the first `inferenceModels` entry, or
  the first model your endpoint returns under discovery) starts at in Chat,
  Cowork and Code, in place of Anthropic's recommended level" [VERIFIED].
- "changes which models are offered, their order, or the default model (the
  first `inferenceModels` entry): those, 1M-context variants, and
  `labelOverride` still come from `inferenceModels` / discovery, and a model
  the catalog does not list keeps t[he ...]" [VERIFIED].
- A model offers 1M "when its `inferenceModels` entry sets `supports1m` or,
  under discovery, when your gateway's model list marks it. Equivalent to
  setting `prefer1m` on each of those entries" [VERIFIED].
- A built-in Claude model ID "covers every dated and provider spelling of that
  model; an [ID] (e.g. `claude-sonnet-4-6`, or its Bedrock, Vertex, or Foundry
  ID) covers every dated and provider spelling" [VERIFIED].
- The binary does not contain a single hardcoded default model ID: `grep -o
  '.\{0,60\}defaultModel.\{0,120\}'` returns only schema fields
  (`isDefaultModel`, `defaultModel`, `defaultModelEffort`), no literal default
  ID [UNVERIFIED as a shipped default — the default is whatever the fetched
  catalog's first `inferenceModels` entry is at runtime].

## 3. Default model resolution

- Env overrides, all [VERIFIED] as names in the binary:
  `ANTHROPIC_DEFAULT_MODEL`, `ANTHROPIC_MODEL`, `ANTHROPIC_DEFAULT_OPUS_MODEL_NAME`,
  `ANTHROPIC_DEFAULT_OPUS_MODEL_DESCRIPTION`, `ANTHROPIC_DEFAULT_SONNET_MODEL_NAME`,
  `ANTHROPIC_DEFAULT_SONNET_MODEL_DESCRIPTION`, `ANTHROPIC_DEFAULT_HAIKU_MODEL_NAME`,
  `ANTHROPIC_DEFAULT_HAIKU_MODEL_DESCRIPTION`.
- "Set by ANTHROPIC_DEFAULT_MODEL" is a picker label [VERIFIED].
- "couldn't save it as your default: ANTHROPIC_MODEL is set to" — while
  `ANTHROPIC_MODEL` is set, `/model` cannot save a different default [VERIFIED].
- Picker labels [VERIFIED]: "Custom Opus model", "Custom Sonnet model",
  "Custom Haiku model - fastest for quick answers. Lower cost but less capable
  than Sonnet.", "Custom Fable model", "Sonnet 4.6 with 1M context window -
  for long sessions with large codebases".
- Resolution order (catalog first entry → env override → saved default) is
  reconstructed from the strings above, not stated as one ordered list
  [UNVERIFIED — no single "resolution order" string exists in the binary].

## 4. Fallback — step-down, refusal, credit

- Step-down: "The Default option steps down past a blocked model; if the
  Default has no allowed model to step down to, Claude Code will not start."
  [VERIFIED]. "family alias can also step down to an older version"
  [VERIFIED].
- Model refusal: `model_refusal_fallback` is a telemetry/notice tag:
  "After a refusal fallback it is idempotent with the end-of-turn
  model_refusal_fallback notice." "Not emitted when the retry ran or the user
  declined the retry dialog (model_refusal_fallback covers the retry case)."
  [VERIFIED]. It is also a `fast_mode_disabled_reason` value [VERIFIED].
- Fallback credit: beta `fallback-credit-2026-06-01` [VERIFIED]; strings
  `fallback_credit_token`, `tengu_fallback_credit_minted`,
  `tengu_fallback_credit_skipped`, `tengu_fallback_credit_outcome`,
  `tengu_fallback_credit_strip_as_mint_model` [VERIFIED]; "Per-iteration usage
  when the request ran several sampling iterations. Outcome of a fallback-credit
  token the request presented, or null." [VERIFIED]; "held back from a client
  that does not go straight to the API" appears adjacent to fallback-credit
  strings [VERIFIED — adjacency only, not a proven causal link].
- Kill-switch: `CLAUDE_CODE_NO_MODEL_FALLBACK` [VERIFIED]. "CLAUDE_CODE_NO_MODEL_FALLBACK
  is set: model substitution is disabled" [VERIFIED]. "CLAUDE_CODE_NO_MODEL_FALLBACK
  forbids model substitution" [VERIFIED]. "CLAUDE_CODE_NO_MODEL_FALLBACK tripwire:
  a model-fallback pivot was attempted" [VERIFIED]. "Compaction unavailable:
  CLAUDE_CODE_NO_MODEL_FALLBACK is set and model substitution is disabled"
  [VERIFIED]. "auto mode does not run on the fallback model" [VERIFIED].
  "Your model policy only allows overage..." / "Usage-credits-only model
  consent dialog was not answered" — overage consent gating [VERIFIED as strings].
- `FALLBACK_FOR_ALL_PRIMARY_MODELS` appears in the env-var list [VERIFIED];
  its exact semantics are not stated in the strings [UNVERIFIED].
- `CLAUDE_CODE_DISABLE_MODEL_ACCESS_FALLBACK` and `CLAUDE_CODE_LEGACY_MODEL_REMAP`
  appear in the env-var list [VERIFIED]; semantics not stated [UNVERIFIED].
- The exact ordered fallback chain (which model is tried after which) is NOT
  in the binary as a list [UNVERIFIED — grep for `fallback` returns mechanism
  strings and env names only; the chain is catalog/policy-driven at runtime].
- Non-streaming fallback: "Stream completed without receiving message_start
  event - triggering non-streaming fallback" [VERIFIED].

## 5. fast_mode

- States [VERIFIED]: `fast_mode_state` takes `on`, `cooldown`, `off`.
  "[useRemoteSession] Ignoring fast_mode_state that is not on/cooldown/off"
  [VERIFIED]. "A paused-after-rate-limit run is not here; it rides
  fast_mode_state as 'cooldown'." [VERIFIED].
- Related strings [VERIFIED]: `fast_mode`, `fast_mode_changed`,
  `fast_mode_disabled_reason`, `fast_mode_fallback_triggered`,
  `fast_mode_overage_rejected`, `fast_mode_picker_shown` (`tengu_fast_mode_picker_shown`),
  `fast_mode_toggled`, `fast_mode_unavailable`, `fast_mode_state`, `fast_modeoutput`,
  `fast_modeper_turn_timing`.
- Disabled reasons include `model_refusal_fallback` and `mythos` [VERIFIED].
- Env/config [VERIFIED]: `CLAUDE_CODE_SKIP_FAST_MODE_NETWORK_ERRORS`,
  `CLAUDE_CODE_SKIP_FAST_MODE_ORG_CHECK`, managed-setting `disableFastMode`.
  "fast mode is disabled for auto mode by config (disableFastMode); keeping the
  session model" [VERIFIED]. "auto mode disabled:
  tengu_auto_mode_config.disableFastMode with the /fast toggle on does not
  support aut[o mode]" [VERIFIED]. "disableFastModeBreakerFires" [VERIFIED].
- "Whether this model supports fast mode" is a per-model catalog capability
  flag [VERIFIED].
- What fast mode does to the request (which model/route it selects) is not
  stated in the strings [UNVERIFIED — grep for `fast_mode` returns state
  machine and gate strings only].

## 6. Service tiers

- `service_tier` request/response field [VERIFIED]. Values: "standard or
  fast.standard, priority or batch." [VERIFIED]. `service_tier_partial`
  [VERIFIED]. "standard, priority or batch" also appears in usage/cost
  strings [VERIFIED].
- Which tier a given run uses, and how tiers map to models or accounts, is
  not stated in the strings [UNVERIFIED].

## 7. Inference geography

- `inference_geo` is a usage/response field [VERIFIED]. In the live
  `--output-format json` run on this VM it was `""` (empty)
  [VERIFIED — observed 2026-12-10]. No list of geo values appears in the
  strings [UNVERIFIED — grep for `inference_geo` returns the field name only].

## 8. Context windows

- Windows are catalog-driven: "tokens (the context window it assumes)", "so
  it assumes a context window of" [VERIFIED]. Unknown-model enforcement:
  "CLAUDE_CODE_DISABLE_UNKNOWN_MODEL_WINDOW_ENFORCEMENT=1 restores the
  previous wait-for-the-API behavior." [VERIFIED]. Env var
  `CLAUDE_CODE_DISABLE_UNKNOWN_MODEL_WINDOW_ENFORCEMENT` [VERIFIED].
- "Context-size tags such as [1m] are ignored: the entry blocks the model at
  every context size." (managed-settings blocking) [VERIFIED].
- 1M context: beta `context-1m-2025-08-07` [VERIFIED]. "Shows one option for
  this model and requests 1M from your provider. Does nothing unless the entry
  offers 1M." [VERIFIED]. "or to sonnet[1m] for a 1M context window."
  [VERIFIED]. "Sonnet 4.6 with 1M context window - for long sessions with
  large codebases" [VERIFIED]. `CLAUDE_CODE_DISABLE_1M_CONTEXT` [VERIFIED].
  "to use it with its standard context window." / "' is not currently
  available for your account. to use its standard context window."
  [VERIFIED — 1M availability is account-gated].
- Retry ladder for the beta [VERIFIED]: "[betas] an HTTP 400 ; resending once
  without it" — `retry:context-1m-beta`. "both said \"invalid beta flag\", so
  it is sent again from the next attempt" / "says \"invalid beta flag\", which
  may be about also got an HTTP 400, so the backend is not recorded as
  rejecting it".
- Exact context-window token counts per model (200k, 1M, etc.) are NOT in the
  binary [UNVERIFIED — grep for `200000|1000000|100000|500000` returned only
  counts of the tokens as substrings of larger numbers; no per-model window
  table exists in the strings].

## 9. Prompt caching

- Usage fields [VERIFIED]: `cache_creation_input_tokens`,
  `cache_read_input_tokens`, `ephemeral_1h_input_tokens`,
  `ephemeral_5m_input_tokens`, `promptCacheRequested`, "Cache writes by TTL."
- Beta: `extended_cache_ttl` (1 ref) and `prompt-caching-scope-2026-01-05`
  (1 ref) [VERIFIED].
- Pricing fields [VERIFIED]: `inputPerMtok`, `outputPerMtok`,
  `cacheReadPerMtok`, `cacheWritePerMtok` (field names in the cost-estimate
  code); display strings "USD per million input tokens", "USD per million
  output tokens", "per million prompt-cache read tokens". "replaces Anthropic
  list price for one model in the Usage page's estimate, in USD per million
  tokens (`inputPerMtok`, `outputPerMtok`, `cacheReadPerMtok`, `cach[eWritePerMtok]`)"
  [VERIFIED]. No actual per-model prices are in the binary [UNVERIFIED].
- TTL values (5m default, 1h extended) are the field names only; no TTL
  selection logic is in the strings [UNVERIFIED].

## 10. Thinking and effort

- "Claude decides when and how much to think (Opus 4.6+). Fixed thinking
  token budget (older models)" [VERIFIED]. "No extended thinking" is a
  per-model state [VERIFIED]. "Whether this model supports adaptive thinking
  (Claude decides when and how much to think)" and "Whether thinking can be
  turned off for this model" are per-model capability flags [VERIFIED].
- "Controls Claude's thinking/reasoning behavior. When set, takes precedence
  over the deprecated maxThinkingTokens." [VERIFIED].
- Effort (`output_config.effort`) [VERIFIED]: "the default is `medium` on this
  model, where {{PREV_OPUS_NAME}} defaults to `high`." [VERIFIED]. "Highest
  effort level offered for this model; higher levels are hidden and never
  requested by Claude Desktop. An unrecognized value caps the model at low."
  [VERIFIED]. "Available effort levels for this model" is a catalog field
  [VERIFIED]. "` returns a 400 at every effort, as does a thinking budget.
  Control depth with `output_config.effort` instead" [VERIFIED].
- Retry ladder [VERIFIED]: "retry:effort-unsupported [effort] the server
  refused effort for model ... other requests to this model keep theirs (the
  output_config.effort field or the anthropic-beta value ..."; "retry:org-effort-cap
  [effort] the API refused effort ... Sending the request again at no more
  than '', as later requests to this model will be ... as above the
  organization's cap for model ... Sending the request again without either;
  this Claude Code process will not send either to this model again."
  `CLAUDE_CODE_EFFORT_LEVEL`, `CLAUDE_CODE_MAX_EFFORT_REMINDER` [VERIFIED].
- Thinking display/binding betas [VERIFIED]: `thinking-token-count-2026-05-13`,
  `thinking-binding-controls`, `thinking-display-updates-2026-08-18`,
  `redact-thinking-2026-02-12`. Retry strings: "retry:thinking-binding-controls
  [thinking] server rejected the thinking-binding-controls beta; dropping the
  header and the block_binding value for this conversation and retrying.";
  "retry:thinking-token-count-beta [thinking-token-count] server rejected the
  beta; dropping it for this conversation and retrying."; "retry:thinking-display-highlights
  [thinking] server rejected thinking.display highlights; asking for omitted
  for the rest of this process and retrying."
- "Thinking can't be turned off for this model" [VERIFIED].
- `tengu_effort_clamped_thinking_disabled` [VERIFIED].

## 11. Structured outputs

- Beta `structured-outputs-2025-12-15` [VERIFIED]; retry:
  "retry:structured-outputs-unsupported rejected output_config.format; latching
  unsupported and retrying without it." [VERIFIED].
- Batch cap beta: "`Betas: []anthropic.AnthropicBeta{\"output-300k-2026-03-24\"}`
  raises the `max_tokens` cap to 300,000 for batches on supported models."
  [VERIFIED]. "For example, `.addBeta(\"output-300k-2026-03-24\")` raises the
  `max_tokens` cap to 300,000 for batches on supported models." [VERIFIED].

## 12. Beta inventory — every dated beta flag found

From `grep -o "[a-z][a-z0-9-]*-20[0-9][0-9]-[0-9][0-9]-[0-9][0-9]"` plus
named-beta greps. Counts are string occurrences. [VERIFIED as present in the
binary; whether each beta is sent on a given request is runtime-dependent.]

| Beta | Hits |
|---|---|
| files-api-2025-04-14 | 14 |
| context-1m-2025-08-07 | 1 (+ `retry:context-1m-beta`) |
| thinking-token-count-2026-05-13 | 1 |
| structured-outputs-2025-12-15 | 1 |
| output-300k-2026-03-24 | 2 |
| fallback-credit-2026-06-01 | 1 |
| server-side-fallback-2026-07-01 | 2 |
| server-side-fallback-2026-06-01 | 1 |
| token-counting-2024-11-01 | 1 |
| message-batches-2024-09-24 | 1 |
| oauth-2025-04-20 | 1 |
| prompt-caching-scope-2026-01-05 | 1 |
| redact-thinking-2026-02-12 | 1 |
| thinking-display-updates-2026-08-18 | 1 |
| dangerous-tool-use-classifier-tool-calls-2026-11-23 | 1 |
| dangerous_tool_use_20261015 | 1 |
| task-budgets-2026-03-13 | 1 |
| message-threads-2026-08-12 | 1 |
| mid-conversation-tool-changes-2026-07-01 | 1 |
| managed-agents-2026-04-01 | 1 |
| oidc-federation-2026-04-01 | 1 |
| web-search-2025-03-05 | 1 |
| web-search-results-only-2026-11-15 | 1 |
| tool-search-tool-2025-10-19 | 1 |
| agent-memory-2026-07-22 | 1 |
| mcp-tunnels-2026-06-22 | 1 |
| user-profiles-2026-08-18 | 1 |
| auto-mode-classifier-2026-07-16 | 1 |
| claude-code-side-query-2026-09-29 | 1 |
| subagent-review-2026-11-17 | 1 |
| mid-conversation-system-clear-at-2026-08-21 | 1 |
| workflow-size-prompting-ambientresumption-2026-10-08 | 1 |
| afk-mode-2026-01-31 | 1 |
| vertex-2023-10-16 | 1 |
| pre-2026-07-28 | 3 |
| foo-2025-01-01 | 2 |
| widgetdreaming-2026-04-21 | 1 |

Undated named betas/flags [VERIFIED]: `thinking-binding-controls`,
`thinking-token-count`, `structured-outputs`, `extended_cache_ttl`,
`message_thread_urls`, `data-flow` (5), `tool-provenance` (3,
`tool-provenance-server-url`), `tengu_federated_possum`, `inline-tools-2026-09-15`,
`claude-code-side-query-2026-09-29`.

Beta retry ladder, in the order the strings describe it [VERIFIED]:
1. `retry:context-1m-beta` — HTTP 400 → resend once without it.
2. `retry:thinking-binding-controls` — server rejects → drop header + `block_binding` for the conversation.
3. `retry:thinking-token-count-beta` — server rejects → drop it for the conversation.
4. `retry:thinking-display-highlights` — server rejects → ask for omitted for the rest of the process.
5. `retry:structured-outputs-unsupported` — `output_config.format` rejected → latch unsupported, retry without it.
6. `retry:effort-unsupported` / `retry:org-effort-cap` — server/org refuses effort → resend without effort, never send it to that model again in this process.
7. `retry:data-flow-strip` / `retry:data-flow-unnamed` — HTTP 413 or refusal with the `data_flow` field → retry without it.
8. `retry:tool-provenance-server-url` — stays off for the remaining attempts of the request, sent again on the next request.

Also: "anthropic-beta ignored: experimental betas are disabled by your
organization" (org-level beta suppression) [VERIFIED]. "experimental betas are
disabled by your organization" [VERIFIED].

## 13. Rate limits and overage

- Response headers [VERIFIED]: `anthropic-ratelimit-unified-overage-reset`,
  `anthropic-ratelimit-unified-overage-surpassed-threshold`,
  `anthropic-ratelimit-unified-overage-period`,
  `anthropic-ratelimit-unified-overage-disabled-reason`,
  `anthropic-ratelimit-unified-overage-scope`,
  `anthropic-ratelimit-unified-overage-utilization`,
  `anthropic-ratelimit-unified-overage-period-monthly-utilization`,
  `anthropic-ratelimit-unified-overage-period-channel-utilization`,
  `anthropic-ratelimit-unified-5h-reset`,
  `anthropic-ratelimit-unified-grace-status`,
  `anthropic-ratelimit-unified-fallback`,
  `anthropic-ratelimit-unified-upgrade-paths`.
- "Per-window usage for the session (5-hour), weekly (7-day), and overage-i[n...]"
  [VERIFIED]. "Which spend limit blocked the request when it is not the
  member's own cap: 'group_pool' means a pooled group budget shared [with ...]"
  [VERIFIED].
- 429 classification [VERIFIED]: "carries that error_code, and nothing clears
  it by itself), rate_limit (any other 429, even a usage-credits refusal that
  has no such code or that clears by itself), auth_failed (sign in agai[n])".
  Error types in code: `rate_limit_error`, `overloaded_error`, `api_error`,
  `timeout_error` [VERIFIED]. `server_unavailable_rate_limited` [VERIFIED].
- Retry-after / backoff durations are not stated in the strings
  [UNVERIFIED — grep for `retry-after|retry_after|backoff` returned no
  model-path matches].

## 14. Providers — the model ID changes with the provider

- Provider selectors, all [VERIFIED] as env names: `CLAUDE_CODE_USE_BEDROCK`,
  `CLAUDE_CODE_USE_VERTEX`, `CLAUDE_CODE_USE_FOUNDRY`, `CLAUDE_CODE_USE_GATEWAY`,
  `CLAUDE_CODE_USE_MANTLE`, `CLAUDE_CODE_USE_ANTHROPIC_AWS`,
  `CLAUDE_CODE_USE_ANTHROPIC_GOOGLE_CLOUD`.
- Help text [VERIFIED]: "Amazon Bedrock: set CLAUDE_CODE_USE_BEDROCK=1 with
  AWS credentials (https://code.claude.com/docs/en/amazon-bedrock) Microsoft
  Foundry: set CLAUDE_CODE_USE_FOUNDRY=1" (truncated in the string).
  Foundry creds: `ANTHROPIC_FOUNDRY_AUTH_TOKEN`, `ANTHROPIC_FOUNDRY_API_KEY`,
  "Azure sign-in for Entra, or your proxy token" [VERIFIED].
- "downloads through a custom API address are not supported yet (Claude Code
  refused the API cal[l])" [VERIFIED].
- Provider model-ID rule [VERIFIED]: "a built-in Claude model ID (e.g.
  `claude-sonnet-4-6`, or its Bedrock, Vertex, or Foundry ID) covers every
  dated and provider spelling of that model".
- 3P probe: `CLAUDE_CODE_3P_PROBE_WROTE_HAIKU_DEFAULT`,
  `CLAUDE_CODE_3P_PROBE_WROTE_OPUS_DEFAULT`,
  `CLAUDE_CODE_3P_PROBE_WROTE_SONNET_DEFAULT` [VERIFIED — names only].
- Which provider a given run uses, and the per-provider endpoint URLs, are
  not in the strings beyond the env names and the Bedrock `us.anthropic.*`
  IDs [UNVERIFIED].

## 15. Managed-settings enforcement (availableModels / deniedModels)

- "Models users cannot select, even when availableModels allows them. A family
  alias (\"opus\") blocks that family. A model ID blocks that version in every
  spelling: dates, -fast and provider prefixes are ignored, so
  \"claude-opus-5-5\" blocks every Opus 5.5 ID but not Opus 5. An ID with no
  minor version (\"claude-opus-5\") also blocks later minor versions, as it
  allows them in availableModels." [VERIFIED]. "An empty deniedModels entry was
  ignored." [VERIFIED]. "deniedModels contained a non-string entry" [VERIFIED].
- "With \"exact\" and a list that names at least one model, the Default option
  also uses only a liste[d set]" [VERIFIED].
- `enforceAvailableModels` [VERIFIED]: "enforceAvailableModels: no
  availableModels entry expands to an allowed model"; "enforceAvailableModels:
  no availableModels entry survived; using the first of them"; "enforceAvailableModels:
  the managed modelOverrides target \"\" is server-unavailable; using the
  unmapped candidate"; "model enforcement from user/project settings is
  disabled until the policy so[urce loads]" (cascade-trust refusal)
  [VERIFIED]. "Org default model" / "managed_deny_default" [VERIFIED].
- "Read from managed settings only." (the deniedModels/availableModels rules)
  [VERIFIED].

## 16. Subagent and workflow models

- Env vars, all [VERIFIED] as names: `CLAUDE_CODE_SUBAGENT_MODEL_FORCE`,
  `CLAUDE_CODE_SUBAGENT_NO_SMALL_MODELS`, `CLAUDE_CODE_SUBAGENT_EFFORT`,
  `CLAUDE_CODE_WORKFLOW_SUBAGENT_MODEL`.
- "CLAUDE_CODE_SUBAGENT_MODEL_FORCE is on" [VERIFIED].
  "CLAUDE_CODE_WORKFLOW_SUBAGENT_MODEL is set" [VERIFIED].
- Which model subagents use by default (Haiku is the usual claim) is NOT
  stated in the strings [UNVERIFIED — grep for `subagent` + `haiku` returned
  no default-model statement].

## 17. Auto mode classifier

- Beta `auto-mode-classifier-2026-07-16` [VERIFIED]. "Auto mode classifier
  transcript exceeded context window; will try to compact the conversation
  before the next request" [VERIFIED]. "the auto mode classifier transcript
  exceeded its context window, and no permission prompt is raised for this
  tool." [VERIFIED]. `tengu_auto_mode_classifier_overflow_compact`
  [VERIFIED]. Which model the classifier runs on is not stated
  [UNVERIFIED].

## 18. Symbols — what nm can and cannot say

- `nm` on the binary returns 1,257 lines; `grep -i "model"` and
  `grep -i "anthropic\|api_client\|http_client"` over `/tmp/claude-nm.txt`
  return zero matches [VERIFIED]. The symbol table is the Bun 1.2 runtime
  (e.g. `v8::CpuProfiler`, `@@BUN_1.2`); the application JS is embedded in
  the Bun bundle and its symbols are not in the ELF symbol table
  [VERIFIED — `nm -D` sample shows `v8`/`BUN_1.2` symbols only]. Deeper
  function-level recovery would need Bun bundle extraction, not `nm`
  [UNVERIFIED — not attempted in this lane].

## 19. Unsettled — exact greps that failed

- Shipped default model ID: `grep -o '.\{0,60\}defaultModel.\{0,120\}'`
  returns schema fields only; no literal default ID in the binary.
- Ordered fallback chain: `grep -i fallback` returns mechanism/env strings
  only; no ordered list.
- Per-model context-window token counts: `grep -o "200000\|1000000\|100000\|500000"`
  returns substring counts only; no per-model table.
- Per-model prices: `grep -o '.\{0,80\}per million [a-z_ ]*tokens.\{0,60\}'`
  returns field names and display labels only; no price values.
- fast_mode's request-level effect: `grep fast_mode` returns state/gate
  strings only.
- Subagent default model: `grep subagent` + `haiku` returns no default
  statement.
- Retry-after/backoff durations: `grep retry-after|retry_after|backoff`
  returns no model-path matches.
- `:0` suffix on provider catalog IDs: context greps return catalog-table
  fragments only.
- `FALLBACK_FOR_ALL_PRIMARY_MODELS`, `CLAUDE_CODE_DISABLE_MODEL_ACCESS_FALLBACK`,
  `CLAUDE_CODE_LEGACY_MODEL_REMAP`: names in the env-var list only; no
  semantics strings.
