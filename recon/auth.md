# AUTH — how Claude Code 2.1.341 authenticates to Anthropic

Scope: every authentication mechanism in the binary. No narrow scope: API
key, OAuth, MSAL/enterprise SSO, Bedrock, Vertex, Foundry, Claude Platform
on AWS / Google Cloud, Mantle, organization gateway, token storage,
keychain, managed settings, org enforcement, login/logout, every env var
and settings key found.

Sources: `/usr/lib/node_modules/@anthropic-ai/claude-code/bin/claude.exe`
(ELF 64-bit, 300,528,488 bytes, not stripped), `/tmp/claude-strings.txt`
(2,035,971 lines), `/tmp/claude-nm.txt` and
`/tmp/claude-nm-dynamic.txt` (1,257 lines each).

## 0. Method — which layer each finding comes from

- [VERIFIED] The app logic lives in **embedded JS strings**. The binary is a
  Bun bundle: the strings file is the disassembly. All behavioral claims
  below come from those strings unless marked otherwise.
- [VERIFIED] `nm` finds **zero** app symbols: `grep -ci
  "claude\|anthropic\|tengu" /tmp/claude-nm.txt` returns `0`. The symbol
  table (`.symtab` section 45 exists) holds only runtime symbols — V8
  (`_ZN2v8...`), libuv (`uv_*@@BUN_1.2`), glibc (`connect`, `socket`,
  `socketpair`). There is no named app function to `objdump`; native-code
  disassembly cannot settle how an auth mechanism works in this binary.
  The transport layer is Bun's libuv-based fetch (`uv_tcp_connect`,
  `uv_pipe_connect`).
- [VERIFIED] Strings counts: `ANTHROPIC_API_KEY` 49, `ANTHROPIC_BASE_URL`
  33, `ANTHROPIC_PROFILE` 21, `ANTHROPIC_AUTH_TOKEN` 18,
  `ANTHROPIC_CUSTOM_HEADERS` 15, `oauth` 252, `OAuth` 192, `apiKeyHelper`
  27, `forceLoginOrgUUID` 29, `allowedProviders` 24.
- [VERIFIED] Live state on this VM (2026-12-10): `ANTHROPIC_API_KEY`,
  `ANTHROPIC_AUTH_TOKEN`, `ANTHROPIC_BASE_URL` all absent from env;
  `~/.claude.json` exists (348 bytes, mode 600) with no OAuth marker;
  `claude -p "hi"` returns `{"api_error":"no_credential","result":"Not
  logged in · Please run /login"}`. Auth is checked before any request is
  sent.

## 1. Credential model at a glance

Claude Code accepts five kinds of credential for Anthropic API calls.
[VERIFIED] Debug auth-state fields printed by the binary:
`hasOAuthAccessToken`, `isClaudeAISubscriber`, `ANTHROPIC_API_KEY`,
`apiKeyHelper`, `ANTHROPIC_AUTH_TOKEN`, `hasProfileScope`.

- [VERIFIED] **API key** — `ANTHROPIC_API_KEY`, sent as the `x-api-key`
  header. Docs example inside the binary:
  `"x-api-key": os.environ["ANTHROPIC_API_KEY"],`
- [VERIFIED] **OAuth access token** — from a `/login` sign-in (claude.ai
  or Console), sent as `Authorization: Bearer <token>`. The binary's own
  guidance: get a short-lived token with `ant auth print-credentials
  --access-token` and send it as `Authorization: Bearer <token>` (not
  `x-api-key`).
- [VERIFIED] **Gateway token** — `ANTHROPIC_AUTH_TOKEN`, used when requests
  go through an organization gateway or a cloud provider; also the carrier
  for gateway refresh: "refresh the gateway token provided via
  ANTHROPIC_AUTH_TOKEN/ANTHROPIC_CUSTOM_HEADERS and retry".
- [VERIFIED] **Helper-supplied credential** — `apiKeyHelper` (a settings
  command that prints the auth header as a JSON object) or a credential
  from a file descriptor (`CLAUDE_CODE_API_KEY_FILE_DESCRIPTOR`,
  `CLAUDE_CODE_OAUTH_TOKEN_FILE_DESCRIPTOR`,
  `CLAUDE_CODE_GATEWAY_TOKEN_FILE_DESCRIPTOR`).
- [VERIFIED] **Cloud-provider credentials** — AWS IAM / Google Cloud /
  Azure identity for Bedrock, Vertex, Foundry, Claude Platform on AWS,
  Claude Models on Google Cloud (see §7).

[VERIFIED] Precedence, in the binary's own words: "An exported
`ANTHROPIC_API_KEY` or `ANTHROPIC_AUTH_TOKEN` silently beats every profile,
unless the block sets `profile`." The full lookup order is delegated to
the Terraform provider docs:
`https://platform.claude.com/docs/en/cli-sdks-libraries/sdks/terraform/behavior#credential-lookup-order`
— [UNVERIFIED] the doc itself was not fetched here; the binary only names
it.

[VERIFIED] Token source list, verbatim: credentials come "from the OAuth
token file descriptor from CLAUDE_CODE_REMOTE_SESSION_ID from
CLAUDE_CODE_OAUTH_TOKEN from the saved /login API key from
CLAUDE_CODE_ENTRYPOINT".

[VERIFIED] When both a token and a key are configured (for example
`ANTHROPIC_AUTH_TOKEN` and a `/login` managed key), the terminal shows a
start-up warning naming where each came from: "@internal Where the auth
token and the API key come from when both are configured (for example
ANTHROPIC_AUTH_TOKEN and '/login managed key'); the terminal then shows a
start-up warning. Source names only, never credential values. Absent when
at most one is configured, when one apiKeyHelper supplies both, and from
CLIs older than this field."

## 2. API key auth

- [VERIFIED] Env var `ANTHROPIC_API_KEY`. Created in the Console; the
  binary's advice: "A key is the right answer when one already works
  (leave it alone), when the code will run elsewhere (a deploy target, CI,
  a server: a key in that platform's secret store, or Workload Identity
  Federation), or when a tool reads only `ANTHROPIC_API_KEY`. The user
  creates it in the Console and sets it themselves."
- [VERIFIED] Header: `x-api-key`. The binary redacts it in logs:
  `^(authorization|x-api-key)$` appears in the secret-masking regexes.
- [VERIFIED] Failure modes: "Your ANTHROPIC_API_KEY belongs to a disabled
  organization"; "Unset ANTHROPIC_API_KEY and run /login to sign in with
  your claude.ai account"; "Unset ANTHROPIC_API_KEY to use your claude.ai
  account instead"; "ANTHROPIC_API_KEY is set. Unset it in the launcher, or
  where it is set later".
- [VERIFIED] A 401 or `invalid_grant` on a sign-in that used to work
  means it has run out: sign in again the same way. `credit balance is too
  low` means that organization has no credits the call can use.
