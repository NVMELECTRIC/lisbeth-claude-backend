# POST /v1/messages protocol — Claude Code 2.1.341

Lane 3 of 7. This lane owns this file only.

## Sources and method

- Binary: `/usr/lib/node_modules/@anthropic-ai/claude-code/bin/claude.exe`
  (ELF 64-bit, 300,528,488 bytes, not stripped).
- Strings: `/tmp/claude-strings.txt` (2,035,971 lines, 27,895,401 bytes).
- Symbols: `/tmp/claude-nm.txt`, `/tmp/claude-nm-dynamic.txt` (1,257 lines each).
- Method: strings first, symbols second, disassembly where strings don't
  settle it. Adjacent strings in the binary usually belong to the same JS
  object literal or the same SDK doc block; adjacency is marked as evidence
  where it is used.
- Claim tags: `[VERIFIED]` = seen in the binary (string, symbol, or
  embedded SDK doc string). `[UNVERIFIED]` = inferred, or from Anthropic's
  public docs — the doc is named. Never a field, event, or value invented.
- String counts in the binary: `content_block_delta` 20, `message_start` 17,
  `message_delta` 15, `message_stop` 14, `content_block_stop` 13,
  `tool_use` 993, `tool_result` 98, `stop_reason` 20, `max_tokens` 52,
  `input_tokens` 24, `output_tokens` 11, `cache_creation` 11,
  `cache_read` 12, `thinking` 389, `mcp_servers` 42, `529` 37,
  `temperature` 12, `top_p` 14, `top_k` 1, `stop_sequences` 1,
  `partial_json` 3, `cited_text` 1.

## 0. Runtime — what speaks the protocol

- [VERIFIED] The binary is a Bun single executable. The fetch User-Agent
  string in the binary reads `Bun/1.4.6`. The dynamic symbol table
  (`nm -D`) contains V8, libuv (`uv_*`), and libc imports and **no**
  libcurl, libssl, or libcrypto — TLS is statically linked inside; there is
  no external HTTP/TLS library to intercept.
- [VERIFIED] The symbol table holds runtime symbols only (V8, libuv, libc).
  There are no Claude Code application symbols — no JS function names for
  the API client. `objdump` on symbol addresses cannot recover the JS
  client logic; the strings file is the source for the protocol, and the
  embedded SDK documentation strings are the source for the schema.
- [VERIFIED] HTTP/2 is used (`HTTP/2 HTTP/1.1` in the binary; `Http2Stream`
  error paths). `Accept-Encoding` sent: `gzip, deflate, br, zstd`.
  Environment proxy is honored (`shouldUseEnvProxy`; `upstream answered
  407 (Proxy Authentication Required)`).

## 1. Endpoint and transport

- [VERIFIED] `POST https://api.anthropic.com/v1/messages` — the core call.
  Also used: `POST /v1/messages/count_tokens`, `GET /v1/models`,
  `POST /v1/messages/batches` (Lane 6 owns batches).
- [VERIFIED] Request headers, from binary strings:
  `Content-Type: application/json` (server enforces it:
  `Content-Type must be application/json`),
  `Accept: application/json, text/event-stream` (server enforces it:
  `Client must accept both application/json and text/event-stream`),
  `x-api-key` (API-key auth) or `Authorization: Bearer` (OAuth),
  `anthropic-version` (value `2023-06-01` per Anthropic API docs),
  `anthropic-beta` (comma list of beta flags, see §13).
- [VERIFIED] Request bodies are compressed: gzip is latched on by default
  and latched off on rejection
  (`tengu_gzip_request_body_latch_cleared`, `request body rejected
  (rollout=gzip latched off ...)`); zstd is available
  (`zstd off for the process, gzip unchanged`).
- [VERIFIED] A proxy or gateway on the path must pass `anthropic-beta`,
  the `safeguards` request field, and the `safeguard_results` response
  field unchanged (verbatim binary string).

## 2. Request object

Field table. `stream: true` is sent (`stream: true`, `stream: !0` in
minified JS — 3 occurrences each) [VERIFIED].

