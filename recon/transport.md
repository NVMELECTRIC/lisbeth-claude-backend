# Transport — how Claude Code 2.1.341 moves bytes to and from Anthropic

Lane 2 of 7 (transport). Sole writer of this file. Sources: the binary
`/usr/lib/node_modules/@anthropic-ai/claude-code/bin/claude.exe` (ELF 64-bit,
300,528,488 bytes, not stripped), `/tmp/claude-strings.txt` (2,035,971
lines), `/tmp/claude-nm.txt` and `/tmp/claude-nm-dynamic.txt` (1,257 lines
each). Every claim is tagged VERIFIED (seen in the binary) or UNVERIFIED
(inferred, or from named docs). Credential names only, never values.

## 0. Which layer each finding comes from

- VERIFIED: The app logic lives mostly in embedded JS strings (long
  concatenated blobs in `.rodata`). The transport lives in native code
  statically linked into the binary. `ldd` shows only glibc libraries
  (`libc.so.6`, `libm.so.6`, `librt.so.1`, `libpthread.so.0`, `libdl.so.2`,
  `ld-linux-x86-64.so.2`) — everything else (JS runtime, TLS, HTTP,
  event loop) is statically linked.
- VERIFIED: `.symtab` exists (readelf section 45) but `nm` returns only
  1,257 lines: 725 `T` (text) symbols, mostly glibc `U` (undefined)
  imports plus libuv `uv_*@@BUN_1.2` and V8 `_ZN2v8...` symbols. No
  named Bun fetch/TLS/client function is exposed in the symbol table —
  the JS layer is embedded as strings/bytecode, not as named native
  functions.
- VERIFIED: `objdump -d` on `uv_tcp_connect` (0x7daa190) shows a small
  stub — push rbp, load args, `call 0x7da0d60`, `int3` padding — not the
  real connect logic. The exported libuv symbols are thin binding stubs;
  the implementation is elsewhere/inlined. Objdump settles nothing
  further at this layer; the strings are the evidence for app behavior.
- VERIFIED: Runtime identity is Bun. `nm` shows `uv_*@@BUN_1.2`
  versioned symbols (`uv_tcp_connect`, `uv_getaddrinfo`,
  `uv_pipe_connect`, `uv_poll_init_socket`, `uv_socketpair`,
  `uv_udp_*`, `uv_async_send`, `uv_fs_sendfile`). V8 C++ API symbols
  are also present (`_ZN2v811HandleScope...`, `_ZN2v811ArrayBuffer...`,
  `_ZN2v810CpuProfiler...`) and N-API (`napi_resolve_deferred`).
- UNVERIFIED: Which JS engine executes the app code. Bun normally runs
  JavaScriptCore, but V8 API symbols are linked in. The binary alone
  does not settle whether app JS runs on JSC, on V8, or on a hybrid
  (e.g. V8 for N-API/inspector only). No grep settles this.

## 1. Base URLs and routing

- VERIFIED: Default API base is `https://api.anthropic.com` (bare string
  ×1 in the URL extraction; `api.anthropic.com` ×20 overall).
- VERIFIED: Staging base `https://api-staging.anthropic.com` exists in
  the binary (×1).
- VERIFIED: Env overrides read by the binary: `ANTHROPIC_BASE_URL` (×38),
  `ANTHROPIC_API_KEY` (×51), `ANTHROPIC_AUTH_TOKEN` (×21),
  `ANTHROPIC_BEDROCK_BASE_URL` (×2), `ANTHROPIC_VERTEX_BASE_URL` (×1),
  `CLAUDE_CODE_USE_BEDROCK` (×6). Server-provided model defaults also
  exist: `ANTHROPIC_DEFAULT_MODEL`, `ANTHROPIC_DEFAULT_OPUS_MODEL`,
  `ANTHROPIC_DEFAULT_SONNET_MODEL`, `ANTHROPIC_DEFAULT_HAIKU_MODEL`,
  `ANTHROPIC_DEFAULT_FABLE_MODEL` (each ×1–2).