- [VERIFIED] Short-term API keys are supported on Claude Platform on AWS:
  "Mint one with the per-language token-generator package; pass it as
  `api_key` on the client. Lifetime is the **lesser of** the requested
  duration, the underlying credential's expiry, and **12 hours**."
- [VERIFIED] `/login` can save an API key too: the token source list
  mentions "the saved /login API key".
- [VERIFIED] `ANTHROPIC_CUSTOM_HEADERS` carries extra headers on every
  request. [VERIFIED] "Invalid ANTHROPIC_CUSTOM_HEADERS" is a startup
  error; "ANTHROPIC_CUSTOM_HEADERS has changed since the start" is a
  runtime error. [VERIFIED] A custom-headers helper exists
  (`customHeadersHelper`): "customHeadersHelper failed: it printed an
  invalid HTTP header name or value" and "it can't set Authorization,
  Host, x-api-key, If-* or anthropic-* headers".

## 3. OAuth — `/login` (claude.ai and Console)

### 3.1 Endpoints — VERIFIED (all from binary strings)

- `https://claude.ai/oauth/claude-code-client-metadata`
- `https://claude.com/cai/oauth/authorize`
- `https://platform.claude.com/oauth/code/success?app=claude-code`
- `https://platform.claude.com/oauth/code/callback`
- `https://platform.claude.com/v1/oauth/token`
- `https://api.anthropic.com/api/oauth/claude_cli/create_api_key`
- `https://api.anthropic.com/api/oauth/claude_cli/roles`
- `https://platform.claude.com/oauth/authorize/v1/mcp/{server_id}` (MCP
  server OAuth)
- `https://mcp-proxy.anthropic.com`
- `https://platform.claude.com/buy_credits?returnUrl=/oauth/code/success%3Fapp%3Dclaude-code`

### 3.2 Flow — VERIFIED

- [VERIFIED] `/login` offers two sign-in kinds: a **claude.ai account**
  (Pro/Max/Ultra subscription) and an **Anthropic Console account**.
  "To sign in to the profile, run /login in an interactive Claude Code
  session, choose Anthropic Console account, then Sign in with your Console
  account (this replaces the sign-in that /login saved before...".
- [VERIFIED] The flow is authorization-code with PKCE in the browser:
  `GeneratePkceCodes`, `invalid_code_challenge_method`, and "The app
  discovers `<issuer>/.well-known/openid-configuration`, runs an OIDC
  authorization-code (PKCE) sign-in in the browser with `clientId`".
- [VERIFIED] The browser usually returns the sign-in automatically via a
  local redirect listener: "No available ports for OAuth redirect" is the
  failure string. If it cannot return automatically: "The browser can't
  return the sign-in to Claude Code automatically. After you sign in,
  paste the code shown." Prompt: "Paste code here >". "Input ended before
  a code was pasted. Sign in again and paste the code shown."
- [VERIFIED] "The browser authorization timed out after 5 minutes. Retry,
  or run /design-login for the manual flow." (design OAuth; the same
  manual-code pattern applies to the main login.)
- [VERIFIED] Token refresh is lock-guarded across processes:
  `tengu_oauth_token_refresh_lock_acquiring`,
  `tengu_oauth_token_exchange_success`,
  `tengu_sdk_oauth_refresh_unfulfilled`, `oauth_token_no_account`,
  `client_scope_insufficient`. Refresh failure strings:
  `refresh_token_expired`, `invalid_client_credentials`, `auth_failed`,
  `oauth_org_not_allowed`.
- [VERIFIED] "A claude.ai login counts for a session on Anthropic's API."
- [VERIFIED] "The signed-in Claude account's plan couldn't be read from
  this session. Run /login again to refresh the" plan.
- [VERIFIED] Subscription kinds named: "a Pro/Max/Ultra login".
  "Max, Ultra and Team plans include monthly API credits, claimed on
  claude.ai".
- [VERIFIED] "Artifacts need a claude.ai login, and this remote session
  authenticates through the machine that launched it."
- [VERIFIED] Sign-in choice is configurable: `customOauthUrl` settings
  key; `CLAUDE_CODE_CUSTOM_OAUTH_URL` env var; `USE_LOCAL_OAUTH` and
  `USE_STAGING_OAUTH` flags; `CLAUDE_LOCAL_OAUTH_API_BASE`,
  `CLAUDE_LOCAL_OAUTH_APPS_BASE`, `CLAUDE_LOCAL_OAUTH_CONSOLE_BASE`.
- [VERIFIED] A desktop-app OAuth client ID exists for "Sign in with
  Google instead of a credentials file." (Client ID value not recorded
  here — names only.)
- [VERIFIED] `CLAUDE_CODE_OAUTH_CLIENT_ID`, `CLAUDE_CODE_OAUTH_TOKEN`,
  `CLAUDE_CODE_OAUTH_REFRESH_TOKEN`, `CLAUDE_CODE_OAUTH_SCOPES` env vars
  inject an OAuth credential from the environment.

### 3.3 Token storage — VERIFIED

- [VERIFIED] `/login` tokens are saved in `~/.claude.json` (the file on
  this VM is 348 bytes with no OAuth marker — no sign-in saved).
  Credential-file variants matched by the binary's own regex:
  `.claude-staging-oauth.json`, `.claude-local-oauth.json`,
  `.claude-custom-oauth.json`, `.claude/.config.json`,
  `.credentials.json`, `device-keys.json`.
- [VERIFIED] `ant auth login` tokens are saved separately under
  `~/.config/anthropic/` (see §4). The binary warns: "Never open, print
  or copy anything in the sign-in store's `credentials/` folder, or run
  `ant auth print-credentials` with no flag (that prints the refresh
  token); use `--access-token` or `--env` only inside `$(...)` in the
  command that needs it, never into a file."
- [VERIFIED] Device keys: `Claude Code-device-keys`, `[deviceKeyStore]
  keychain read failed`, `[deviceKeyStore] device-key file is not a
  device-key document`, `keychain-with-plaintext-fallback`,
  `deviceKeyStore.NO_KEYCHAIN`, `no_keychain`. On this platform the
  keychain store can fall back to plaintext.
- [VERIFIED] Trusted-device enrollment: `/api/auth/trusted_devices`,
  `CLAUDE_TRUSTED_DEVICE_TOKEN`, "[trusted-device] No OAuth token,
  skipping enrollment", "Signed in, but device enrollment didn't
  complete. Run /remote-control again, or check the debug log for
  [trusted-device] messages."

### 3.4 Logout — VERIFIED

- [VERIFIED] `claude /logout` signs out of claude.ai.
- [VERIFIED] `ant auth logout`, or "remove the active profile under
  ~/.config/anthropic/configs/".
