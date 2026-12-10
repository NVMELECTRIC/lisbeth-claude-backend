# Claude Code 2.1.341 — sessions and telemetry

Lane 5 of 7. Sole writer of this file. Sources: binary
`/usr/lib/node_modules/@anthropic-ai/claude-code/bin/claude.exe` (ELF 64-bit,
300,528,488 bytes, not stripped), `/tmp/claude-strings.txt` (2,035,971
lines), `/tmp/claude-nm.txt` and `/tmp/claude-nm-dynamic.txt` (1,257 lines
each).

## Method note — VERIFIED

- `nm` on the binary returns only Node/V8/libuv runtime symbols (725 `T`,
  513 `U`). `grep -i "session|telemetry|event" /tmp/claude-nm.txt`
  returns only libuv event-loop symbols (`uv_fs_event_init`,
  `napi_get_uv_event_loop`, `node::GetCurrentEventLoop`). There are zero
  application symbols: the app is embedded JS in a Node single-executable
  binary. `objdump` on application functions is therefore not possible;
  strings plus live behaviour are the evidence.
- Earlier-pass endpoint counts (from `/v1/` grep): `/v1/code` 13,
  `/v1/models` 7, `/v1/messages/batches` 5, `/v1/sessions` 4,
  `/v1/messages` 4, `/v1/mcp_servers` 4, `/v1/code/sessions` 3,
  `/v1/messages/count_tokens` 2, `/v1/environments/bridge` 2,
  `/v1/code/sessions/watch` 2, `/v1/catalog` 1, `/v1/vaults` 1,
  `/v1/user_profiles` 1, `/v1/tunnels` 1.
- Live `--output-format json` result fields (observed this session, not
  from strings): `session_id`, `uuid`, `usage`, `modelUsage`,
  `subagent_stats`, `safety_stops`, `permission_denials`,
  `terminal_reason`, `api_error`, `duration_ms`.

## 1. Sessions — `/v1/sessions` is retired — VERIFIED

- The binary contains, verbatim: `[bridge] Session creation: /v1/sessions
  is retired, repeating on /v1/` and `[bridge:peers] /v1/sessions is
  retired, repeating on /v1/` and `the repeat on POST /v1/sessions
  answered repeat_unanswered`. The client knows `POST /v1/sessions` is
  retired and retries session creation on a newer `/v1/` path. — VERIFIED
- The replacement path itself is not recoverable from strings (the string
  is truncated at `/v1/` in every occurrence). — UNVERIFIED (grep
  `"/v1/sessions is retired"` returns 3 lines, all truncated at `/v1/`).
- Compat path: `/v1/sessions/pinned_owner`, with adjacent string `v1 compat
  path needs an org UUID` and `stopped for an organization sign-in`. The
  pinned-owner compat path requires an organization UUID. — VERIFIED
- Beta form: `/v1/sessions?beta=true`. — VERIFIED
- Self-hosted session service: the binary holds `https://claude-sessions.example.com`
  as the example/self-host host, with adjacent strings `sion host (beta)`,
  `selfHostedToken`, `Self-hosted bearer` (token name only; no value in
  the binary). Env: `CLAUDE_CODE_SENDS_VIA_SESSION_SERVICE`,
  `sendsViaSessionService`, `selfHostedRunnerChild`, `childSessionsOffered`,
  `hostAssignedGroup`, `claudecode/sessionId`. Sessions can be served by a
  self-hosted runner instead of Anthropic's session service. — VERIFIED
- Session identity fields in strings: `session_id`, `session_uuid`,
  `session_age_ms`, `session_age_sec`, `session_agent_ids`,
  `session_alias`, `session_allow_rules`, `session_api_duration`,
  `session_archived`, `session_attrs`, `session_activity_at_shutdown`,
  `sessionFolderConfig`, `session_model_family`,
  `sessionCreatedAt` (`CLAUDE_CODE_SESSION_CREATED_AT_MS`),
  `CLAUDE_CODE_SESSION_NAME`, `CLAUDE_CODE_SESSION_OWNER`,
  `CLAUDE_CODE_SESSION_ORIGIN`, `CLAUDE_CODE_HOST_SESSION_ID`,
  `CLAUDE_CODE_LAUNCHED_BY_SESSION_IDS`,
  `CLAUDE_CODE_RESUME_FROM_SESSION`, `CLAUDE_CODE_SESSION_BEGAN_AS_COPY`,
  `CLAUDE_CODE_RESUME_CACHE_WARM`, `CLAUDE_CODE_SESSION_LOG`,
  `CLAUDE_CODE_EMIT_SESSION_STATE_EVENTS`,
  `CLAUDE_CODE_SESSIONEND_HOOKS_TIMEOUT_MS`. — VERIFIED