- VERIFIED: Alternate backends are compiled in. URL fragments present:
  `vpce-0123-abcd.bedrock-runtime.us-east-1.vpce.amazonaws.com`,
  `aws-external-anthropic.`, `api.aws.ic.gov`, `api.aws.scloud`,
  `amazonaws.com.cn`, `azure.usanthropic.dev`, `azure.cn`,
  `claude-staging.ai`, `api.aws.hci.ic.gov`, `c2s.ic.gov` (all in one
  concatenated blob, ×1 each). This is the Bedrock / Vertex / AWS
  GovCloud / Azure surface.
- VERIFIED: No explicit port is ever named for the API. Grep
  `grep -o -E "api\.anthropic\.com:[0-9]+" /tmp/claude-strings.txt`
  returns nothing. Port 443 is implied by `https://`, not stated.
  UNVERIFIED as an explicit value.
- VERIFIED: The client distinguishes first-party from external hosts.
  Verbatim string: "does not resolve to the public CDN
  (downloads.claude.ai). Use firstPartyApi for api.anthropic.com
  (residency-gated) or externalHttp for non-Anthropic hosts."
  (`firstPartyApi` ×4, `residency-gated` present). So `api.anthropic.com`
  is routed through an internal `firstPartyApi` path that is
  residency-gated; anything else goes through `externalHttp`.
- VERIFIED: Non-API Anthropic hosts in the binary:
  `downloads.claude.ai` (×4, plus `downloads.claude.ai/claude-code-releases/plugins/claude-plugins-official`,
  `downloads.claude.ai/model-catalog/v1/catalog.json`,
  `downloads.claude.ai/model-catalog/v1/schema.json`),
  `mcp-proxy.anthropic.com` (×1), `https://www.anthropic.com/legal/aup`
  (×5), `https://support.anthropic.com/` (×1),
  `https://status.anthropic.com` (×1), `https://anthropic.com/legal/*`
  (terms, privacy), `https://anthropic.com/claude-code/plugin.schema.json`.
  Plugin downloads and the model catalog come from the CDN, not from
  `api.anthropic.com`.
- VERIFIED: A WebSocket bridge exists at `wss://bridge.claudeusercontent.com`
  (×1) and `wss://bridge-staging.claudeusercontent.com` (×1), plus a
  `/v2/session_ingress/mcp/ws` path. `WebSocket` appears ×232 (mostly
  runtime). The bridge is a separate channel from the HTTPS API.
- VERIFIED: A `--use-anthropic-git-proxy` CLI flag exists (string
  `https://--use-anthropic-git-proxy` ×1) and an `anthropic-git-proxy`
  header (×16). Git operations can be proxied through Anthropic.

## 2. Endpoint inventory (`/v1/` paths)

Method: `grep -o -E "/v1/[a-z][a-z0-9/_-]*" /tmp/claude-strings.txt |
sort | uniq -c | sort -rn` → 124 distinct matches, saved in
`/tmp/transport-endpoints.txt`. Strings are concatenated blobs, so
many matches are fragments of longer strings. Inventory below is
curated into tiers. All paths listed are VERIFIED as strings in the
binary; whether the client actually calls a given Tier 2 path in a
normal session is UNVERIFIED — strings prove the path is constructed,
not that it is hit.

### Tier 1 — count ≥ 2, high confidence the client constructs these

| Path | Count | Notes |
|---|---|---|
| `/v1/messages` | 4 | Core inference call (POST per docs, see §9) |
| `/v1/messages/count_tokens` | 2 | Token counting |
| `/v1/messages/batches` | 5 | Message Batches API |
| `/v1/models` | 7 | Model listing |
| `/v1/sessions` | 4 | Session management |
| `/v1/code` | 13 | Claude Code service root |
| `/v1/code/sessions` | 3 | Remote/cloud sessions |
| `/v1/code/sessions/watch` | 2 | Session watch (streaming) |
| `/v1/mcp_servers` | 4 | MCP server registry |
| `/v1/catalog` | 2 | Catalog (models/plugins) |
| `/v1/environments/bridge` | 2 | Environment bridge |

### Tier 2 — count 1, plausible path templates (string VERIFIED, live use UNVERIFIED)