| Field | Status | Evidence |
|---|---|---|
| `model` | [VERIFIED] | `buildRequestParams`, `mint_model`, `bodyModel` |
| `max_tokens` | [VERIFIED] name; value [UNVERIFIED] | 52 occurrences; no Claude Code default value found in strings |
| `messages` | [VERIFIED] | `requestDigest: a memo needs body.messages to be an array` |
| `system` | [VERIFIED] | `Pass systemPrompt, appendSystemPrompt and appendSubagentSystemPrompt as text` — sent as text; SDK docs show it may also be an array of `{type:"text", text, cache_control}` blocks |
| `tools` | [VERIFIED] | `tools[] is not a list` validation; `input_schema` per tool |
| `tool_choice` | [VERIFIED] | `tool_choice {type:'tool', name:''...}` (forced tool); `acceptsForcedToolChoice`, `forced_tool_choice` |
| `thinking` | [VERIFIED] | see §7 |
| `temperature` | [VERIFIED] name; per-model use [UNVERIFIED] | 12 occurrences; latch: `Claude Code will not send temperature to this model again until a provider or route switch or a reset such as /clear, /compact, /cd, a worktree switch or resume` |
| `top_p` / `top_k` | [UNVERIFIED] | names present (14 / 1 occurrences) but no clean request-builder evidence |
| `stop_sequences` | [UNVERIFIED] | name present once, as an internal identifier only; no wire evidence |
| `metadata` | [VERIFIED] | `metadata":{"user_id":""}` |
| `service_tier` | [VERIFIED] partial | usage carries `service_tier`; values seen `standard or fast` (adjacent `standard, priority or batch` is not cleanly attributable — [UNVERIFIED]) |
| `mcp_servers` | [VERIFIED] name; shape [UNVERIFIED] | 42 occurrences, mostly OAuth scope `user:mcp_servers` and internal ids; beta `mcp-servers-2025-12-04` present; wire shape not settled from the binary (Anthropic docs: `{type:"url", url, name, authorization_token, tool_configuration}`) |
| `container` | [VERIFIED] name | `The code-execution container used by the request, if any` — code-execution container field on the Message |
| `context_management` | [VERIFIED] | `clear_tool_uses_20250919` edit; see §12 |
| `output_config` | [VERIFIED] | `{effort, format}`; see §8 |
| `betas` | [VERIFIED] | request carries a betas list; see §13 |
| `fallback_credit_token` / `fallbacks` | [VERIFIED] names; shape [UNVERIFIED] | `fallback and fallbacks cannot both be set`; `server-side fallback is not supported`; betas `server-side-fallback-2026-07-01`, `server-side-fallback-2026-06-01` |

## 3. Request content blocks

- [VERIFIED] Verbatim block-type regex from the binary:
  `^(text|image|document|tool_use|tool_result|thinking|redacted_thinking)$`
- [VERIFIED] Verbatim SDK doc: "A request content block. text, image,
  document, search_result, tool_use, tool_result and thinking blocks are
  modelled; the other API block types are accepted by type tag only, and
  consumers must tolerate types newer than this list."
- [VERIFIED] Verbatim: "A bare string (shorthand for one text block) or a
  list of content blocks." A user message's `content` may be a plain string.
- [VERIFIED] Verbatim: "An Anthropic Messages API user message: a
  MessageParam with role \"user\" whose content is a string or an array of
  content blocks (text, image, document, tool_result, ...). See the
  Messages API reference for the block types."
- [VERIFIED] Tool definition: `input_schema` is a JSON Schema;
  "Parameters of this tool, as a JSON schema (the API does not check calls
  against it)". Only draft 2020-12 is checked server-side. On refusal the
  client retries without the `$schema` key
  (`retry:tool-schema-refused - Claude Code sends it again without its
  $schema key`).
- [VERIFIED] Tool result shape (verbatim, Ruby SDK doc in the binary):
  `{ type: "tool_result", tool_use_id: block.id, content: "user declined",
  is_error: true }`
- [VERIFIED] Verbatim: "The tool output: a string, or text / image /
  search_result / document blocks." A tool_result's `content` may be a
  plain string or an array of those block types.