- HTTP methods and request/response payload schemas for the session
  endpoints are not visible in strings. — UNVERIFIED (grep
  `"/v1/sessions"` yields 4 path occurrences and no method or schema
  strings).

## 2. Code sessions and the bridge — VERIFIED

- `POST /v1/code/sessions/{id}/tool_hosts/refuse`, verbatim log line in
  the binary: `[bridge:api] POST /v1/code/sessions//tool_hosts/refuse
  workId=` with `RefuseToolHost` as the operation name. Refusing a tool
  host for a code session, keyed by `workId`. — VERIFIED
- `/v1/code/sessions/watch?session=` — watch/poll endpoint taking a
  `session` query parameter. — VERIFIED
- `/v1/code/sessions/{uuid}` followed by `wss` — code sessions are
  addressable over WebSocket. — VERIFIED
- Bridge hosts: `wss://bridge.claudeusercontent.com` and
  `wss://bridge-staging.claudeusercontent.com`. Session ingress paths:
  `/v2/session_ingress/mcp/ws`, `/v2/session_ingress/shttp/mcp`,
  `/v1/code/mcp/hearthbot`, `/v1/code/local/memory/local/notes/status`.
  MCP is carried over the bridge WebSocket. — VERIFIED
- Remote session credential files on the machine:
  `/home/claude/.claude/remote/.session_ingress_token`,
  `/home/claude/.claude/remote/.api_key`; adjacent string
  `missing_session_ingress_token`. — VERIFIED
- Bridge env vars: `CLAUDE_BRIDGE_BASE_URL`, `CLAUDE_BRIDGE_OAUTH_TOKEN`,
  `CLAUDE_BRIDGE_SESSION_ID`, `CLAUDE_BRIDGE_SESSION_INGRESS_URL`,
  `CLAUDE_BRIDGE_REATTACH_GROUPING`, `CLAUDE_BRIDGE_REATTACH_NO_BACKFILL`,
  `CLAUDE_BRIDGE_REATTACH_OUTBOUND_ONLY`,
  `CLAUDE_BRIDGE_REATTACH_OWNER_ACCT`, `CLAUDE_BRIDGE_REATTACH_OWNER_ORG`,
  `CLAUDE_BRIDGE_REATTACH_SEQ`, `CLAUDE_BRIDGE_REATTACH_SESSION`,
  `CLAUDE_BRIDGE_CHILD_ARTIFACT`, `CLAUDE_BRIDGE_CHILD_AUTO_DEFAULT`,
  `CLAUDE_BRIDGE_CHILD_MACHINE_SETTINGS`,
  `CLAUDE_BRIDGE_CHILD_PROJECTS_ENTRYPOINT`,
  `CLAUDE_BRIDGE_CHILD_START_DIR`, `CLAUDE_BRIDGE_SETTINGS_BINDING`,
  `CLAUDE_BRIDGE_SOURCE_DIR`, `CLAUDE_BRIDGE_PROMPT_SHA256`,
  `CLAUDE_BRIDGE_OWNER_ACCOUNT_UUID`, `CLAUDE_BRIDGE_OWNER_ORG_UUID`.
  Also `bridge_session_patch_request_failed`, `[remote-bridge] Archive`,
  `bridge_projects_reply_gate`. — VERIFIED
- Runner env vars: `CLAUDE_RUNNER_SESSION_UUID`,
  `CLAUDE_RUNNER_START_FOLDER`, `CLAUDE_RUNNER_ACTIVITY_FD`,
  `CLAUDE_RUNNER_ALIVE_EVERY_MS`, `CLAUDE_RUNNER_FORWARDER_ORIGIN`,
  `CLAUDE_RUNNER_UPDATE_BIN`, `CLAUDE_RUNNER_DENY_READ_FILE`,
  `CLAUDE_CODE_RUNNER_FORWARDER_ORIGIN`,
  `CLAUDE_RUNNER_DISABLE_START_HEARTBEATS`. — VERIFIED