- Messages: `/v1/messages/threads`, `/v1/messages/evaluate_safeguards`
- Files/logs/metrics: `/v1/files`, `/v1/logs`, `/v1/metrics`, `/v1/complete`
- Sessions/agents: `/v1/agents`, `/v1/certs`, `/v1/schema`, `/v1/groups`,
  `/v1/desktop/orgs`, `/v1/session_ingress`, `/v1/skills`, `/v1/token`,
  `/v1/tunnels`, `/v1/vaults`, `/v1/user_profiles`, `/v1/dreams`,
  `/v1/memory_stores`, `/v1/deployments`, `/v1/deployment_runs`,
  `/v1/environments`, `/v1/mcp`, `/v1/privacy-consents`
- Code service: `/v1/code/channels`, `/v1/code/environments`,
  `/v1/code/auth/refresh`, `/v1/code/mcp`, `/v1/code/memory/channel`,
  `/v1/code/local/memory/credential`, `/v1/code/local/memory/mounts`,
  `/v1/code/github/get-batch-branch-status`,
  `/v1/code/github/import-token`, `/v1/code/github/post-review-comment`,
  `/v1/code/runners/self-hosted/runners`,
  `/v1/code/runners/self-hosted/runners/register`,
  `/v1/code/runners/self-hosted/pools`,
  `/v1/code/runners/self-hosted/sessions`,
  `/v1/code/runners/self-hosted/spawn-hints/poll`,
  `/v1/code/runners/self-hosted/spawn-hints/nack`,
  `/v1/code/runners/self-hosted/deregister`,
  `/v1/code/scm-connectors`, `/v1/code/triggers`,
  `/v1/code/webhook-triggers`, `/v1/code/agent-proxy`
- Filestore: `/v1/filestore/fs/list`, `/v1/filestore/fs/read`
- OAuth: `/v1/oauth/token`, `/v1/oauth/hello`
- Orgs (admin): `/v1/organizations/me`, `/v1/organizations/users`,
  `/v1/organizations/workspaces`, `/v1/organizations/service_accounts`,
  `/v1/organizations/api_keys`, `/v1/organizations/rate_limits`,
  `/v1/organizations/spend_limits`,
  `/v1/organizations/compliance_settings`,
  `/v1/organizations/federation_rules`,
  `/v1/organizations/federation_issuers`,
  `/v1/organizations/external_keys`, `/v1/organizations/invites`,
  `/v1/organizations/analytics/cost`
- Misc: `/v1/projects`, `/v1/claudeai-agents`, `/v1/pages/mcp`,
  `/v1/customer/logs`, `/v1/environment_providers`, `/v1/design`

### Non-`/v1/` paths on `api.anthropic.com` — VERIFIED

- `/api/oauth/claude_cli/create_api_key` (×1) — the CLI provisions an
  API key via OAuth login.
- `/api/oauth/cri` (×1), `/api/oauth/claude_cli/roles` (×1)
- `/api/event_logging/v2/batch` (×1) — telemetry batch upload.
- `/api/web/domain_info` (×1)
- `/claudeai-rpc/anthropic.claudeai.buddy.v1.` (×1) — RPC service prefix
  (truncated in strings; full service name UNVERIFIED).

### Excluded artifacts — NOT endpoints