- [VERIFIED] Image block: media types `image/jpeg, image/png, image/gif
  or image/webp`; "Where the image bytes come from (inline base64, a URL,
  or a file upload)." Client validation strings: `image block has no
  source object`, `image block source must be an object`, `base64 image
  media_type must be a string`.
- [VERIFIED] Document block: media types `application/pdf`, `text/plain`;
  "Where the document comes from (inline base64 PDF, inline text, inline
  blocks, a URL, or a file upload)." "Document content given inline as
  text and image blocks."
- [VERIFIED] `tool_choice` values seen: `{type:'tool', name: ...}` forced
  tool; `auto` / `any` / `none` are [UNVERIFIED] from the binary alone
  (Anthropic docs define them).

## 4. Response — the Message object

- [VERIFIED] Verbatim SDK doc: "A Messages API Message (a BetaMessage,
  possibly one streamed block of it), as SDK assistant messages carry it."
- [VERIFIED] Message fields, from the SDK field docs in the binary:
  `id` (prefix `msg_`; Bedrock variant `msg_bdrk_`), `type: "message"`,
  `role: "assistant"`, `content: []` (array of content blocks),
  `model`, `stop_reason`, `stop_sequence`, `usage`,
  `stop_details` (structured refusal details, when `stop_reason` is
  `refusal`), `context_management` (edits applied during the request, if
  any), `container` (code-execution container used, if any).
  The assembled object shape is [VERIFIED] as binary docs; the wire JSON
  was not captured live.
- [VERIFIED] Stop reasons, verbatim: "end_turn, max_tokens,
  stop_sequence, tool_use, pause_turn, refusal, ...; null while the
  message is still streaming."
- [VERIFIED] `stop_reason === 'max_tokens' ? 'truncated' : 'ok'` — the
  client maps `max_tokens` to `truncated`, anything else to `ok`.
- [VERIFIED] Refusal details: `stop_reason == :refusal &&
  message.stop_details`; `message.stop_details.category` (e.g. a refusal
  category string). The client has a refusal-fallback path:
  `model_refusal_fallback`, `CLAUDE_CODE_REFUSAL_FALLBACK_CATCH_ALL`,
  `refused_default`, `refused_not_ready`.
- [VERIFIED] Thinking blocks precede text blocks in `content`
  ("ThinkingBlock(s) precede TextBlock in content").

## 5. Streaming — SSE event grammar

- [VERIFIED] Verbatim SDK doc: "One Anthropic Messages API streaming
  event (message_start, content_block_start, content_block_delta,
  content_block_stop, message_delta, message_stop) as defined for the
  streaming Messages API."
- [VERIFIED] Event framing: SSE, `Content-Type: text/event-stream`;
  the Stainless helper is named `fromSSEResponse` / `fromReadableStream`.
  The client parses `event:` / `data:` lines into those six events plus
  `ping` and `error`.
- [VERIFIED] Event order per response:
  `message_start` → (`content_block_start` → `content_block_delta`×n →
  `content_block_stop`)×n → `message_delta` → `message_stop`.
- [VERIFIED] Event shapes (names verified; payload assembly is binary
  docs + Anthropic docs):
  - `message_start`: `{type, message: {id, type:"message",
    role:"assistant", content:[], model, stop_reason:null,
    stop_sequence:null, usage}}`
  - `content_block_start`: `{type, index, content_block}` where the block
    starts empty: text `{type:"text", text:""}`, tool_use
    `{type:"tool_use", id, name, input:{}}`, thinking
    `{type:"thinking", thinking:"", signature:""}`
  - `content_block_delta`: `{type, index, delta}` — see §6
  - `content_block_stop`: `{type, index}`
  - `message_delta`: `{type, delta:{stop_reason, stop_sequence},
    usage:{output_tokens}}`
  - `message_stop`: `{type}`
  - `ping`: `{type:"ping"}`
  - `error`: `{type:"error", error:{type, message}}` — verbatim example
    from the binary: `"type":"error","error":{"type":
    "authentication_error","message":"invalid x-api-key"`
- [VERIFIED] Validation errors the client raises on malformed streams
  (exact strings): `content_block_start_without_content_block`,
  `content_block_delta_without_delta_type`,
  `content_block_not_found_stop`, `content_block_closed_start`,
  `content_block_closed_delta`, `content_block_type_mismatch_input_json`,
  `content_block_type_mismatch_thinking_delta`,
  `event referenced an unstarted content block`,
  `message_delta_without_delta`, `message_start_without_message`,
  `Stream ended before the response was complete`,
  `Stream completed with message_start but no content blocks completed`,
  `Stream ended without receiving any events`.
- [VERIFIED] Non-streaming fallback: `Stream completed without receiving
  message_start event - triggering non-streaming fallback`,
  `tengu_nonstreaming_fallback_started`,
  `tengu_streaming_fallback_to_non_streaming`,
  `retryWithoutStreaming`, `Non-streaming fallback also failed`,
  `nonStreamingTimeoutMs`. The fallback re-issues the request without
  `stream` and takes the whole Message JSON as one response.
- [VERIFIED] Idle timeouts: `Streaming idle timeout (byte-level)`,
  `Stream idle timeout - partial response received`,
  `tengu_streaming_idle_timeout`, `cli_streaming_idle_timeout`,
  `api_request_retry_deadline`. Exact durations are [UNVERIFIED] (numeric
  constants, not strings).

## 6. Delta types

- [VERIFIED] Delta type enum, from the binary's enum list:
  `text_delta`, `input_json_delta`, `thinking_delta`,
  `signature_delta`, `citations_delta`, `compaction_delta`.
- [VERIFIED] Delta payloads (names verified; field assembly is binary
  docs):
  - `text_delta`: `{type:"text_delta", text}` — validated:
    `text_delta_without_text`
  - `input_json_delta`: `{type:"input_json_delta", partial_json}` —
    validated: `input_json_delta_without_partial_json`
  - `thinking_delta`: `{type:"thinking_delta", thinking}` — validated:
    `thinking_delta_without_thinking`
  - `signature_delta`: `{type:"signature_delta", signature}` — validated:
    `signature_delta_without_signature`
  - `citations_delta`: `{type:"citations_delta", citation}` — validated:
    `citations_delta_without_citation`
  - `compaction_delta`: Claude Code extension; payload fields
    [UNVERIFIED] (name only in the binary)
- [VERIFIED] Citation locations, verbatim: "char_location,
  page_location, content_block_location, web_search_result_location,
  search_result_location". Citation objects carry `cited_text`
  (and `charEnds`).
- [VERIFIED] `thinking_delta` also carries `estimated_tokens` and
  `estimated_tokens_delta` during the redacted-thinking phase, verbatim:
  "Live thinking-token estimate, digested from thinking_delta.
  estimated_tokens during the redacted-thinking phase (where the API
  otherwise streams only pings). estimated_tokens is the running total
  for the current thinking block; estimated_tokens_delta is the increment
  carried by this frame. Approximate progress for spinners/pills, not the
  authoritative billed output_tokens."

## 7. Thinking

- [VERIFIED] Request `thinking` config, from the SDK docs embedded in the
  binary:
  - Newest models (Fable / Mythos 5/5.1/5.2, Opus 4.8, Opus 4.7, and the
    current Opus/Sonnet): "thinking is always on - omit `thinking` (or
    send `{ type: \"adaptive\" }`, which is equivalent); `{ type:
    \"disabled\" }` returns a 400 at every effort, as does a thinking
    budget. Control depth with `output_config.effort` instead."
  - Previous Opus: "thinking is on by default - omitting `thinking:`
    runs adaptive (`{ type: \"adaptive\" }` is equivalent)... `{ type:
    \"disabled\" }` is accepted only at effort `high` or lower; pairing
    it with `xhigh`/`max` returns a 400."
  - Older models: "Use `thinking: { type: \"enabled\", budget_tokens: N }`
    (must be < `max_tokens`, min 1024)."
  - "`budget_tokens` is removed on Fable / Mythos 5/5.1/5.2, [current
    Opus], Opus 4.8, and 4.7 (400 if sent); deprecated on Opus 4.6 and
    Sonnet 4.6."
- [VERIFIED] Thinking block: `{type:"thinking", thinking, signature}`;
  redacted block: `{type:"redacted_thinking", data}`. The signature is
  opaque: "`$block->signature` is an opaque string - preserve verbatim if
  passing thinking blocks back in multi-turn conversations". Thinking and
  redacted_thinking blocks cannot be modified on replay: "server rejected
  a thinking block ... blocks cannot be modified", "signature in thinking
  block field required", "invalid data in redacted_thinking block",
  "invalid_thinking_signature".
- [VERIFIED] `thinking.display`: "The thinking.display Claude Code put
  in the API request body for the response this event belongs to. If
  anything rewrites the request on its way to the API, this value still
  states what Claude Code sent, not what the API received. Two responses
  of one turn can differ. Set on `message_start`, on a thinking block's
  `content_block_start` and on `thinking_delta` events when the body had
  a display; absent on every other event, on Remote Control (interactive
  terminal) sessions and from older producers."
- [VERIFIED] Client latches: `effort_thinking_disabled_clamp`,
  `thinkingTypeOverride`, `thinking.budget_tokens`,
  `thinking_token_count` beta (`thinking-token-count-2026-05-13`),
  `thinking-binding-controls` beta (`thinking-binding-controls-2026-08-01`).

## 8. output_config — effort, format, task budget

- [VERIFIED] `output_config.effort`: effort levels seen — `medium`
  (default on one model: "the default is `medium` on this model"),
  `high`, `xhigh`, `max`, `auto` ("demoted to auto: extended thinking is
  active"). "requires a model that supports per-turn effort".
  `tengu_effort_clamped_thinking_disabled`.
- [VERIFIED] `output_config.format`: structured outputs, beta
  `structured-outputs-2025-12-15`; `output_config.format.schema`;
  "output_format is deprecated" (use `output_config.format`).
  On rejection the client retries without it:
  `retry:structured-outputs-unsupported rejected output_config.format;
  latching unsupported and retrying without it`.
- [VERIFIED] Task budget: `output_config: { task_budget: { type: :tokens,
  total: 64_000 } }` with beta `task-budgets-2026-03-13`.

## 9. The tool loop

- [VERIFIED] Loop, from the SDK docs in the binary: the assistant message
  carries `tool_use` blocks; the client executes them and sends a user
  message with `tool_result` blocks (`tool_use_id` matching the call),
  then requests again. `runUntilDone`, `runner.feed_messages`.
- [VERIFIED] Denied calls break the loop: "next if tool_uses.empty? ||
  user_approved?(tool_uses); break if (denied_turns += 1) > 5" — after 5
  denied turns the runner stops feeding tool results.
- [VERIFIED] `disable_parallel_tool_use` exists (1 occurrence) on
  `tool_choice` [UNVERIFIED] as a wire field (docs-known).
- [VERIFIED] Server tools: `server_tool_use` block type, `web_search` /
  `web_fetch` server tools, `web_search_tool_result` /
  `web_fetch_tool_result` result blocks; usage counts
  `web_search_requests` / `web_fetch_requests` under
  `usage.server_tool_use`. `mcp_tool_use` / `mcp_tool_result` block types
  exist for MCP servers.
- [VERIFIED] Deferred tools: `deferred_tools_record`,
  `deferred_tools_delta`, beta `tool-search-tool-2025-10-19`; "Tool search
  disabled: no deferred tools available to search". Tool definitions may
  be deferred and fetched on demand instead of sent in every request.
- [VERIFIED] Tool inputs on the wire: `wireToolInputs`, `textAsWritten`;
  `input` is streamed as `partial_json` fragments and assembled
  (`content_block_input_not_string` validation).

## 10. Usage and cost accounting

- [VERIFIED] Usage object fields: `input_tokens`, `output_tokens`,
  `cache_creation_input_tokens`, `cache_read_input_tokens`,
  `server_tool_use` (`web_search_requests`, `web_fetch_requests`).
  `cache_creation` breaks down as `ephemeral_1h_input_tokens` and
  `ephemeral_5m_input_tokens`.
- [VERIFIED] Usage arrives twice: on `message_start` (input side) and on
  `message_delta` (output side — `tengu_message_delta_usage_missing`
  when absent). "Per-iteration usage when the request ran several
  sampling iterations."
- [VERIFIED] Cost is computed locally by the client from usage:
  `recordModelCallCost`, `recordCost`, `costUSD`, `usageForModel`,
  `usageSinceLastResult`, `recordSpentTokens`, `markUnknownModelCost`,
  `thinkingTokensReported`, `thinking_duration_ms`.
- [VERIFIED] Pricing tier keys in the signed model catalog
  (`claude-code-model-catalog-v1`): `tier_2_10_cache_read_0_10`,
  `tier_3_15`, `tier_4_20_cache_read_0_20`, `tier_5_25`,
  `tier_8_40_cache_read_0_20`, `tier_10_50_cache_read_0_25_haiku`,
  `tier_15_75`. Dollar decode of these keys is [UNVERIFIED].
- [VERIFIED] Rate-limit headers the client reads:
  `anthropic-ratelimit-requests-remaining`,
  `anthropic-ratelimit-tokens-reset`, and the unified family
  `anthropic-ratelimit-unified-*` (`status`, `reset`, `overage-status`,
  `overage-period`, `overage-utilization`, `overage-disabled-reason`,
  `overage-scope`, `overage-in-use`, `overage-surpassed-threshold`,
  `grace-status`, `upgrade-paths`).

## 11. Errors

- [VERIFIED] SSE error event: `{type:"error", error:{type, message}}`
  (verbatim example in §5).
- [VERIFIED] HTTP error body: `{"type":"error","error":{"type":
  "<error_type>","message":"..."}}` — verbatim from the binary's
  invalid-request regex: `(?:\{"type":"error","error":\{"type":
  "invalid_request_error","message":")?`.
- [VERIFIED] Error-type propagation, verbatim @internal doc: "The
  error.type of the response body for this API error, such as
  rate_limit_error, overloaded_error or invalid_request_error, copied
  through when it is an identifier (^[a-z][a-z0-9_]{0,63}$) and dropped
  otherwise. Where it is present, a host can read the class here and need
  not work it out from error, api_error_status or the message text. The
  value is what the body says, and Claude Code does not check it. A
  gateway or a third-party provider can use other values (see
  api_error_origin). A first-party 503 with x-should-retry: false says
  overloaded_error though the server said not to retry, so the value
  alone does not say that a retry can help. Claude Code writes some
  bodies itself: a hook's plain refusal (hook_denied) has the type
  permission_error, and claude-code-server's own answers to a request
  that it must not or cannot send have the type api_error,
  invalid_request_error, permission_error or authentication_error. When
  retries of a 529 run out, it is the type of the last response."
- [VERIFIED] Error types seen: `invalid_request_error`,
  `authentication_error`, `permission_error`, `not_found_error`,
  `rate_limit_error`, `api_error`, `overloaded_error`, `timeout_error`.
  Client error classes: `APIConnectionError`,
  `APIConnectionTimeoutError`, `RateLimitError`, `InternalServerError`,
  `BadRequestError`, `AuthenticationError`, `PermissionDeniedError`,
  `NotFoundError`, `ConflictError`, `UnprocessableEntityError`,
  `APIUserAbortError`.
- [VERIFIED] Retry rule, verbatim code from the binary:
  ```
  const status = e?.status ?? e?.response?.status;
  const type = e?.type ?? e?.error?.error?.type ?? e?.error?.type;
  const transient = status === 429 || status === 529 || (status >= 500 && status < 600)
    || ['rate_limit_error', 'overloaded_error', 'api_error', 'timeout_error'].includes(type);
  if (!transient || attempt >= tries - 1) throw e;
  const delay = Math.min(60_000, 1000 * 2 ** attempt) * (0.5 + Math.random());
  ```
  Backoff: min(60s, 1s·2^attempt)·(0.5+random). Never start a retry that
  would outlive the call's wall-clock deadline.
- [VERIFIED] 529 (overloaded) handling: `tengu_api_custom_529_overloaded_error`,
  `initialConsecutive529Errors`, `consecutive529Errors`,
  `givesUpOnOverload`, `overloadWaits`, `capacityWait`, `reconnectsLeft`,
  `allowsApiAttempts`, `api_request_retry_deadline`. 529 is treated as
  transient and retried; a first-party 503 with `x-should-retry: false`
  is reported as `overloaded_error` but must not be retried.
- [VERIFIED] 413 (too large): `input length and `max_tokens` exceed
  context limit: (\d+) \+ (\d+) > (\d+)`; "too many total text bytes:
  \d+ > \d+"; `[data-flow] a request body was too large (HTTP 413) with
  the data_flow field; retrying without it`.
- [VERIFIED] 404 model fallback: `tengu_api_model_not_found_fallback_triggered`.

## 12. Prompt caching and context management

- [VERIFIED] `cache_control: {type: "ephemeral"}` on system text blocks
  (last block) and on tool definitions / message blocks; TTL `"1h"`:
  "For 1-hour TTL: `cache_control: { type: \"ephemeral\", ttl: \"1h\" }`.
  There's also a top-level `cache_control:` on `messages.create` that
  auto-places on the last cacheable block." Verify hits via
  `message.usage.cache_creation_input_tokens` /
  `message.usage.cache_read_input_tokens`.
- [VERIFIED] Cache TTLs: 5-minute default and 1-hour
  (`cacheTtl1h`, `promptCacheTtl`, `subagentPromptCacheTtl`,
  `agentCacheTtlOverride`, `promptCache1hAllowlist`,
  `promptCacheRequested`, `midConvCachePromotionRejected`).
- [VERIFIED] Context management: `context_management` request field with
  edits; the edit type seen is `clear_tool_uses_20250919`
  ("^\S{1,128} does not support the \W?clear_tool_uses_20250919\W?
  context management strategy"). Per-model support is latched:
  "[tool-result-clearing] The API does not support
  clear_tool_uses_20250919 on [model]. This session stops sending it to
  that model until the process ends, so old tool results stay in the
  prompt." `compactBeforeNextTurn()` cannot be used while
  `context_management` has a compaction edit: "the API doesn't accept a
  compaction block together with one. Remove the edit first."
- [VERIFIED] Compaction: `compaction_delta` streaming event,
  `x-cc-compaction-request` header, `compaction` client operation.
  Compaction payload fields are [UNVERIFIED].

## 13. Betas sent

- [VERIFIED] The client sends an `anthropic-beta` header; the server
  rejects unknown betas and the client retries without them. Retry
  latches seen verbatim: `retry:context-1m-beta`, `retry:thinking-binding-controls`,
  `retry:thinking-token-count-beta`, `retry:structured-outputs-unsupported`,
  `retry:thinking-display-highlights`, `retry:data-flow-strip`,
  `retry:tool-provenance-server-url`, `[betas] an HTTP 400 ; resending
  once without it`, `both said "invalid beta flag"`,
  `anthropic-beta ignored: experimental betas are disabled by your
  organization`.
- [VERIFIED] Beta names present in the binary (each is a flag the client
  can send; which are sent on any given request depends on model and
  settings — [UNVERIFIED] per-request):
  `context-1m-2025-08-07`, `thinking-binding-controls-2026-08-01`,
  `thinking-token-count-2026-05-13`, `thinking-display-updates-2026-08-18`,
  `structured-outputs-2025-12-15`, `task-budgets-2026-03-13`,
  `output-300k-2026-03-24`, `mcp-servers-2025-12-04`,
  `message-batches-2024-09-24`, `token-counting-2024-11-01`,
  `files-api-2025-04-14`, `web-search-2025-03-05`,
  `tool-search-tool-2025-10-19`, `agent-memory-2026-07-22`,
  `auto-mode-classifier-2026-07-16`,
  `dangerous-tool-use-classifier-tool-calls-2026-11-23`,
  `redact-thinking-2026-02-12`, `prompt-caching-scope-2026-01-05`,
  `server-side-fallback-2026-07-01`, `server-side-fallback-2026-06-01`,
  `mcp-tunnels-2026-06-22`, `user-profiles-2026-08-18`,
  `workflow-size-prompting-ambientresumption-2026-10-08`.
- [VERIFIED] `includeFirstPartyBetas` — the client can include
  first-party betas in the header.
- [VERIFIED] `output-300k-2026-03-24` raises the `max_tokens` cap to
  300,000 for batches on supported models (verbatim SDK doc).

## 14. Client extensions on the wire

- [VERIFIED] `thinking.display` echo on `message_start`, thinking
  `content_block_start`, and `thinking_delta` (§7).
- [VERIFIED] `compaction_delta` event type (§6).
- [VERIFIED] `x-cc-*` headers: `x-claude-code-upload-ahead`,
  `x-claude-code-context-compacted`, `x-claude-code-prev-tool-durations`,
  `x-cc-compaction-request`, `x-claude-code-route-final-answer`,
  `x-claude-code-compaction`; also `x-claude-remote-session-id`,
  `x-claude-remote-container-id`.
- [VERIFIED] Safeguards: `safeguards` field in the request,
  `safeguard_results` in the response (server-side classifier review);
  proxy must pass both unchanged (§1). Classifier latches:
  `tengu_server_classifier_no_result_latched`,
  `setServerCheckDeclined`, `markThirdPartyServerClassifierRefused`,
  `tengu_tool_use_granted_in_config`,
  `tengu_tool_use_granted_by_classifier`.
- [VERIFIED] Request identity: `mint_model`, `mint_request_id`,
  `client_request_id`, `originating_request_id`, `roundStartedAtMs`,
  `latencyMs`, `fallbackStamp` (category / trigger / from-model),
  `requestDigest` (request replay records; `writeRequestReplayRecords`,
  `replayTargetFile`).
- [VERIFIED] Model fallback: `fallbackStamp`, `mint_model`,
  `refusal_fallback`, `model_refusal_fallback`,
  `tengu_api_model_not_found_fallback_triggered`,
  `tengu_fallback_credit_strip_as_mint_model`,
  `CLAUDE_CODE_REFUSAL_FALLBACK_CATCH_ALL`.

## 15. Unsettled — exact greps that failed

- `grep -c "standard_only"` → 0. The `service_tier` value
  `standard_only` does not appear; only `standard or fast` (and adjacent
  `standard, priority or batch`, unattributed).
- `grep -o '"server_tool_use"'` → 0; `"mcp_tool_use"` → 0;
  `"web_search_tool_result"` → 0; `"web_fetch_tool_result"` → 0;
  `"redacted_thinking"` (quoted) → 0. These block types exist as
  unquoted JS keys / SDK type names, not as quoted JSON in the binary.
- `grep -c "stop_sequences"` → 1 (internal identifier only). No wire
  evidence for the request field.
- `grep -c "top_p"` → 14, `top_k` → 1: names present, no clean
  request-builder evidence.
- No Claude Code default `max_tokens` value found in strings.
- No exact timeout durations found (numeric constants, not strings).
- No `compaction_delta` payload fields found.
- No `mcp_servers` request object shape found.
- No `fallbacks` array element shape found.
- `nm` on the binary yields runtime symbols only; no application-level
  symbols exist to disassemble, so `objdump` adds nothing beyond the
  strings for the JS client logic.

## 16. What this means for an emulator

- [VERIFIED] A server answering `POST /v1/messages` must: accept the
  headers in §1, parse the request in §2–§3, stream the six events in §5
  in order with the delta types in §6, emit `usage` on `message_start`
  and `message_delta`, return `stop_reason` from the §4 enum, and answer
  errors in the §11 body shape. The client validates the stream strictly
  (§5 validation errors) and falls back to a non-streaming request if
  `message_start` never arrives.
- [VERIFIED] The client checks auth before sending anything (live:
  `{"api_error":"no_credential","result":"Not logged in · Please run
  /login"}` — parent lane's receipt). No key, no token, no request.
- [VERIFIED] Thinking blocks the client replays must carry their
  `signature` verbatim, and thinking/redacted_thinking blocks must not be
  modified, or the server (or a validating client) rejects them.