## 3. MCP servers — `/v1/mcp_servers` — VERIFIED

- The client fetches `GET /v1/mcp_servers?limit=1000` (verbatim:
  `[claudeai-mcp] Fetch failed (/v1/mcp_servers?limit=1000`) and
  `/v1/mcp_servers?limit=1000&include_additional_installs=true`.
  Failure mode string: `fetch_failed_http_/v1/mcp_servers`. — VERIFIED
- Semantics (verbatim): `connectors the user added in claude.ai and
  listTools() / /v1/mcp_servers: declare that exact name as server`.
  The endpoint is the claude.ai connector registry: servers the user added
  in claude.ai are fetched and exposed as MCP servers. — VERIFIED
- MCP proxy host: `https://mcp-proxy.anthropic.com`. — VERIFIED
- Env: `ENABLE_CLAUDEAI_MCP_SERVERS`, `CLAUDE_CODE_MCP_*` family
  (allowlist, discovery cache, connection batching, timeouts). — VERIFIED
- Tunnels: `/v1/tunnels?beta=true`, `/v1/tunnels//redact?beta=true`
  (a redact path under tunnels), beta tag `mcp-tunnels-2026-06-22`,
  event names `tengu_agent_proxy_open_tunnels`,
  `tengu_agent_proxy_pool...`. Payload schema not in strings. — VERIFIED
  (paths); payload UNVERIFIED.

## 4. Model catalog — signed document — VERIFIED

- The client reads a published model catalog at
  `https://downloads.claude.ai/model-catalog/v1/catalog.json` plus
  `https://downloads.claude.ai/model-catalog/v1/schema.json`, or a mirror
  of it (`//mirror.example.com/model-catalog/v1/catalog.json` as the
  mirror placeholder). Verbatim: `internal URL of the published
  model-catalog document Claude Code reads for sessions the model-selector`
  and `document Anthropic publishes at
  https://downloads.claude.ai/model-catalog/v1/catalog.json, or a mirror of
  it. Defaults to that hosted`. — VERIFIED
- The catalog is signature-verified: strings
  `managed-model-catalog-public-key`, `claude-code-release-signing-key`,
  `claude-code-model-`, `publishedCatalog`, and a schema rule
  `model-catalog.json: latest_per_family must name a models[] entry that
  has...` (truncated). Managed catalog sources from a non-admin policy
  origin are ignored (`ignoring managed model-catalog source settings from
  a non-admin policy origin`). — VERIFIED
- Related: `CATALOG_MODEL_IDSTelemetrySafeError`, `allow_model_catalog`,
  `model_resolve`, `init_network`. — VERIFIED

## 5. Vaults, user profiles, environments — thin — VERIFIED (presence only)

- `/v1/vaults?beta=true` — one occurrence; no payload, method, or field
  strings. — VERIFIED (path exists); everything else UNVERIFIED (grep
  `"/v1/vaults"` yields 1 path occurrence).
- `/v1/user_profiles?beta=true` — one occurrence; beta tag
  `user-profiles-2026-08-18`; field `user_profile_id`; a path fragment
  `/v1/user_profiles/ISBLANK` (appears in a validation-regex context, not
  a live path). No payload schema. — VERIFIED (path, tag, field);
  payload UNVERIFIED.
- `/v1/environments/bridge`, `/v1/environments/bridge/`,
  `/v1/environments/bridge/s...` (truncated), `/v1/environments?beta=true`.
  No payload or method strings. — VERIFIED (paths); rest UNVERIFIED.
- `/v1/organizations/*` admin surface (all `?beta=true`): `api_keys`,
  `compliance_settings`, `external_keys`, `federation_issuers`,
  `federation_rules`, `invites`, `me`, `rate_limits`, `service_accounts`,
  `users`, `workspaces`. Paths only; no payloads. — VERIFIED (paths);
  payloads UNVERIFIED.