These matched the `/v1/` pattern only because strings are concatenated:
`/v1/mess`, `/v1/u`, `/v1/tracesinstance`,
`/v1/skills/tengu_vscode_card_message_approval...`,
`/v1/organizations/api_keys/text_find33fb8d92...`,
`/v1/organizations/users//usr/local/etc/gitconfig`,
`/v1/organizations/federation_issuers/csr_matrix_times_vector`,
`/v1/organizations/external_keys/1984`,
`/v1/organizations/analytics/costx-gateway-upstream-cloud-request-id...`,
`/v1/messages/evaluate_safeguardsprogram_use_case_stamps_v1task_budgets`,
`/v1/messages/count_tokenscount`, `/v1/mess/v1/orga/version/volumes/watch`,
`/v1/code/sessions/972fb542-4a76-509d-9058-f6b954ee456cwss` (a live UUID
instance of `/v1/code/sessions/<uuid>`, not a template),
`/v1/code/sessions//tool_hosts/refuse`,
`/v1/code/triggers/userinfo_or_portccr-gateway`,
`/v1/code/local/memory/local/status/v1/code/local/memory/local/tools/mcp/...`
(a chain of several paths concatenated),
`/v1/code/mcp/metatengu_breezy_wind`,
`/v1/code/mcp/hearthbot/v1/code/local/memory/local/notes/status`,
`/v1/code/mcp/coworkhttps`, `/v1/models/hypergeometric`,
`/v1/metricspicked`, `/v1/logshybrid`,
`/v1/groupslogcommandhealthevent`, `/v1/files/oversize_body`,
`/v1/environments/bridge/s`,
`/v1/environment_providers/cloud/create/api/frame/types/type_url`,
`/v1/dreams/ms`, `/v1/complete/v1/filestore/fs/read`,
`/v1/code/sessionstengu_recursive_puddletengu_dapper_dusk`,
`/v1/sessions/pinned_owner`, `/v1/session_ingress/session/`,
`/v1/projects/https`, `/v1/projects/-/service`,
`/v1/oauthtokenworkforce_pool_user_projecttoken_lifetime_secondshttps`,
`/v1/oauth/tokenactive_config`, `/v1/mcp/authv2---`,
`/v1/ultrareview//v1/code/ultrareview/`, `/v1/tunnels//redact`,
`/v1/organizations/workspaces//claude`,
`/v1/claude/test/mcp/v1/design/consent/__mcp/sse/...` (concatenated
chain), `/v1/design/mcpb9b3f5f5-35c9-4e39-8913-eeeb74714ffa...`
(concatenated UUID). Trailing-slash variants (`/v1/vaults/`,
`/v1/user_profiles/`, `/v1/messages/batches/`, etc.) are the same
paths as their Tier 1/2 entries, not separate endpoints.

## 3. Headers

### Request headers the client sends — VERIFIED as strings in the binary

- `x-api-key` (×15) — API-key auth. `X-Api-Key` (×4, case variant).
- `Authorization` (×116) / `authorization` (×230, mostly generic
  runtime) — OAuth Bearer auth.
- `anthropic-version` (×3), value VERIFIED once verbatim:
  `anthropic-version: 2023-06-01`.
- `anthropic-beta` (×7) — beta feature flags, comma-separated list.
- `anthropic-client-platform` (×3), `anthropic-client-version` (×1).
- `anthropic-workspace-id` (×5).
- `x-client-request-id` (×1).
- `User-Agent`: `claude-code/2.1.341` (×1) and `claude-cli/2.1.341`
  (×1). Two variants present; which one is actually sent on API
  requests is UNVERIFIED — both strings exist, the send site is not
  isolated in strings.
- `Content-Type` (×35) / `content-type` (×28) — `application/json`
  (×31) for requests.
- `x-claude-code-*` request headers (single-occurrence names in one
  concatenated blob, direction inferred from naming, UNVERIFIED
  per-header): `x-claude-code-upload-ahead`,
  `x-claude-code-context-compacted`, `x-claude-code-prev-tool-durations`,
  `x-claude-code-compaction`, `x-claude-code-route-final-answer`,
  `x-cc-compaction-request`, `x-claude-1p-request-class`.
- `anthropic-dangerous-direct-browser-access` (×1) — present in the
  binary; this header belongs to Anthropic's browser SDK. Whether the
  CLI ever sends it is UNVERIFIED; likely shared SDK code, not a CLI
  send.

### Response headers the client reads — VERIFIED as strings

- `Retry-After` (×9) / `retry-after` (×10).
- `anthropic-ratelimit-requests-remaining` (×2),
  `anthropic-ratelimit-tokens-reset` (×1).
- Unified rate-limit family (`anthropic-ratelimit-unified-*`): `status`,
  `reset`, `overage-status`, `overage-reset`, `overage-utilization`,
  `overage-disabled-reason`, `overage-scope`, `overage-group`,
  `overage-period`, `overage-daily-cap-paused`,
  `overage-surpassed-threshold`, `overage-in-use`,
  `overage-period-channel-utilization`,
  `overage-period-monthly-utilization`, `grace-status`,
  `grace-5h-utilization`, `grace-5h-reset`, `grace-7d-utilization`,
  `grace-7d-reset`, `fallback`, `upgrade-paths`. Windows named in the
  headers: 5-hour, 7-day, monthly, overage.