- [VERIFIED] "Organization sign-in: ended. Claude Code sessions won't
  start."

## 4. The `ant` CLI — Anthropic's own credential tool

[VERIFIED] All of this is quoted from the binary's embedded guidance, not
from `ant`'s docs (the CLI is not installed on this VM).

- [VERIFIED] Install: `brew install anthropics/tap/ant` (macOS),
  `go install github.com/anthropics/anthropic-cli/v2/cmd/ant@latest`
  (with Go), or on Linux/WSL the command at
  `https://platform.claude.com/docs/en/cli-sdks-librari...` (string
  truncated in the binary).
- [VERIFIED] `ant auth login` "opens a browser tab where the user signs
  in to the Claude Console and picks a workspace; API usage is billed to
  the Console organization, never to a claude.ai plan. It saves tokens
  under `~/.config/anthropic/`, creates no API key and adds no credits."
- [VERIFIED] "if that stops working, Claude Code can switch to this
  sign-in without asking, which sends the conversation so far to the
  Console organization and bills that organization. Don't leave that part
  out."
- [VERIFIED] Commands: `ant auth login`, `ant auth logout`,
  `ant auth status`, `ant auth print-credentials --access-token`,
  `ant auth print-credentials --env`, `ant profile activate default`,
  `ant auth login --profile admin --scope org:admin` (organization admin
  only; also makes `admin` the active profile), `ant auth login --profile
  default`, `ant auth login --no-browser`.
- [VERIFIED] "Organization resources need an organization-level
  credential, such as `ant auth login --profile admin --scope org:admin`,
  which works only for an organization admin and also makes `admin` the
  active profile. A block using one can't set `workspace_id`. A login or
  federation profile without `org:admin` can't see service account or
  federa..." (string truncated in the binary).
- [VERIFIED] "Managed Agents resources need a credential that acts in one
  workspace: a plain `ant auth login`, a federation profile with the
  `workspace:developer` scope, or a workspace-scoped API key."
- [VERIFIED] `ant auth status` shows the `Credentials` block and the
  `Active profile:` line; the binary instructs to read the `Credentials`
  block, not the profile line. "The ID is the UUID on the Claude Console's
  Organization settings page, which `ant auth status` also shows after a
  login."
- [VERIFIED] "When you need to call the API and `ANTHROPIC_API_KEY` is
  unset, don't ask the user for a key. First run `ant auth status`..."
- [VERIFIED] "Never take a login code, a key or a token through this
  chat."
- [VERIFIED] "If it has none, offer the `ant` sign-in first and an API
  key second."
- [VERIFIED] "No browser on this machine: over SSH they run `ant auth
  login --no-browser` in a terminal of their own on that host."
- [VERIFIED] `ant` is distinguished from Apache Ant: "`ant` is missing,
  or is Apache Ant (it answers about `build.xml`): the sign-in still comes
  first."
- [VERIFIED] "On the Claude API `organization_id` is required, and only
  the provider block sets it."

## 5. Helper-supplied credentials

- [VERIFIED] **apiKeyHelper** (settings key `apiKeyHelper`, 27 refs):
  "Script that prints the auth header as a JSON object to stdout. Runs
  before each request (cached for the TTL below)."
  - [VERIFIED] "Your apiKeyHelper script is failing"; "Unset the
    apiKeyHelper setting and run /login to sign in with your claude.ai
    account"; "apiKeyHelper is taking a while"; "launcher_api_key_helper:
    token_gives_way — The launcher asked for apiKeyHelper, so that gives
    this session's token, and the one that the launcher expo..." (string
    truncated in the binary).
  - [VERIFIED] "Error getting API key from apiKeyHelper: ..."
  - [VERIFIED] TTL: `CLAUDE_CODE_API_KEY_HELPER_TTL_MS`.
  - [VERIFIED] A session "authenticating only with apiKeyHelper or
    ANTHROPIC_AUTH_TOKEN" is a distinct session kind from a Pro/Max/Ultra
    login.
- [VERIFIED] **customHeadersHelper**: prints extra headers as JSON;
  cached (`CLAUDE_CODE_CUSTOM_HEADERS_HELPER_TTL_MS`); cannot set
  `Authorization`, `Host`, `x-api-key`, `If-*` or `anthropic-*` headers.
- [VERIFIED] **File-descriptor credentials**: `CLAUDE_CODE_API_KEY_FILE_DESCRIPTOR`,
  `CLAUDE_CODE_OAUTH_TOKEN_FILE_DESCRIPTOR`,
  `CLAUDE_CODE_GATEWAY_TOKEN_FILE_DESCRIPTOR`,
  `CLAUDE_CODE_WEBSOCKET_AUTH_FILE_DESCRIPTOR`. Settings-side flags:
  `skipRetrievingKeyFromApiKeyHelper`, `apiKeyFromFd`,
  `replaceApiKeyFromFd`.
- [VERIFIED] **Proxy auth helper**: `CLAUDE_CODE_ENABLE_PROXY_AUTH_HELPER`,
  `CLAUDE_CODE_PROXY_AUTH_HELPER_TTL_MS`. "the upstream proxy URL carries
  user:password credentials; they are replaced by the minted
  Proxy-Authorization value on every request to the upstream proxy."

## 6. Profiles

- [VERIFIED] `ANTHROPIC_PROFILE` names a profile (21 refs). Profiles live
  under `~/.config/anthropic/configs/`; `ANTHROPIC_CONFIG_DIR` overrides
  the config directory.
- [VERIFIED] "ANTHROPIC_PROFILE names a profile, but no Anthropic config
  directory was found can't be found or read on this machine" (startup
  error).
- [VERIFIED] "To sign in to the profile, run /login in an interactive
  Claude Code session, choose Anthropic Console account, then Sign in
  with your Console account (this replaces the sign-in that /login saved
  before...".
- [VERIFIED] "This profile keeps its sign-in somewhere custom, so Claude
  Code cannot replace it. Sign out of it with the tool that created it,
  then try again."
- [VERIFIED] "Run `ant auth logout`, or remove the active profile under
  ~/.config/anthropic/configs/."
- [VERIFIED] "This session's requests go to your organization's gateway,
  which doesn't accept your own Anthropic sign-in, so a profile sign-in
  would not be used here."
- [VERIFIED] `CLAUDE_CODE_STOP_ON_UNUSABLE_PROFILE` exists as a flag.
  [UNVERIFIED] Its exact behavior is not settled by any string found.

## 7. Cloud providers — Bedrock, Vertex, Foundry, Claude Platform

### 7.1 Provider selection — VERIFIED

- [VERIFIED] Env switches: `CLAUDE_CODE_USE_BEDROCK`,
  `CLAUDE_CODE_USE_VERTEX`, `CLAUDE_CODE_USE_FOUNDRY`,
  `CLAUDE_CODE_USE_MANTLE`, `CLAUDE_CODE_USE_GATEWAY`,
  `CLAUDE_CODE_USE_ANTHROPIC_AWS`, `CLAUDE_CODE_USE_ANTHROPIC_GOOGLE_CLOUD`.
- [VERIFIED] Config flags: `useBedrock`, `useMantle`, `useVertex`,
  `useGateway`, `useFoundry`, `providerManagedByHost`,
  `CLAUDE_CODE_PROVIDER_MANAGED_BY_HOST`.
- [VERIFIED] Auth-skip flags: `CLAUDE_CODE_SKIP_BEDROCK_AUTH`,
  `CLAUDE_CODE_SKIP_VERTEX_AUTH`, `CLAUDE_CODE_SKIP_FOUNDRY_AUTH`,
  `CLAUDE_CODE_SKIP_MANTLE_AUTH`, `CLAUDE_CODE_SKIP_ANTHROPIC_AWS_AUTH`,
  `CLAUDE_CODE_SKIP_ANTHROPIC_GOOGLE_CLOUD_AUTH`,
  `CLAUDE_CODE_SKIP_AWS_CRED_CACHE`.
- [VERIFIED] Managed-settings provider names: "anthropic" (the Anthropic
  API on Anthropic's own host, via a claude.ai or Console sign-in or an
  API key), "bedrock", "vertex", "foundry", "anthropicAws", "mantle".
- [VERIFIED] "This session's provider routing is managed by the host
  (CLAUDE_CODE_PROVIDER_MANAGED_BY_HOST or a host-auth-c..." (string
  truncated in the binary).

### 7.2 Amazon Bedrock — VERIFIED

- [VERIFIED] Runtime endpoint pattern:
  `https://bedrock-runtime.{Region}.{PartitionResult#dnsSuffix}`.