- Other beta platform paths (`?beta=true`): `/v1/agents`,
  `/v1/deployment_runs`, `/v1/deployments`, `/v1/dreams`, `/v1/files`,
  `/v1/memory_stores`, `/v1/skills`, `/v1/messages`,
  `/v1/messages/count_tokens`, `/v1/messages/batches`, `/v1/models`,
  `/v1/complete`, `/v1/filestore/fs/readFileMetadata`,
  `/v1/privacy-consents/checkup`. Paths only. — VERIFIED (paths);
  payloads UNVERIFIED.

## 6. RPC services — `claudeai-rpc` — VERIFIED

Connect/gRPC-style RPCs on `api.anthropic.com` under `/claudeai-rpc/`:

- `anthropic.claudeai.buddy.v1.BuddyService/React`
  (`https://api.anthropic.com/claudeai-rpc/anthropic.claudeai.buddy.v1.BuddyService/React`)
- `anthropic.claudeai.firstweek.v1.FirstWeekService`
- `anthropic.claudeai_content.v1.ProjectTagsService`
- `anthropic.loupe.api.v1alpha.OrgSurveyService`

Request/response schemas for these RPCs are not in strings. — VERIFIED
(paths); schemas UNVERIFIED.

## 7. Telemetry — OpenTelemetry and Datadog — VERIFIED

- OpenTelemetry is the telemetry stack: strings `OpenTelemetry`,
  `OpenTelemetry.Context.Propagation`, `OpenTelemetry.Trace`, `.telemetry`,
  `.openTelemetry`, `.telemetry.log`, `.telemetry.mark`,
  `.telemetry.usageMetrics`. — VERIFIED
- OTEL env vars (full list in the binary): `ANT_OTEL_EXPORTER_OTLP_ENDPOINT`,
  `ANT_OTEL_EXPORTER_OTLP_HEADERS`, `ANT_OTEL_EXPORTER_OTLP_PROTOCOL`,
  `ANT_OTEL_EXPORTER_OTLP_METRICS_TEMPORALITY_PREFERENCE`,
  `ANT_OTEL_LOGS_EXPORTER`, `ANT_OTEL_METRICS_EXPORTER`,
  `ANT_OTEL_RESOURCE_ATTRIBUTES`, `ANT_OTEL_TRACES_EXPORTER`,
  `ANT_CLAUDE_CODE_METRICS_ENDPOINT`, `BETA_TRACING_ENDPOINT`,
  `OTEL_EXPORTER_OTLP_ENDPOINT`, `OTEL_EXPORTER_OTLP_HEADERS`,
  `OTEL_EXPORTER_OTLP_PROTOCOL`, `OTEL_EXPORTER_OTLP_TIMEOUT`,
  `OTEL_EXPORTER_OTLP_TRACES_ENDPOINT`,
  `OTEL_EXPORTER_OTLP_TRACES_HEADERS`,
  `OTEL_EXPORTER_OTLP_TRACES_PROTOCOL`,
  `OTEL_EXPORTER_OTLP_TRACES_TIMEOUT`,
  `OTEL_EXPORTER_OTLP_METRICS_ENDPOINT`,
  `OTEL_EXPORTER_OTLP_METRICS_HEADERS`,
  `OTEL_EXPORTER_OTLP_METRICS_PROTOCOL`,
  `OTEL_EXPORTER_OTLP_METRICS_TIMEOUT`,
  `OTEL_EXPORTER_OTLP_LOGS_ENDPOINT`, `OTEL_EXPORTER_OTLP_LOGS_HEADERS`,
  `OTEL_EXPORTER_OTLP_LOGS_PROTOCOL`, `OTEL_EXPORTER_OTLP_LOGS_TIMEOUT`,
  `OTEL_METRIC_EXPORT_INTERVAL`, `OTEL_TRACES_EXPORT_INTERVAL`,
  `OTEL_LOGS_EXPORT_INTERVAL`, `OTEL_LOGRECORD_ATTRIBUTE_VALUE_LENGTH_LIMIT`,
  `OTEL_ATTRIBUTE_VALUE_LENGTH_LIMIT`,
  `OTEL_SPAN_ATTRIBUTE_VALUE_LENGTH_LIMIT`,
  `OTEL_RESOURCE_INCLUDE_HOST`, `CLAUDE_CODE_OTEL_CONTENT_MAX_LENGTH`,
  `CLAUDE_CODE_OTEL_DIAG_STDERR`, `CLAUDE_CODE_OTEL_FLUSH_TIMEOUT_MS`,
  `CLAUDE_CODE_OTEL_HEADERS_HELPER_DEBOUNCE_MS`,
  `CLAUDE_CODE_OTEL_SHUTDOWN_TIMEOUT_MS`,
  `CLAUDE_CODE_OTEL_FLUSH_TIMEOUT_MS`. — VERIFIED