- `request-id` (×23) / `x-request-id` (×2) / `RequestID` (×2).

## 4. TLS

- VERIFIED: TLS is BoringSSL. `boringssl` ×175, `BoringSSL` ×21,
  `OpenSSL` ×9 (compat strings only). No version string for BoringSSL
  was found: grep `grep -o -E "BoringSSL[^\"']{0,60}"` returns no
  version. UNVERIFIED.
- VERIFIED: TLS 1.2 and 1.3 are the live versions. String counts:
  `TLSv1.3` ×18, `TLSv1.2` ×14, `TLSv1.1` ×6, `TLSv1.0` ×4, `SSLv3` ×9
  (the older ones are error/compat strings, e.g.
  `SSL_OP_NO_TLSv1_1`). Cipher suites named: `TLS_AES_128_GCM_SHA256`
  (×5), `TLS_AES_256_GCM_SHA384` (×5), `TLS_CHACHA20_POLY1305_SHA256`
  (×5), `ECDHE` (×62), `CHACHA20` (×11).
- VERIFIED: Certificate verification is on by default.
  `rejectUnauthorized` ×97, `checkServerIdentity` ×73,
  `rootCertificates` ×4, `verifyPeer` ×17, `getPeerCertificate` ×12,
  `CERT_ALTNAME_INVALID` ×6, `CERT_SIGNATURE_FAILURE` ×3,
  `CERT_UNTRUSTED` ×2, `CERT_REVOKED` ×2, `CERT_REJECTED` ×2,
  `UNABLE_TO_VERIFY` ×4, `SELF_SIGNED` ×7 / `self-signed` ×5,
  `TLS_REJECT_UNAUTHORIZED` ×12.
- VERIFIED: Custom CAs are supported. `NODE_EXTRA_CA_CERTS` ×52,
  `SSL_CERT_FILE` ×10, `SSL_CERT_DIR` ×6, `CERT_FILE` ×9, `CERT_DIR`
  ×6, `CERT_STORE` ×6. `NODE_TLS_REJECT_UNAUTHORIZED` ×1 — the
  standard Node env override to disable verification exists in the
  runtime.
- VERIFIED: SNI is used. `servername` ×136.
- VERIFIED: ALPN negotiation exists with values `"h2"` and
  `"http/1.1"` both present. `h2` ×318, `http2` ×112, `ALPNProtocols`
  ×49, `alpnProtocol` ×22, `ALPNCallback` ×17. Whether the API client
  negotiates HTTP/2 (`h2`) against `api.anthropic.com` or falls back
  to HTTP/1.1 is UNVERIFIED — the ALPN strings are runtime-level; no
  string ties `h2` to an Anthropic request.
- VERIFIED: `getPeerCertificate`, `getCipher`, `getEphemeralKeyInfo`,
  `getPeerFinished`, `getFinished`, `exportKeyingMaterial`,
  `enableTrace`, `getProtocol`/`TLSv1.2`/`TLSv1.3` version-range
  functions (`secureProtocolToVersionRange`) are all present as
  runtime TLS API strings.

## 5. Proxy

- VERIFIED: Env-proxy support is compiled in. `HTTPS_PROXY` ×50,
  `HTTP_PROXY` ×24, `NO_PROXY` ×35, `ALL_PROXY` ×17, lowercase
  `https_proxy` ×13, `http_proxy` ×10, `no_proxy` ×8, `all_proxy` ×4.
  `NODE_USE_ENV_PROXY` ×2, `shouldUseEnvProxy` ×6,
  `parseProxyConfigFromEnv` (multiple), `checkShouldUseProxy`,
  `shouldUseProxy` ×6, `proxyFor` ×6, `parseProxyUrl` ×6.
  Verbatim runtime logic fragment: `shouldUseEnvProxy() ?
  process.env : @undefined`.