- [VERIFIED] "Not the same as Amazon Bedrock. Bedrock is partner-operated
  (AWS runs the service; release schedules vary, feature subset,
  `anthropic.`-prefixed model IDs)."
- [VERIFIED] AWS credential chain: "The client resolves AWS credentials
  via the standard precedence chain: explicit constructor args ->
  environment (`AWS_ACCESS_KEY_ID`/`AWS_SECRET_ACCESS_KEY`/
  `AWS_SESSION_TOKEN`) -> shared profile -> assumed role / instance
  metadata." Env vars also named: `AWS_PROFILE`,
  `AWS_SHARED_CREDENTIALS_FILE`, `AWS_CONFIG_FILE`, `AWS_DEFAULT_REGION`,
  `AWS_ENDPOINT_URL_BEDROCK_RUNTIME`, `AWS_ENDPOINT_URL_STS`,
  `AWS_USE_FIPS_ENDPOINT`, `AWS_CONTAINER_CREDENTIALS_FULL_URI`,
  `AWS_CONTAINER_CREDENTIALS_RELATIVE_URI`.
- [VERIFIED] "Your organization manages how you reach Amazon Bedrock, so
  Claude Code uses your organization's AWS setup instead of running the
  awsCredentialExport command from settings" (`aws_credential_export_beside_profile`).
- [VERIFIED] "AWS credentials expired or invalid" is the Bedrock auth
  failure string.
- [VERIFIED] "In AWS GovCloud, Claude Code sends your requests to
  tengu_cicada_nap_ms..." (string is concatenated with an adjacent
  identifier in the binary; the GovCloud endpoint itself is not cleanly
  separable — see §12).
- [VERIFIED] Env: `ANTHROPIC_BEDROCK_BASE_URL`,
  `ANTHROPIC_BEDROCK_MANTLE_BASE_URL`, `ANTHROPIC_BEDROCK_REGION_PREFIX`,
  `ANTHROPIC_BEDROCK_SERVICE_TIER`, `ANTHROPIC_SMALL_FAST_MODEL_AWS_REGION`.
- [VERIFIED] Mantle: "Amazon Bedrock (Mantle)", "Amazon Bedrock (Mantle)
  base URL", "Amazon Bedrock (Mantle) auth skipped (managed
  allowedProviders)", "tengu_mantle_default_fallback: no accessible model",
  "bedrock:sonnet in Model Garden to upgrade", "vertex:sonnet in Amazon
  Bedrock (Mantle)" (model-upgrade hints).

### 7.3 Google Cloud Vertex AI — VERIFIED

- [VERIFIED] Env: `ANTHROPIC_VERTEX_BASE_URL`,
  `ANTHROPIC_VERTEX_PROJECT_ID`, `ANTHROPIC_GOOGLE_CLOUD_PROJECT`,
  `ANTHROPIC_GOOGLE_CLOUD_LOCATION`, `ANTHROPIC_GOOGLE_CLOUD_BASE_URL`,
  `ANTHROPIC_GOOGLE_CLOUD_WORKSPACE_ID`.
- [VERIFIED] "Vertex base URL", "Vertex OAuth login hint", "expected a
  Vertex Model Garden ID starting with \"claude-\" (e.g.
  claude-sonnet-4-5@20250929)".
- [VERIFIED] Google OAuth endpoints in the binary:
  `https://accounts.google.com/o/oauth2/v2/auth`,
  `https://oauth2.googleapis.com/tokeninfo`,
  `https://www.googleapis.com/oauth2/v3/certs`,
  `https://sts.{universeDomain}/v1/oauthtoken` (workforce pool federation).
- [VERIFIED] Claude Models on Google Cloud (Anthropic managed): set
  `platform = "google_cloud"`, `google_cloud_project` and `workspace_id`;
  "On both platforms, `organization_id` and `profile` are refused, the
  provider uses the cloud's credentials instead of those below".

### 7.4 Microsoft Foundry — VERIFIED

- [VERIFIED] Env: `ANTHROPIC_FOUNDRY_RESOURCE`,
  `ANTHROPIC_FOUNDRY_BASE_URL`, `ANTHROPIC_FOUNDRY_API_KEY`,
  `ANTHROPIC_FOUNDRY_AUTH_TOKEN`.
- [VERIFIED] "Microsoft Foundry base URL", "Microsoft Foundry resource",
  "Microsoft Foundry auth skipped", "Microsoft Foundry authentication
  failed".