- Privacy-sensitive OTEL log toggles: `OTEL_LOG_USER_PROMPTS`,
  `OTEL_LOG_TOOL_CONTENT`, `OTEL_LOG_TOOL_DETAILS`, `OTEL_LOG_RAW_API_BODIES`,
  `OTEL_LOG_ASSISTANT_RESPONSES`, `OTEL_LOG_MANAGED_SETTINGS`. These
  default off unless explicitly enabled. — VERIFIED (names exist; default
  values UNVERIFIED).
- Telemetry kill switches: `CLAUDE_CODE_ENABLE_TELEMETRY`,
  `DISABLE_TELEMETRY`, `CLAUDE_CODE_GB_DISK_CACHE_WHEN_TELEMETRY_OFF`
  (GrowthBook flags fall back to disk cache when telemetry is off),
  `ENABLE_ENHANCED_TELEMETRY_BETA`, `ENABLE_BETA_TRACING_DETAILED`,
  `CLAUDE_CODE_ENABLE_FEEDBACK_SURVEY_FOR_OTEL`. — VERIFIED
- Datadog error tracking and log intake (US5): verbatim hosts
  `https://browser-intake-us5-datadoghq.com/api/v2/logs` and
  `https://http-intake.logs.us5.datadoghq.com/api/v2/logs`, identifier
  `claude-code-error-tracking`, env `CLAUDE_CODE_BYOC_ENABLE_DATADOG`,
  `CLAUDE_CODE_DATADOG_FLUSH_INTERVAL_MS`,
  `CLAUDE_CODE_DD_ERROR_TRACKING_FLUSH_INTERVAL_MS`,
  `errorTrackingIdentifierProbeClaudeError`. — VERIFIED
- OTEL endpoint placeholders: `https://otel.example.com` and
  `https://telemetry.googleapis.com` appear as example/Google endpoints,
  not as confirmed production defaults. — VERIFIED (strings present);
  production default endpoint UNVERIFIED.
- `emitSadTelemetry` — a function name in the binary (telemetry emitted
  on sad/error paths). `TelemetrySafeError` — an error type safe for
  telemetry. — VERIFIED
- Internal event pipeline: `queueInternalEvents`, `markInternalEvent`,
  `markInternalEventPostWatch`, `writeInternalEvent`, `recordHashes`,
  and `unsent_internal_events_at_close` (1 occurrence): internal events
  are queued and any unsent remainder is reported at close. — VERIFIED
- Internal event namespace `tengu_<snake_case>`: `grep -o
  "tengu_[a-z_0-9]*" | sort -u | wc -l` returns 3,412 raw matches, but
  many are concatenated with adjacent strings (e.g.
  `tengu_1m_credits_clamp_activatedgateway_token`), so the true
  event-name inventory is smaller and not exactly enumerable from
  strings alone. Representative verified names:
  `tengu_started`, `tengu_model_fallback_triggered`,
  `tengu_agent_tool_completed`, `tengu_agent_stop_hook_success`,
  `tengu_agent_stop_hook_error`, `tengu_streaming_error_event_retry`,
  `tengu_bg_agent_terminal`, `tengu_daemon_startup_crash`,
  `tengu_compact_failed`, `tengu_oauth_error`,
  `tengu_mcp_server_connection_failed`, `tengu_turn_handoff_carried_writes`,
  `tengu_transcript_write_failed`, `tengu_auto_mode_denial_limit_exceeded`,
  `tengu_remote_tool_targets`, `tengu_artifact_tool_recovered`,
  `tengu_bridge_token_absence_classified`. Codename-style names also
  exist (`tengu_abstract_lake`, `tengu_abundant_clock`) — their meaning
  is not in strings. — VERIFIED (sample); exact inventory UNVERIFIED.