- VERIFIED: CONNECT tunneling. `kProxyConfig` ×20,
  `kWaitForProxyTunnel` ×7, `proxyTunnelTimeout` ×14, `CONNECT` ×13
  (method), `proxySocket` ×7, `proxyAuthHelper` ×11,
  `redactInvalidProxyUrl` ×7, `proxyTls` ×5, `socket_proxy` ×10.
- VERIFIED: SOCKS proxy strings exist. `SOCKS` ×27, `socks` ×14,
  `socks5h` ×2 (SOCKS5 with remote DNS), `socksProxyPort` ×1,
  `httpProxyPort` ×1. Whether the API client honors a SOCKS proxy
  from env (vs. the sandbox's own SOCKS bridge) is UNVERIFIED —
  the strings are runtime-level.
- VERIFIED: The sandbox layer has its own proxy/tunnel controls
  (separate from the API client): `mitmProxy`, `denyUninspectedTunnel`,
  `refuseOpaqueTunnels`, `refuseUninspectedTunnel`,
  `allowPlaintextHeaderSet`, `maxTunnels`, `tlsHandshakeTimeoutMs`,
  `handleSocksConnection`, `socksBridgeProcess`, `httpBridgeProcess`,
  `getMitmCA`, `denyAllNetworkOption`, `excludeDomains`,
  `allowGitConfig`. These govern what tunneled traffic the sandbox
  permits, not the API client's proxy config.
- UNVERIFIED: Which proxy type the Anthropic API client actually uses
  for a given env configuration. The env-var parsing and CONNECT
  machinery are VERIFIED present; the per-request decision (env proxy
  vs. direct) for `api.anthropic.com` is not isolated in strings.
  The live behavior on this VM (egress via an authenticated MITM
  proxy) is documented in the parent recon, not in this binary
  analysis.

## 6. Retries and rate limits

- VERIFIED: Retry policy is exponential backoff on transient
  failures. Verbatim: "exponential backoff on transient
  429/overloaded/5xx errors" and "backoff on transient
  429/overloaded/5xx errors".
- VERIFIED: Status 529 is the overload signal. `529` ×49,
  `overloaded` ×15, `overloaded_error` ×8, `rate_limit_error` ×5,
  `rate_limited` ×8, `RateLimited` ×15, `RATE_LIMITED` ×10,
  `429` ×102, `Too Many Requests` ×3 / `too many requests` ×6,
  `rate_limit_error` ×3, `ratelimit.QuotaViolation`,
  `ratelimit.SpikeArrestViolation`,
  `ratelimit.ConcurrentRatelimitViolation`,
  `ratelimit.InvalidMessageWeight` (each ×1, API error shapes).
- VERIFIED: `Retry-After` is honored (×9/×10). Example values in
  strings: `Retry-After: 12`, `Retry-After: 5`.
- VERIFIED: Unified rate-limit windows are read from response headers
  (see §3): 5-hour, 7-day, monthly, and overage windows, with
  `utilization` fractions (usually 0–1; above 1 when usage legitimately
  runs past a window) and grace/overage states.
- VERIFIED: Beta-rejection retry exists. Examples: "an HTTP 400 ;
  resending once without it" (`retry:context-1m-beta`), "[thinking]
  server rejected the thinking-binding-controls beta; dropping the
  header and the block_binding value for this conversation and
  retrying", "[thinking-token-count] server rejected the beta;
  dropping it for this conversation and retrying",
  "retry:structured-outputs-unsupported rejected output_config.format;
  latching unsupported and retrying without it", "[data-flow] a request
  body was too large (HTTP 413) with the data_flow field; retrying
  without it".
- UNVERIFIED: Max retry count. `maxRetries` ×10, `retryCount` ×8,
  `max_retries` ×3, `maxAttempts` ×3, `MAX_RETRIES` ×3, `attempts` ×85
  — names present, but no value. Grep
  `grep -o -E "maxRetries: [0-9]+|maxRetries=[0-9]+"
  /tmp/claude-strings.txt` returns nothing.
- UNVERIFIED: Retry delay values / backoff base. Grep for retry
  strings adjacent to 1000/2000/5000/10000/30000/60000 returns
  nothing attributable.
- NOT the API retry policy (negative finding): the verbatim string
  "Retry-After is worth one retry. Any other failure is permanent,
  whether an HTTP error status, a client or server error, a robots.txt
  refusal, or a rejection by the fetch proxy or a policy: a second try
  ends the same way, so do not…" is about the WebFetch tool's fetch
  proxy (robots.txt), not the Anthropic API client. Do not cite it as
  API retry behavior.
- VERIFIED: Error taxonomy the client handles: `api_error` (×68),
  `authentication_error` (×2), `invalid_request_error` (×6),
  `permission_error` (×6), `not_found_error` (×1),
  `timeout_error` (×1), plus `overloaded_error` and
  `rate_limit_error` above.

## 7. Timeouts and keep-alive

- VERIFIED (with attribution): The concrete timeout numbers in the
  binary belong to Node's HTTP *server* options, not the API client:
  `Timeout = http1Options.headersTimeout ?? 60000`,
  `Timeout = http1Options.keepAliveTimeout ?? 5000`,
  `Timeout = http1Options.requestTimeout ?? 300000`,
  `Timeout = 300000`, `Timeout = 30000`, `Timeout : 5000`,
  `Timeout = MathMin(60000`, `timeout: 5000`. These are the local
  server Claude Code runs (IDE/hooks); do not cite them as API
  request timeouts.
- VERIFIED: Timeout setting validation exists: "Timeout must be
  between 5000 and 120000", "Timeouts cap at 600000",
  `Timeout || 120000`, `Timeout = 30000`. Which setting this validates
  (MCP server timeout? hook timeout?) is UNVERIFIED from strings.
- UNVERIFIED: The Anthropic API request timeout value. No string ties
  a timeout to `/v1/messages`. `requestTimeout` ×24, `connectTimeout`
  ×4, `socketTimeout` ×2, `timeoutMs` ×8, `connectionTimeout` ×17 —
  names present, API-client value not found.
- VERIFIED: Keep-alive machinery exists. `keep-alive` ×23,
  `Connection: keep-alive` ×7, `keepAliveMsecs` (agent option),
  `keepAliveTimeout`, `agentKeepAliveTimeoutBuffer` (SDK agent
  option), `maxSockets`, `maxFreeSockets`, `keepAliveTimeoutBuffer`,
  `totalSocketCount`, `maxTotalSockets`, `freeSockets`,
  `defaultMaxSockets`. Values for these agent options were not found
  in strings — UNVERIFIED as numbers.
- VERIFIED: Streaming uses chunked transfer. `Transfer-Encoding:
  chunked` ×5, `text/event-stream` ×6, `application/json` ×31.

## 8. DNS

- VERIFIED: DNS goes through glibc. `nm` shows undefined imports
  `getaddrinfo@GLIBC_2.2.5`, `freeaddrinfo`, `getnameinfo`,
  `gethostbyaddr` (via `getHostByAddr`), `getifaddrs`. `uv_getaddrinfo`
  (0x7da8d10) is the libuv async resolver entry.
- VERIFIED: c-ares strings are also bundled (`queryA`, `queryAaaa`,
  `queryMx`, `queryTxt`, `querySrv`, `resolve4`, `resolve6`,
  `resolveTxt`, `getServers`, `setServers`, `DNSException`) — the
  Node DNS module surface. Which resolver the API client actually
  uses (system `getaddrinfo` via libuv vs. c-ares) is UNVERIFIED from
  the binary alone.

## 9. Request/response shape notes (transport layer only)

- VERIFIED: `POST /v1/messages` method is docs-known (Anthropic API
  reference, Messages API). The binary proves the path
  (`/v1/messages` ×4) but the method string is not isolated in the
  strings file — method attribution is UNVERIFIED from the binary,
  VERIFIED from the docs.
- VERIFIED: Responses are SSE. Event names in the binary:
  `message_start` (×17), `content_block_start` (×15),
  `content_block_delta` (×18), `content_block_stop` (×12),
  `message_delta` (×12), `message_stop` (×13), `ping` (×1549),
  `error` (×5688, mostly generic). `text/event-stream` ×6.
- VERIFIED: The client computes cost locally from usage. The
  `--output-format json` result shape seen live in the parent recon
  carries `usage` (`input_tokens`, `output_tokens`,
  `cache_creation_input_tokens`, `cache_read_input_tokens`),
  `total_cost_usd`, `modelUsage`, `service_tier`. (Live receipt from
  the parent lane, not from this binary.)

## 10. Redirect guard (transport consequence)

- VERIFIED, verbatim from the binary: "Your session can't run on this
  machine: its requests must go straight to Anthropic's API, and this
  machine sends them somewhere else. Remove what does that, or ask
  whoever runs this machine to. It is usually a setting such as
  CLAUDE_CODE_USE_BEDROCK or ANTHROPIC_BASE_URL, in the environment,
  in managed settings or in a Claude Code settings file such as the
  project's .claude/settings.json."
- UNVERIFIED live: the guard was not observed firing — auth fails
  first (`no_credential`), so the session never reaches the point
  where the redirect would be evaluated. Treat it as the client's
  stated policy, not a live proof. Transport consequence: pointing
  `ANTHROPIC_BASE_URL` at a non-Anthropic host (e.g. a local
  emulator) is refused by the client's own policy as stated in this
  string.

## 11. What the binary does NOT settle

- Max retries value. Failed grep: `grep -o -E "maxRetries:
  [0-9]+|maxRetries=[0-9]+" /tmp/claude-strings.txt` → no matches.
- Retry delay / backoff base values. Failed grep: retry strings
  adjacent to 1000/2000/5000/10000/30000/60000 → nothing attributable.
- BoringSSL version. Failed grep: `grep -o -E
  "BoringSSL[^\"']{0,60}" /tmp/claude-strings.txt` → no version.
- Explicit API port. Failed grep: `grep -o -E
  "api\.anthropic\.com:[0-9]+" /tmp/claude-strings.txt` → no matches.
- HTTP/2 vs HTTP/1.1 for `api.anthropic.com`. ALPN `h2`/`http/1.1`
  both present at runtime level; no per-request evidence.
- Which JS engine runs the app code (JSC vs V8). Both Bun (libuv
  `BUN_1.2`) and V8 symbols are linked; the binary does not say which
  executes app JS.
- Whether env-proxy/SOCKS config is applied to API requests or only
  to other fetches. Parsing machinery is VERIFIED; per-request
  application is UNVERIFIED.
- Keep-alive / agent numeric values (`maxSockets`, `keepAliveMsecs`,
  `agentKeepAliveTimeoutBuffer`). Names VERIFIED, values not found.
- API request timeout value. Server-side timeout numbers are VERIFIED
  but belong to the local HTTP server, not the API client.

## 12. Reproduction greps

All run against `/tmp/claude-strings.txt` unless noted:

```
grep -o -E "/v1/[a-z][a-z0-9/_-]*" /tmp/claude-strings.txt | sort | uniq -c | sort -rn
grep -o -E "https://[a-z0-9.-]*anthropic[a-z0-9./_-]*" /tmp/claude-strings.txt | sort | uniq -c | sort -rn
grep -o -E "HTTP_PROXY|HTTPS_PROXY|NO_PROXY|ALL_PROXY|http_proxy|https_proxy|no_proxy|all_proxy" /tmp/claude-strings.txt | sort | uniq -c
grep -o -E "anthropic-ratelimit-[a-z0-9-]+" /tmp/claude-strings.txt | sort | uniq -c | sort -rn
grep -o "exponential backoff on transient 429/overloaded/5xx errors" /tmp/claude-strings.txt
grep -o "its requests must go straight to Anthropic[^\\\\]\{0,500\}" /tmp/claude-strings.txt
ldd /usr/lib/node_modules/@anthropic-ai/claude-code/bin/claude.exe
nm /usr/lib/node_modules/@anthropic-ai/claude-code/bin/claude.exe  # /tmp/claude-nm.txt
objdump -d --start-address=0x7daa190 --stop-address=0x7daa1d0 /usr/lib/node_modules/@anthropic-ai/claude-code/bin/claude.exe
```