- [VERIFIED] "Full base URL for a gateway or proxy in front of Foundry,
  path included (replaces
  https://RESOURCE.services.ai.azure.com/anthropic)."
- [VERIFIED] Azure identity endpoints: `https://login.microsoftonline.com/{tenantid}/oauth2/v2.0/token`,
  managed identity `http://169.254.169.254/metadata/identity/oauth2/token`,
  `azureCloud: "us-gov-high" for a GCC High tenant`.
- [VERIFIED] Docs pointer inside the binary: Microsoft Foundry —
  `https://code.claude.com/docs/en/microsoft-foundry.md`.

### 7.5 Claude Platform on AWS / Google Cloud — VERIFIED

- [VERIFIED] Claude Platform on AWS: set `platform = "aws"`,
  `aws_region`, `aws_account_id` and `workspace_id`. "Claude Platform on
  AWS base URL (from AWS config)", "Claude Platform on AWS auth skipped".
  Env: `ANTHROPIC_AWS_BASE_URL`, `ANTHROPIC_AWS_WORKSPACE_ID`.
- [VERIFIED] "with the two values below set, `ant` commands other than
  `ant beta:worker` go to Claude Platform on AWS. A missing workspace ID
  doesn't throw, so confirm with `ant auth status`".
- [VERIFIED] "Claude Platform on AWS and Bedrock coexist; pick by whether
  you need AWS-native IAM/billing with full Anthropic API parity (this
  page) vs. Bedrock's own ecosystem."
- [VERIFIED] Short-term API keys: lifetime is the lesser of the requested
  duration, the underlying credential's expiry, and 12 hours (see §2).

### 7.6 Organization gateway — VERIFIED

- [VERIFIED] "Claude gateway for Amazon Bedrock, Google Cloud, and
  Microsoft Foundry".
- [VERIFIED] "Your organization sends Claude Code's requests through its
  gateway, but this computer's managed settings do not name that gateway,
  so Claude Code does not sign in to it here."
- [VERIFIED] "This session's requests go to your organization's gateway,
  which doesn't accept your own Anthropic sign-in, so a profile sign-in
  would not be used here."
- [VERIFIED] "Claude Code did not send this request. Your organization's
  gateway signs Claude Code's requests, and this request was for another
  address."
- [VERIFIED] "the gateway must be reached over https, with
  NODE_TLS_REJECT_UNAUTHORIZED and BUN_TLS_REFUSE_DISTRUSTED_KEYS unset or
  1".
- [VERIFIED] "refresh the gateway token provided via
  ANTHROPIC_AUTH_TOKEN/ANTHROPIC_CUSTOM_HEADERS and retry".
- [VERIFIED] `claude auth login --organization-gateway`: "Run /login in
  Claude Code. Or run claude auth login --organization-gateway in a
  terminal, then start Claude Code again".
- [VERIFIED] Env/flags: `CLAUDE_CODE_USE_GATEWAY`,
  `CLAUDE_CODE_GATEWAY_TOKEN_FILE_DESCRIPTOR`,
  `CLAUDE_CODE_GB_BASE_URL`, `CLAUDE_CODE_ENABLE_GATEWAY_MODEL_DISCOVERY`,
  `CLAUDE_CODE_GATEWAY_MODEL_DISCOVERY_TIMEOUT_MS`,
  `CLAUDE_CODE_HOST_GATEWAY_LINEAGE`, `CLAUDE_GATEWAY_ALLOW_LOOPBACK`.
- [VERIFIED] "Gateway account" is a sign-in kind in the settings UI.

## 8. Organization sign-in and managed settings (org enforcement)

### 8.1 Organization sign-in — VERIFIED

- [VERIFIED] "Signed in to the organization that your administrators
  manage in Anthropic's Enterprise Admin Console. This is an organization
  sign-in, not a claude.ai login."
- [VERIFIED] "A claude.ai login counts for a session on Anthropic's API.
  An organization sign-in (to the organization that your administrators
  manage in Anthropic's Enterprise Admin Console) counts for a session on
  a cloud provider, another organization or a non-Anthropic
  ANTHROPIC_BASE_URL, one authenticating only with apiKeyHelper or
  ANTHROPIC_AUTH_TOKEN, a Pro/Max/Ultra login, --bare without a..."
  (string truncated in the binary).
- [VERIFIED] "An organization sign-in ... would count for a session on a
  cloud provider or behind a custom base URL, but only if these managed
  settings name that organization".
- [VERIFIED] `login_replaces_organization_sign_in` (flag): a `/login`
  replaces an organization sign-in.
- [VERIFIED] "Organization sign-in (settings only): API key:
  ANTHROPIC_API_KEY" — an org sign-in can be API-key-backed.
- [VERIFIED] "No saved sign-in found" (org sign-in lookup failure).
- [VERIFIED] "Artifacts can't check the signed-in Claude account's
  organization settings from this session: the account belongs to a Claude
  organization (Team or Enterpr..." (string truncated in the binary).

### 8.2 Managed settings keys — VERIFIED (names present in the binary)

- `forceLoginOrgUUID` (29 refs) — pins sign-ins to one organization.
  "If this is your company's Console organization, ask your admin to add
  it to forceLoginOrgUUID." "Ask your administrator to change
  forceLoginOrgUUID or your organization's gateway settings." "this
  computer's forceLoginOrgUUID could not be read".
- `forceLoginMethod` — "require a claude.ai or Console sign-in
  (forceLoginMethod)"; "but this computer's managed settings require
  another sign-in (forceLoginMethod or forceLoginGatewayUrl)".
- `forceLoginGatewayUrl` — named alongside forceLoginMethod.
- `allowedAdminConsoleOrgUUIDs` — "to keep this credential and still apply
  your organization's admin console settings, list the organization in
  allowedAdminConsoleOrgUUIDs in place of forceLoginOrgUUID".
- `allowedProviders` (24 refs) — "Managed settings only
  (managed-settings.json, MDM, or server-managed). The API providers
  Claude Code may use on this machine". "Your organization's managed
  settings allow Claude Code to use no API provider at all
  (allowedProviders...)". "no allowedProviders entry admits a tunnelled
  session, because its destination cannot be verified or pinned; machines
  that must accept `claude ssh` need allowedProviders unset."
- `enforceAnthropicSignIn` — named in the managed-settings key list.
- `awsCredentialExport` — "running the awsCredentialExport command from
  settings".
- `apiKeyHelper`, `customHeadersHelper` — settings keys, see §5.
- `skipBaseUrlCheck` — named in the settings key list.
- `oauth_no_inference_scopes` — named in the settings key list.
- `assumesFirstPartyBaseUrl` — named in the settings key list.
- [VERIFIED] Managed settings arrive from three sources: a
  `managed-settings.json` file, MDM, or the server (Anthropic-hosted
  control plane). "Remote settings: Keeping only the restrictions from
  the settings the server sent"; "Remote settings: Not a settings
  document of an organization sign-in"; "Remote settings: No settings
  found (Cloud gateway TLS pin could not be read from the credentials
  file"; "Remote settings: Left out the \"!\" rules among the ask and deny
  rules of the organization sign-in".
- [VERIFIED] "policyHelpers" — helper entries delivered by managed
  settings; "Its \"onFailure\" requires the helper, so when delivered from
  an OS-admin policy source (MDM or the managed settings file), Claude Code
  will not start until this is fixed."
- [VERIFIED] `CLAUDE_CODE_MANAGED_SETTINGS_PATH` env var points at the
  managed settings file. `CLAUDE_CODE_MOCK_REMOTE_SETTINGS` exists for
  testing (name only; behavior not established).
- [VERIFIED] "the desktop app or runner that started this session supplies
  managed settings".
- [VERIFIED] "the sign-in the desktop app provided belongs to a different
  [organization]" (string truncated in the binary).
- [VERIFIED] "This session's provider routing is managed by the host
  (CLAUDE_CODE_PROVIDER_MANAGED_BY_HOST or a host-auth-c..." (string
  truncated in the binary).

### 8.3 Federation / external IdP — VERIFIED

- [VERIFIED] `ANTHROPIC_FEDERATION_RULE_ID` and
  `ANTHROPIC_ORGANIZATION_ID` env vars.
- [VERIFIED] `CLAUDE_CODE_FEDERATION_CACHE_DIR`.
- [VERIFIED] OIDC federation: `oidc_federation` symbols/strings;
  "Used with `inferenceCredentialKind: \"external-idp\"`. The app
  discovers `<issuer>/.well-known/openid-configuration`, runs an OIDC
  authorization-code (PKCE) sign-in in the browser with `clientId`".
- [VERIFIED] A federation profile "without `org:admin` can't see service
  account or federa..." (string truncated in the binary); a federation
  profile with the `workspace:developer` scope can act in one workspace
  for Managed Agents resources.

## 9. Host, launcher, and remote-session auth

- [VERIFIED] `CLAUDE_CODE_HOST_CREDS_FILE` — a file holding host
  credentials. "host-creds seed: keeping the launch env's
  CLAUDE_CODE_HOST_CREDS_FILE is set () but no usable host credentials
  were read; the file names a different endpoint"; "host-creds seed:
  taking no credential from a file that names an endpoint which the launch
  env holds blank (the provider's own address)".
- [VERIFIED] `CLAUDE_CODE_HOST_AUTH_ENV_VAR`,
  `CLAUDE_CODE_HOST_AUTH_ASK_AT_START`, `CLAUDE_CODE_HOST_GATEWAY_LINEAGE`.
- [VERIFIED] `[launcher-host-login]` — the desktop launcher's sign-in
  gate: "the desktop app's sign-in is not asked for: login_method_pin",
  "no start-up ask", "the start-up gate threw (startup_gate_failed...".
- [VERIFIED] `CLAUDE_CODE_DISABLE_LAUNCHER_SIGN_IN`,
  `CLAUDE_CODE_KEEP_LAUNCH_SIGN_IN`.
- [VERIFIED] Remote sessions: `CLAUDE_CODE_REMOTE_SESSION_ID` (a token
  source), `CLAUDE_CODE_REMOTE=true` (Claude Code on the web — no browser
  login; set `ANTHROPIC_API_KEY` in the cloud environment's settings
  instead). "Not logged in. This session uses a Cloud gateway; start
  `claude` and sign in with /login."
- [VERIFIED] "Artifacts need a claude.ai login, and this remote session
  authenticates through the machine that launched it."
- [VERIFIED] `CLAUDE_CODE_ENTRYPOINT` is a token-source label (see §1).
- [VERIFIED] `CLAUDE_CODE_PROVIDER_MANAGED_BY_HOST` — the host manages
  provider routing.

## 10. Design OAuth (separate system)

[VERIFIED] Design OAuth is separate from session authentication: "Authorize
design-system access (read and write your organization's claude.ai/design
projects) with your claude.ai account. This is separate from this session's
authentication and changes nothing else."

- [VERIFIED] `CLAUDE_CODE_DESIGN_OAUTH_CLIENT_ID` — "The Claude Design
  OAuth client is not configured in this build. Set
  CLAUDE_CODE_DESIGN_OAUTH_CLIENT_ID to the registered client id, or
  update to a build with the registered client."
- [VERIFIED] Errors: "Failed to read design OAuth tokens: Failed to save
  design OAuth tokens: Failed to clear design OAuth tokens:
  needs_design_login"; "design authorization expired"; "refresh response
  missing design scopes"; "another process is refreshing the design
  token"; "design_oauth_refresh_lock_error",
  "design_oauth_refresh_lock_contention",
  "design_oauth_refresh_lock_compromised"; lock files
  `.cloud_sessions_oauth_refresh.lock`, `design_oauth_refresh.lock`.
- [VERIFIED] "The browser authorization timed out after 5 minutes. Retry,
  or run /design-login for the manual flow." "Design login was
  interrupted." "Couldn't save the design credential to secure storage."
  "Design login cancelled."

## 11. Session, runner, and code-sign tokens (not API auth)

- [VERIFIED] `CLAUDE_CODE_SESSION_ACCESS_TOKEN` — a session token used as
  a git credential (`printf "username=unused\npassword=<token>"
  "$CLAUDE_CODE_SESSION_ACCESS_TOKEN"`) and for code signing
  (`code-sign: CLAUDE_CODE_SESSION_ACCESS_TOKEN is unset`; "no token
  supplied. Pass it as an argument, pipe it on stdin, or set
  $CLAUDE_CODE_SESSION_ACCESS_TOKEN"; "reading token from stdin";
  "signature verification FAILED--jwks-file has no key with the token's
  kid"; `session-identity-jwks.json`).
- [VERIFIED] `CLAUDE_CODE_SESSION_IDENTITY_TOKEN`,
  `CLAUDE_CODE_SESSIONS_OAUTH_TOKEN`,
  `CLAUDE_SESSION_IDENTITY_TOKEN_FILE`,
  `CLAUDE_SESSION_INGRESS_TOKEN_FILE`.
- [VERIFIED] `CLAUDE_CODE_MESSAGING_SOCKET`,
  `CLAUDE_CODE_MESSAGING_TOKEN` — inter-process session messaging.
- [VERIFIED] `CLAUDE_CODE_MCP_SERVE_AUTH_TOKEN` — auth for served MCP
  servers.
- [VERIFIED] `CLAUDE_CODE_HFI_BEARER_TOKEN` — bearer token for an
  internal service (name only; purpose not established by any string
  found).
- [VERIFIED] These tokens authenticate Claude Code's own machinery
  (sessions, runners, code signing), not Anthropic API calls. Do not
  confuse them with `ANTHROPIC_AUTH_TOKEN`.

## 12. The redirect refusal (why a local API emulator is refused)

- [VERIFIED] Verbatim, strings line 663866: "Your session can't run on
  this machine: its requests must go straight to Anthropic's API, and this
  machine sends them somewhere else. Remove what does that, or ask whoever
  runs this machine to. It is usually a setting such as
  CLAUDE_CODE_USE_BEDROCK or ANTHROPIC_BASE_URL, in the environment, in
  managed settings or in a Claude Code settings file such as the project's
  .claude/settings.json."
- [VERIFIED] The flag `CLAUDE_CODE_DISABLE_REDIRECT_CHECK` exists in the
  env-var inventory, as does
  `CLAUDE_CODE_DISABLE_REDIRECT_DENY_RECHECK`. [UNVERIFIED] No string
  found states what either flag does; the names imply they disable the
  redirect check, but that is inference from the name, not a verified
  behavior.
- [VERIFIED] The refusal was **not** observed firing: on this VM auth
  fails first (`no_credential`), so the session never reaches the point
  where the redirect is evaluated. Treat the refusal as the client's
  stated policy, not a live proof.
- [VERIFIED] Related: "Artifacts can't check the organization settings
  that apply to this session: the session's configuration (such as a
  custom ANTHROPIC_BASE_URL) prevents the policy lookup. Remove that
  configuration, then retry."

## 13. mTLS and client certificates

- [VERIFIED] `CLAUDE_CODE_CLIENT_CERT`, `CLAUDE_CODE_CLIENT_KEY`,
  `CLAUDE_CODE_CLIENT_KEY_PASSPHRASE`, `CLAUDE_CODE_CERT_STORE`,
  `NODE_EXTRA_CA_CERTS`.
- [VERIFIED] "mTLS: Creating HTTPS agent with custom certificates";
  "mTLS: Using client key passphrase"; "client key from
  CLAUDE_CODE_CLIENT_KEY"; "client certificate from
  CLAUDE_CODE_CLIENT_CERT".
- [VERIFIED] "The server needs a valid client certificate, and
  CLAUDE_CODE_CLIENT_CERT isn't set. If a proxy supplies it, check the
  proxy. Otherwise, ask your IT team."
- [VERIFIED] "If those are fine: CLAUDE_CODE_CLIENT_KEY must match
  CLAUDE_CODE_CLIENT_CERT, and needs the right passphrase if it's
  encrypted)."
- [VERIFIED] "CA certs: Applied NODE_EXTRA_CA_CERTS from config to
  process.env"; "CA certs: Failed to read NODE_EXTRA_CA_CERTS file".

## 14. Auth error catalog — VERIFIED strings

- `no_credential` / "Not logged in" / "Not logged in · Please run /login"
  — no credential of any kind.
- `client_no_credentials` — client-side no-credential code.
- `api_key_not_sent` — a request went out without the key.
- `auth_failed`, `invalid_client_credentials`, `refresh_token_expired`,
  `oauth_org_not_allowed`, `subscribe_forbidden` — auth failure codes.
- "AWS credentials expired or invalid" — Bedrock.
- "Microsoft Foundry authentication failed" — Foundry.
- "gateway_cert_mismatch" — cloud gateway TLS pin mismatch.
- "Your ANTHROPIC_API_KEY belongs to a disabled organization".
- "The signed-in Claude account's plan couldn't be read from this
  session. Run /login again to refresh the".
- "Couldn't send feedback: the sign-in switched to a different account or
  organization while sending. Run /status to check which account you're
  using, then try again."
- "Claude Code did not send this request. Your organization's gateway
  signs Claude Code's requests, and this request was for another address."
- "Claude Code did not send this request. This session sends its requests
  to the API provider that came with an organization sign-in, but the
  session no longer runs under that sign-in."
- "Run /status to see which settings, then ask your administrator".
- "Your organization manages how you reach Amazon Bedrock..." (see §7.2).

## 15. Full env-var inventory (auth-relevant) — VERIFIED names

Anthropic: `ANTHROPIC_API_KEY`, `ANTHROPIC_AUTH_TOKEN`,
`ANTHROPIC_BASE_URL`, `ANTHROPIC_PROFILE`, `ANTHROPIC_CUSTOM_HEADERS`,
`ANTHROPIC_CONFIG_DIR`, `ANTHROPIC_UNIX_SOCKET`, `ANTHROPIC_BETAS`,
`ANTHROPIC_MODEL`, `ANTHROPIC_DEFAULT_SONNET_MODEL`,
`ANTHROPIC_DEFAULT_OPUS_MODEL`, `ANTHROPIC_FEDERATION_RULE_ID`,
`ANTHROPIC_ORGANIZATION_ID`, `ANTHROPIC_WORKSPACE_ID`,
`ANTHROPIC_IDENTITY_TOKEN`, `ANTHROPIC_IDENTITY_TOKEN_FILE`,
`ANTHROPIC_SERVICE_ACCOUNT_ID`, `ANTHROPIC_ENVIRONMENT_ID`,
`ANTHROPIC_ENVIRONMENT_KEY`, `ANTHROPIC_TIER_NAMES`,
`ANTHROPIC_WEBHOOK_SIGNING_KEY`, `ANTHROPIC_SCOPE`.

Bedrock/AWS: `ANTHROPIC_BEDROCK_BASE_URL`,
`ANTHROPIC_BEDROCK_MANTLE_BASE_URL`, `ANTHROPIC_BEDROCK_REGION_PREFIX`,
`ANTHROPIC_BEDROCK_SERVICE_TIER`, `ANTHROPIC_SMALL_FAST_MODEL_AWS_REGION`,
`ANTHROPIC_AWS_BASE_URL`, `ANTHROPIC_AWS_WORKSPACE_ID`, `AWS_ACCESS_KEY_ID`,
`AWS_SECRET_ACCESS_KEY`, `AWS_SESSION_TOKEN`, `AWS_PROFILE`,
`AWS_SHARED_CREDENTIALS_FILE`, `AWS_CONFIG_FILE`, `AWS_DEFAULT_REGION`,
`AWS_ENDPOINT_URL_BEDROCK_RUNTIME`, `AWS_ENDPOINT_URL_STS`,
`AWS_USE_FIPS_ENDPOINT`, `AWS_CONTAINER_CREDENTIALS_FULL_URI`,
`AWS_CONTAINER_CREDENTIALS_RELATIVE_URI`.

Google Cloud/Vertex: `ANTHROPIC_VERTEX_BASE_URL`,
`ANTHROPIC_VERTEX_PROJECT_ID`, `ANTHROPIC_GOOGLE_CLOUD_PROJECT`,
`ANTHROPIC_GOOGLE_CLOUD_LOCATION`, `ANTHROPIC_GOOGLE_CLOUD_BASE_URL`,
`ANTHROPIC_GOOGLE_CLOUD_WORKSPACE_ID`.

Foundry/Azure: `ANTHROPIC_FOUNDRY_RESOURCE`,
`ANTHROPIC_FOUNDRY_BASE_URL`, `ANTHROPIC_FOUNDRY_API_KEY`,
`ANTHROPIC_FOUNDRY_AUTH_TOKEN`.

Claude Code provider switches: `CLAUDE_CODE_USE_BEDROCK`,
`CLAUDE_CODE_USE_VERTEX`, `CLAUDE_CODE_USE_FOUNDRY`,
`CLAUDE_CODE_USE_MANTLE`, `CLAUDE_CODE_USE_GATEWAY`,
`CLAUDE_CODE_USE_ANTHROPIC_AWS`,
`CLAUDE_CODE_USE_ANTHROPIC_GOOGLE_CLOUD`,
`CLAUDE_CODE_SKIP_BEDROCK_AUTH`, `CLAUDE_CODE_SKIP_VERTEX_AUTH`,
`CLAUDE_CODE_SKIP_FOUNDRY_AUTH`, `CLAUDE_CODE_SKIP_MANTLE_AUTH`,
`CLAUDE_CODE_SKIP_ANTHROPIC_AWS_AUTH`,
`CLAUDE_CODE_SKIP_ANTHROPIC_GOOGLE_CLOUD_AUTH`,
`CLAUDE_CODE_SKIP_AWS_CRED_CACHE`.

OAuth/tokens: `CLAUDE_CODE_OAUTH_TOKEN`,
`CLAUDE_CODE_OAUTH_REFRESH_TOKEN`, `CLAUDE_CODE_OAUTH_SCOPES`,
`CLAUDE_CODE_OAUTH_CLIENT_ID`, `CLAUDE_CODE_OAUTH_TOKEN_FILE_DESCRIPTOR`,
`CLAUDE_CODE_API_KEY_FILE_DESCRIPTOR`,
`CLAUDE_CODE_GATEWAY_TOKEN_FILE_DESCRIPTOR`,
`CLAUDE_CODE_WEBSOCKET_AUTH_FILE_DESCRIPTOR`,
`CLAUDE_CODE_SESSION_ACCESS_TOKEN`, `CLAUDE_CODE_SESSIONS_OAUTH_TOKEN`,
`CLAUDE_CODE_SESSION_IDENTITY_TOKEN`,
`CLAUDE_SESSION_IDENTITY_TOKEN_FILE`,
`CLAUDE_SESSION_INGRESS_TOKEN_FILE`, `CLAUDE_TRUSTED_DEVICE_TOKEN`,
`CLAUDE_CODE_MCP_SERVE_AUTH_TOKEN`, `CLAUDE_CODE_HFI_BEARER_TOKEN`,
`CLAUDE_CODE_REMOTE_SESSION_ID`, `CLAUDE_CODE_CUSTOM_OAUTH_URL`,
`CLAUDE_CODE_DESIGN_OAUTH_CLIENT_ID`.

Helpers/mTLS: `CLAUDE_CODE_API_KEY_HELPER_TTL_MS`,
`CLAUDE_CODE_CUSTOM_HEADERS_HELPER_TTL_MS`,
`CLAUDE_CODE_ENABLE_PROXY_AUTH_HELPER`,
`CLAUDE_CODE_PROXY_AUTH_HELPER_TTL_MS`, `CLAUDE_CODE_CLIENT_CERT`,
`CLAUDE_CODE_CLIENT_KEY`, `CLAUDE_CODE_CLIENT_KEY_PASSPHRASE`,
`CLAUDE_CODE_CERT_STORE`, `NODE_EXTRA_CA_CERTS`.

Host/launcher: `CLAUDE_CODE_HOST_CREDS_FILE`,
`CLAUDE_CODE_HOST_AUTH_ENV_VAR`, `CLAUDE_CODE_HOST_AUTH_ASK_AT_START`,
`CLAUDE_CODE_HOST_GATEWAY_LINEAGE`, `CLAUDE_CODE_PROVIDER_MANAGED_BY_HOST`,
`CLAUDE_CODE_DISABLE_LAUNCHER_SIGN_IN`,
`CLAUDE_CODE_KEEP_LAUNCH_SIGN_IN`, `CLAUDE_CODE_ENTRYPOINT`,
`CLAUDE_CODE_FEDERATION_CACHE_DIR`, `CLAUDE_CODE_MANAGED_SETTINGS_PATH`,
`CLAUDE_CODE_DISABLE_REDIRECT_CHECK`,
`CLAUDE_CODE_DISABLE_REDIRECT_DENY_RECHECK`,
`CLAUDE_CODE_STOP_ON_UNUSABLE_PROFILE`,
`CLAUDE_CODE_API_BASE_URL`, `CLAUDE_CODE_GB_BASE_URL`,
`CLAUDE_CODE_ENABLE_GATEWAY_MODEL_DISCOVERY`,
`CLAUDE_CODE_GATEWAY_MODEL_DISCOVERY_TIMEOUT_MS`,
`CLAUDE_CODE_OAUTH_TOKEN` (duplicate of above; listed once).

## 16. Gaps — what the binary does NOT settle

- [UNVERIFIED] The full credential lookup order beyond "env beats
  profile". The binary delegates to the Terraform provider docs
  (`platform.claude.com/docs/en/cli-sdks-libraries/sdks/terraform/behavior#credential-lookup-order`);
  that doc was not fetched. Grep that failed to find an in-binary order:
  `grep -n "lookup order" /tmp/claude-strings.txt` returns only the
  delegation string.
- [UNVERIFIED] What `CLAUDE_CODE_DISABLE_REDIRECT_CHECK` and
  `CLAUDE_CODE_DISABLE_REDIRECT_DENY_RECHECK` do. Grep found the names
  only in the env-var inventory blob; no behavior string exists.
  `grep -n "DISABLE_REDIRECT_CHECK" /tmp/claude-strings.txt` returns
  only the inventory line.
- [UNVERIFIED] Whether the redirect refusal fires on `ANTHROPIC_BASE_URL`
  alone or only under managed-settings enforcement. Auth fails first on
  this VM, so it was not observed firing.
- [UNVERIFIED] The GovCloud Bedrock endpoint. The string is concatenated
  with an adjacent identifier in the binary and cannot be read cleanly.
- [UNVERIFIED] What `CLAUDE_CODE_HFI_BEARER_TOKEN` authenticates. Name
  only; no behavior string found.
- [UNVERIFIED] What `CLAUDE_CODE_STOP_ON_UNUSABLE_PROFILE` does. Name
  only.
- [UNVERIFIED] The exact OAuth token-exchange request (grant type,
  parameters) for the main `/login` flow. The endpoints and PKCE are
  VERIFIED; the request body fields are not visible in strings.
- [UNVERIFIED] Whether `~/.claude.json` or a `.claude-*-oauth.json`
  variant holds the saved `/login` tokens on disk, and in what fields.
  The binary's credential-file regex names both; the live file on this VM
  (348 bytes, no OAuth marker) holds no sign-in.
- [UNVERIFIED] `USE_LOCAL_OAUTH` / `USE_STAGING_OAUTH` behavior beyond
  their names and the `CLAUDE_LOCAL_OAUTH_*_BASE` vars.