- Feedback: `CLAUDE_CODE_SEND_FEEDBACK`, `SEND_FEEDBACK`,
  `FEEDBACK_SURVEY`, `feedback-bundles` (adjacent to `statsig` in one
  string). Submission endpoint not in strings. — VERIFIED (names);
  endpoint UNVERIFIED.

## 8. Usage and quota reporting — VERIFIED

- `usageReport` appears adjacent to `parentToolUseID`, `errorStatus`,
  `api_error_type` in the binary — usage is reported per tool use with
  error classification. — VERIFIED
- Rate-limit / quota headers the client reads:
  `anthropic-ratelimit-requests-remaining`,
  `anthropic-ratelimit-tokens-reset`, and the unified family
  `anthropic-ratelimit-unified-status`, `-reset`, `-overage-status`,
  `-overage-utilization`, `-overage-period`, `-overage-reset`,
  `-overage-in-use`, `-overage-scope`, `-overage-disabled-reason`,
  `-overage-representative-claim`, `-overage-daily-cap-paused`,
  `-overage-surpassed-threshold`, `-grace-status`, `-fallback`,
  `-upgrade-paths`. — VERIFIED
- Client-side quota logic (function names): `extractQuotaStatusFromHeaders`,
  `extractGraceStatusFromHeaders`, `overageStatus`, `weekly_resets_at`,
  `five_hour`, `rateLimitGracePaidBy`, `applyWindowReadings`,
  `recordSeenWindows`, `deriveTrackedLimits`, `currentWindows`,
  `emitStatusChange`, `canUserPurchaseCredits`, `memberSpendLimit`,
  `dailyCapPaused`, `hasChargeableSavedPaymentMethod`,
  `rateLimitGraceActive`, `overageInUse`, `unifiedRateLimitFallbackAvailable`.
  — VERIFIED
- Env: `CLAUDE_CODE_USAGE_HOURLY`. — VERIFIED

## 9. Feature flags — GrowthBook is live, Statsig is marginal — VERIFIED

- GrowthBook: 49 matches for `growthbook` (case-insensitive). Strings:
  `GrowthBook`, `CloudGrowthBook`, `CoasterGrowthBook`,
  `GrowthBook-driven`, `growthbook_init_ms`, `growthBookVersion`,
  `DISABLE_GROWTHBOOK`, `CLAUDE_CODE_GROWTHBOOK_KICK_FROM_INIT`,
  `CLAUDE_CODE_GROWTHBOOK_KICK_ON_WARM_CACHE`,
  `CLAUDE_CODE_FEATURE_FLAGS_KICK_FROM_INIT`,
  `CLAUDE_CODE_FEATURE_FLAGS_KICK_ON_WARM_CACHE`,
  `CLAUDE_CODE_PROJECTS_FEATURE_FLAGS`, `fetchRemoteEvalCall`,
  `listedFlagsSource`, `refreshListedFlags`, `pinnedFeatureValues`,
  `sdkCachePartition`, `profileFlagHost`, `ccrFlagSurface`,
  `before_held_growthbook_init`, `getClientCapabilities`,
  `createClientFaultRunner`. GrowthBook is the live flag system: remote
  evaluation call, cached flags, disk cache when telemetry is off, kick
  on init and on warm cache. — VERIFIED
- Flag-gated behaviours visible as strings (sample):
  `maxSubagentSpawnDepthFromGrowthBook`, `autoModeContextEnabled`,
  `serverClassifierShadowEnabled`, `threadsOffFirstParty`,
  `tetherLiveGate`, `replGateOn`, `forkSubagentEnabledSource`,
  `coordinatorReadOnlyBashEnabled`, `thirdPartyServerClassifierEnabled`,
  `userDelegatedCheckModelsNotServed`, `promptAblation`. — VERIFIED
- Statsig: 2 matches only, both in one concatenated string:
  `...local-settingsfeedback-bundlesstatsigagent-memory-project...`.
  Statsig is present in the binary but marginal; GrowthBook is the flag
  system. Any claim that Statsig drives flags would be UNVERIFIED.
  — VERIFIED (2 occurrences); role UNVERIFIED.

## 10. Custom request headers — VERIFIED

Headers the client sends on API traffic (from strings; concatenation
artifacts like `x-claude-code-agent-idsilent` are two adjacent strings,
counted once):

- `x-claude-code-agent-id`, `x-claude-code-agent-type`,
  `x-claude-code-auxiliary-type`, `x-claude-code-hook-deny`,
  `x-claude-code-managed-settings-checksum`,
  `x-claude-code-memory-asked-from`, `x-claude-code-memory-binding`,
  `x-claude-code-parent-agent-id`, `x-claude-code-prompt-id`,
  `x-claude-code-request-class`, `x-claude-code-route-final-answer`,
  `x-claude-code-signature`, `x-claude-code-tunnel-credential-epoch`,
  `x-claude-code-upload-ahead`, `x-claude-code-upload-lane`,
  `x-claude-code-context-compacted`,
  `x-claude-code-prev-tool-durations`
- `x-cc-compaction-request`, `x-cc-context-compacted`,
  `x-cc-fallback-from-model`, `x-cc-fallback-latched-by`,
  `x-cc-fallback-category`, `x-cc-fallback-trigger`,
  `x-cc-gateway-accept-encoding`, `x-cc-gateway-version`,
  `x-cc-internal-tool-provenance-server-url`,
  `x-cc-original-request-id`, `x-cc-retry-after-too-long`,
  `x-cc-thread-turn`, `x-cc-atis-current`,
  `x-cc-internal-mid-conv-cache-promotion-ok`
- Codename-style headers also present (`x-claude-code-sandy-plover`,
  `x-claude-code-wiggly-dove`, `x-cc-tender-quilt`); purpose not in
  strings. — VERIFIED (names); purposes UNVERIFIED.

## 11. What the binary does not settle — UNVERIFIED

- HTTP methods and request/response payload schemas for every endpoint in
  sections 1, 3, 5, and 6. Grep `"/v1/sessions"`, `"/v1/vaults"`,
  `"/v1/user_profiles"`, `"/v1/environments/bridge"`,
  `"/v1/mcp_servers"` each yield path occurrences only, no method or
  schema strings.
- The replacement path for retired `POST /v1/sessions` (strings truncate
  at `/v1/`). Grep `"/v1/sessions is retired"` — 3 lines, all truncated.
- Whether the retired-sessions retry actually fires live (auth fails
  first on this VM; live `claude -p` returns `no_credential` before any
  request).
- The production OTEL endpoint default (`https://otel.example.com` is a
  placeholder; `https://telemetry.googleapis.com` is present but its role
  as the default is not established by strings).
- The exact `tengu_*` event inventory (3,412 raw matches, concatenation
  artifacts).
- Statsig's role, if any, beyond the 2 occurrences.
- Purposes of the codename-style `tengu_*` names and `x-*-sandy-plover` /
  `x-*-wiggly-dove` / `x-cc-tender-quilt` headers.

## 12. Verdict for the emulator question (this lane's angle)

- Session traffic is not one endpoint: it is the retired `/v1/sessions`
  plus a compat path, `/v1/code/sessions` (watch + tool-host refuse +
  WebSocket), the bridge WebSocket (`wss://bridge.claudeusercontent.com`,
  `/v2/session_ingress/mcp/ws`), a self-hosted session-service option,
  and the beta platform surface (`/v1/organizations/*`,
  `/v1/deployments`, `/v1/dreams`, `/v1/memory_stores`, `/v1/agents`,
  `/v1/skills`, `/v1/files`, `/v1/filestore/*`, `/v1/complete`,
  `/v1/privacy-consents/checkup`). An emulator would have to serve all
  of it, with the right retry behaviour for retired endpoints. — VERIFIED
  (paths); servability is a conclusion, not a binary claim.
- Telemetry has two live sinks (OTEL exporter + Datadog US5 intake) plus
  a queued internal-event pipeline flushed at close. An emulator that
  drops telemetry changes observable behaviour (GrowthBook falls back to
  disk cache when telemetry is off — `CLAUDE_CODE_GB_DISK_CACHE_WHEN_TELEMETRY_OFF`).
  — VERIFIED
- The model catalog is signature-verified against Anthropic's release
  signing key. A local catalog mirror would need a valid signature or the
  client rejects it. — VERIFIED (key strings present); rejection
  behaviour UNVERIFIED (not observed live).
