# Guards and Policy — Claude Code 2.1.341

Scope: every guard, refusal, and policy enforcement in how Claude Code
2.1.341 (built 2026-12-09T15:37:43Z) communicates with Anthropic — the
redirect refusal, managed settings, org enforcement, server-side safeguards,
permission modes, policy blocks, API refusal and error strings, rate-limit
and overage handling.

## Method and provenance

- Binary: `/usr/lib/node_modules/@anthropic-ai/claude-code/bin/claude.exe`
  (ELF 64-bit, 300,528,488 bytes, not stripped).
- Strings: `/tmp/claude-strings.txt` (2,035,971 lines), extracted with
  `strings`. Symbols: `/tmp/claude-nm.txt`, `/tmp/claude-nm-dynamic.txt`
  (1,257 lines each).
- Every claim is tagged `[VERIFIED]` (the string is in the binary) or
  `[UNVERIFIED]` (inferred, or from docs — the doc is named). A guard is
  reported in one of two states: **string present** (the refusal text/code
  exists in the binary) or **observed firing** (seen live on this VM).
- Observation status: exactly one guard was observed firing live —
  `no_credential` (parent turn: `ANTHROPIC_BASE_URL=http://127.0.0.1:9
  claude -p "hi"` returned
  `{"api_error":"no_credential","result":"Not logged in · Please run
  /login"}`). [VERIFIED] Every other guard in this file is **string
  present, firing not observed** on this VM. Auth is checked before any
  request is sent, so most server-side refusals cannot fire here without a
  key or a login.
- No credential values are printed anywhere in this file. Names only.
  [VERIFIED]

## 1. The redirect refusal — the centerpiece

The binary contains, verbatim [VERIFIED]:

> "Your session can't run on this machine: its requests must go straight to Anthropic's API, and this machine sends them somewhere else. Remove what does that, or ask whoever runs this machine to. It is usually a setting such as CLAUDE_CODE_USE_BEDROCK or ANTHROPIC_BASE_URL, in the environment, in managed settings or in a Claude Code settings file such as the project's .claude/settings.json."

- Binary location: the string sits at file offsets 100725590 and 104322204
  (two copies). [VERIFIED] Why two copies is [UNVERIFIED] — plausibly the
  string table appears twice in the bundle (bundle + snapshot); the binary
  gives no label for either copy.
- Trigger, as named in the string itself: `CLAUDE_CODE_USE_BEDROCK`,
  `ANTHROPIC_BASE_URL`, managed settings, or a project's
  `.claude/settings.json` diverting requests away from Anthropic's API.
  [VERIFIED]
- Status: **string present, firing not observed**. [VERIFIED] The live run
  with `ANTHROPIC_BASE_URL=http://127.0.0.1:9` failed at auth
  (`no_credential`) before any request, so the guard never evaluated.
- Companion strings that enforce the same policy [VERIFIED]:
  - "Nothing was sent: ANTHROPIC_BASE_URL (see /status) was changed from
    what Claude Code started with. It usually comes from the "env" block of
    a settings file. Remove it there, then exit and run claude --resume. If
    you resume before removing it, this session" (truncated in the string
    table).
  - "Remote settings: API key not sent: ANTHROPIC_BASE_URL is not an
    Anthropic host"
  - "Artifacts can't check the organization settings that apply to this
    session: the session's configuration (such as a custom
    ANTHROPIC_BASE_URL) prevents the policy lookup. Remove that
    configuration, then retry."
  - "This machine's managed settings require a sign-in to Anthropic for
    each Claude Code session"
  - "this machine is set up for, so a gateway, a custom endpoint, or a
    project's provider, credential or model settings aren't allowed. Remove
    the setting, such as ANTHROPIC_BASE_URL, from wherever it's set, or ask
    whoever runs this machine to."
  - "the managed allowedProviders list does not hold" (a provider switch
    outside the managed list; see §2).
  - "[tether] ANTHROPIC_BASE_URL names a host other than the Anthropic API.
    Message Threads stays off for the rest of this session. Each request
    sends the whole conversation."
  - "not available: the active profile's base_url is not the Anthropic API
    host" / "not available with a custom ANTHROPIC_BASE_URL"
  - "not available in hermetic remote sessions"
  - "Assume_first_party_base_url" and `assume_first_party_base_url`
    (the flag that asserts the base URL is first-party; its exact
    evaluation was not recovered — see §11).
  - "the same settings set ANTHROPIC_BASE_URL to another host. Claude
    Desktop uses its own address instead, so it ignores this model"

## 2. Managed settings and org enforcement

### 2.1 The policy gate that refuses a message

- `organizationsLoadGate` refuses a message with
  `terminal_reason turn_setup_failed`, which has no `system:init`. The
  refusal carries `startup_timing.policy_answer`, described as: "a value of
  system:init's startup_timing.policy_answer, sent under the same
  conditions as that field. A string, since new values can be added. Only
  on the error result written when organizationsLoadGate refuses a message
  (terminal_reason turn_setup_failed), which has no system:init."
  [VERIFIED]
- Related gate strings [VERIFIED]: `tengu_org_config_gate_shadow`,
  `tengu_org_policy_denied`, `settings_ineligible_reason`,
  `registerVerdict`, `deniedUnderForcedAsk`, `hardBlockUnder`,
  `onCacheMissonFailOpenVerdict`, `verdictAbsentUnderHipaaRecord`,
  `org_denied`, `org_denied_no_remedy` ("A bundled MCP server needs setup
  before it can start. Select its plugin in /plugin's Installed tab and
  choose Configure." is the adjacent text; the code itself is
  `org_denied`).

### 2.2 allowedProviders — the provider allowlist

- `allowedProviders` is the managed-settings list of API providers the
  machine may use. [VERIFIED] The sign-in refusal taxonomy [VERIFIED]:
  - "org_pin_api_key_conflict: managed settings pin a first-party or Cloud
    gateway sign-in, and an Anthropic API key or auth token is configured
    instead."
  - "provider_not_allowed: managed settings list the API providers this
    machine may use (allowedProviders), and the session is set up for one
    that is not listed."
  - "org_verify_failed: the sign-in's organization could not be verified
    against the pin (network, or a revoked token)."
  - "org_pin_mismatch: the sign-in belongs to an organization the pin does
    not allow."
  - "managed_settings_invalid: managed policy settings could not be read,
    the pin names no organization, or managed model settings (deniedModels,
    or an availableModels list matched exactly) block the" (truncated).
- Enforcement strings [VERIFIED]:
  - "This computer's managed settings (allowedProviders) don't include the
    Anthropic API. In your browser, choose the organization that your
    administrators manage in Anthropic's Enterprise Admin Console."
  - "Login blocked: this machine's managed settings do not permit signing
    in to the Anthropic API here (allowedProviders), or the policy could
    not be read. Run claude auth login from a terminal for details."
  - "Login blocked: this machine's managed settings policy could not be
    satisfied or verified. Run claude auth login from a terminal for
    details."
  - "Login blocked: signing in to Console without an API key is not
    available on this machine. Choose another way to sign in."
  - "The refused sign-in could not be fully undone: this machine's previous
    sign-in state could not be confirmed restored, and the refused sign-in
    was revoked. Sign in again (claude auth login, or /login)."
  - "no allowedProviders entry admits a tunnelled session, because its
    destination cannot be verified or pinned; machines that must accept
    `claude ssh` need allowedProviders unset."
  - "inference.baseUrl (the allowedProviders list that applies on this
    computer does not admit that address; it needs customEndpoint, and this
    exact address in this computer's managed settings)"
  - "inference.baseUrl (the allowedProviders list that applies on this
    computer does not admit that address; it compares addresses character
    by character)"
  - "under allowedProviders, a gateway sign-in is admitted only for
    forceLoginGatewayUrl or an ANTHROPIC_BASE_URL pinned in a managed env
    block this machine can vouch for"
  - "add "anthropic" to allowedProviders to permit it."
  - "Providers does not list " but allowedProviders does not list
    "customEndpoint"; add it or remove the env entry."
  - "allowedProviders" rejected / "strictPluginOnlyCustomization" rejected:
    "allowedProviders" (settings-file validation rejections).
  - "The hook's request to the model was stopped because of this session's
    sign-in or the allowedProviders setting. Try the call once more. If
    it's blocked again, tell the user. They or their administrator may need
    to fix any sign-in or provider setting at fault, then restart Claude
    Code."
- Precedence [VERIFIED]: "arrays union, except fallbackModel, the
  restriction allowlists allowedMcpServers, allowedProviders,
  availableModels, strictKnownMarketplaces and allowedChannelPlugins, and
  sandbox.credentials.awsPairs and sandbox.ripgrep (the highest source that
  sets one owns it whole)". The auth pins are "forceLoginOrgUUID,
  forceLoginMethod, forceLoginGatewayUrl and gatewayInternalNetworks,
  allowNestedModelAccessUnderForceLogin, the credential helpers
  apiKeyHelper, awsAuthRefresh, awsCredentialExport, gcpAuthRefresh,
  otelHeadersHelper and proxyAuthHelper, modelPicker,
  permissions.defaultMode, parentSettingsBehavior and the policyHelper
  configuration (env keeps" (truncated).
- Managed-settings transport [VERIFIED]: the client sends an
  `x-claude-code-managed-settings-checksum` header; `managed_settings`
  is fetched from a settings endpoint and the CLI "blocks startup until
  remote managed settings are freshly fetched, and exits if the fetch
  fails" when set in managed settings. `parentManagedSettingsInvalid`,
  `parentOrganizationSettings`, `managedSettingsTruncated`
  ("managed_settings.settings_truncated"), `managedRereadGaveUp`,
  `managedFileReads`, `managedFileProtections`, `managedDocumentLinks`,
  `managedReadHook`, `managedRulesOnly`, `managedSourcesBehavior`,
  `managedSettingsInInitialize`, `managedSettingsForbidUnattendedServing`.

### 2.3 forceLogin pins — org sign-in enforcement

- `forceLoginOrgUUID`, `forceLoginMethod`, `forceLoginGatewayUrl`,
  `gatewayInternalNetworks`, `allowNestedModelAccessUnderForceLogin`,
  `forceLoginOrgUUIDList`, `allowedAdminConsoleOrgUUIDs`. [VERIFIED]
- "Ask your IT administrator to name the gateway in this computer's
  managed settings (forceLoginGatewayUrl), then start Claude Code again."
  [VERIFIED]
- "Claude Code did not send this request. Your organization sends Claude
  Code's requests through its gateway, which you haven't signed in to Run
  /login to sign in to it," [VERIFIED]
- "this machine's managed settings do not name it as the organization's
  gateway (forceLoginGatewayUrl)." [VERIFIED]
- "session uses your organization's credential at its gateway, but this
  computer's managed settings require another sign-in (forceLoginMethod or
  forceLoginGatewayUrl). Ask your administrator to change those settings or
  your organization's gateway settings." [VERIFIED]
- "where first-party traffic goes (ANTHROPIC_BASE_URL, a gateway sign-in)
  is honored only when the same managed source pins it in "env" (or
  forceLoginGatewayUrl), and a claude ssh tunnel into the machine is
  refused." [VERIFIED]
- "because managed settings on this machine require the gateway sign-in
  (forceLoginMethod "gateway" / forceLoginGatewayUrl)." [VERIFIED]
- "if it does not offer the organization, a forceLoginMethod or
  forceLoginGatewayUrl setting may require a different sign-in method: ask
  your administrator" [VERIFIED]
- "first remove the forceLoginMethod or forceLoginGatewayUrl setting that
  requires a different sign-in method, or ask your administrator"
  [VERIFIED]
- "Console sign-in (forceLoginMethod) Remove it, or ask your
  administrator" [VERIFIED]
- "This session sends requests to" / "This session is set up for the the
  managed allowedProviders list does not hold" (truncated fragments of the
  session-startup policy notice). [VERIFIED]

### 2.4 Model allow/deny lists

- `deniedModels`, `availableModels`, `deniedModelsOverrides`,
  `unavailableModels`, `availableModelsMatch`, `enforceAvailableModels`,
  `modelOverrides`, `org_model_default`, `admin_switch`,
  `modelCatalogUrl`. [VERIFIED]
- "managed settings (deniedModels or an exact-match availableModels) block
  the default model" [VERIFIED]
- "the policy source is fixed) and every model it could fall back to"
  (fragment: model fallback is also gated by the policy source).
  [VERIFIED]
- `set_model` refusal codes (control-plane, verbatim — see §5.2).

### 2.5 Sandbox and network allow/deny

- `sandbox.filesystem.denyWrite`, `sandbox.filesystem.allowWrite`,
  `sandbox.network.deniedDomains`, `deniedHosts`, `reblocked_domains`,
  `sandbox.credentials.awsPairs`, `sandbox.ripgrep`. [VERIFIED]
- "Command patterns (Bash permission-rule syntax) for commands to run
  outside the sandbox. An entry takes a call out of the sandbox only when
  every command in the call matches an entry: in a Bash pipe or a chain
  such as `a && b`, each part n" (truncated). [VERIFIED]
- `managedMcpServersOnly`, `allowManagedMcpServersOnly`,
  `managedMcpServersUnreadable`, `deniedMcpServers`, `allowManagedModsOnly`,
  `allowManagedHooksOnly`, `allowManagedPermissionRulesOnly`,
  `managedRulesOnly`, `disableCommandPluginSources`,
  `disableBundledSkills`, `disableSkillShellExecution`,
  `disableClaudeAiConnectors`, `disableSideloadFlags`,
  `strictKnownMarketplaces`, `strictPluginOnlyCustomization`.
  [VERIFIED]
- "enterprise managed settings allow only managed permission rules"
  [VERIFIED]

### 2.6 Experimental betas disabled by org policy

Three verbatim variants [VERIFIED]:

- "SDK betas dropped: experimental betas are disabled by your
  organization's policy"
- "ANTHROPIC_BETAS: 'ANTHROPIC_BETAS ignored: experimental betas are
  disabled by your organization's policy'"
- "anthropic-beta ignored: experimental betas are disabled by your
  organization's policy"
- "CLAUDE_CODE_EXTRA_BODY ignored: experimental betas are disabled by your
  organization's policy"
- "CLAUDE_CODE_EXTRA_BODY env var must be a JSON object, but was given"
  (parse failure of the extra-body env var). [VERIFIED]
- "CLAUDE_CODE_EXTRA_BODY thread: dropped. Only Claude Code itself sets
  that field." [VERIFIED]
- Effect: "is generally available; the header is not sent" (the beta is
  dropped, not an error). [VERIFIED]
- Also: `experimental_betas_disabled` is a telemetry field, and "every
  other experimental Claude Code beta stays suppressed. OS-level Claude
  Code managed settings that keep that suppression or turn
  `ENABLE_TOOL_SEARCH` off still win" (tool-search beta gating).
  [VERIFIED]

### 2.7 Org identity, federation, and sign-in shape

- `anthropic-organization-id` header, `x-claude-code-agent-id`,
  `x-anthropic-additional-protection`, `ANTHROPIC_ORGANIZATION_ID`,
  `ANTHROPIC_FEDERATION_RULE_ID`, `ANTHROPIC_PROFILE`,
  `ANTHROPIC_WORKSPACE_ID`, `ANTHROPIC_SERVICE_ACCOUNT_ID`. [VERIFIED]
- "This session's API access is set up by the ANTHROPIC_FEDERATION_RULE_ID
  / ANTHROPIC_ORGANIZATION_ID environment variables" [VERIFIED]
- "In a pipeline, use a Workload Identity Federation profile, selected
  with `ANTHROPIC_PROFILE`. Don't use the federation environment variables
  (`ANTHROPIC_FEDERATION_RULE_ID` and the others) in its place: they fail
  where the API accepts an identity token only once, as on GitHub Actions
  by default" [VERIFIED]
- "oidc_federation config requires organization_id (set
  ANTHROPIC_ORGANIZATION_ID or config.organization_id)" [VERIFIED]
- `wif_credential_error`, `api_request_wif_exchange_401`. [VERIFIED]
- `allowed_email_domains`, `stored_login_organization_uuid`,
  `login_replaces_organization_sign_in`, `organizationUuidoauthTokenFromFd`,
  `hostAuthIsOrgSignIn`, `organizationGatewaySignedIn`,
  `profileOrganization`, `organizationUUID`, `organizationRole`,
  `organizationAwsValuesForRequests`, `organization_restrictions_due`,
  `organizationInstallsNow`, `organizationAsk`,
  `organizationPluginDirs`, `organizationPluginKeys`,
  `pluginsRequiredByOrganization`. [VERIFIED]
- "The signed-in Claude account's plan couldn't be read from this session.
  Run /login again to refresh the signed-in account, then retry."
  [VERIFIED]
- "Not logged in to Anthropic. Sessions use this organization's cloud
  provider if it sets one." [VERIFIED]
- "Organization sign-in: ended. Claude Code sessions won't start. Not
  logged in. The Profile line above says what to do." [VERIFIED]
- "Not logged in, so this conversation can't be resumed. Log in to the
  organization it's from with claude auth login or /login, then resume
  it." [VERIFIED]

## 3. Server-side safeguards (classifier review)

### 3.1 The proxy rule — the load-bearing string

Verbatim [VERIFIED]:

> "A model response came without its result, so actions that need it are refused. Something on your network may be removing it. A proxy or gateway on the way to the model API must pass the anthropic-beta header, the safeguards field of the request, and the safeguard_results field of the response unchanged. See https://code.claude.com/docs/en/permission-modes#server-side-classifier-review"

- Binary location: file offsets 101875580 and 112959331 (two copies).
  [VERIFIED]
- Consequence when the result is missing: "[server-classifier] a completed
  response carried no classification result (no safeguard_results);
  assuming something on the path to the API dropped it, so auto mode
  classifies locally for the rest of this session" [VERIFIED]
- The check itself is a first-class API call:
  `POST /v1/messages/evaluate_safeguards`. [VERIFIED] Its outcome values
  include `dropped_on_route` ("a response came with no result of the
  check"), `refused_by_api` ("any other refusal of the check that carried
  the API's request id"), `not_served` ("the server said that it does not
  run the check for this session"). [VERIFIED] "Both only where sessions
  use Anthropic's API, directly or through ANTHROPIC_BASE_URL."
  [VERIFIED]

### 3.2 The classifier machinery

- Request/response fields: `safeguards` (request), `safeguard_results`
  (response), `safeguards_markers`, `safeguard_fallback_by_category`,
  `safeguard_fallback_notices`. [VERIFIED]
- Client-side classifier state [VERIFIED]: `serverClassifierRequest`,
  `serverClassifierResults`, `serverClassifierInputRewrite`,
  `serverClassifierReviewLeftBehind`, `serverClassifierRewrite`,
  `serverClassifierNoVerdict`, `serverClassifierShadowEnabled`,
  `serverClassifierFallbackChoice`, `serverClassifierOffReason`,
  `serverClassifierRole`, `serverClassifierContextWithheld`,
  `serverClassifierOwnInputRewritten`, `advisor_result`,
  `advisor_redacted_result`, `advisorDeferred`, `advisor_capability_rank`,
  `advisorActive`, `safeguard_results` (adjacent to `onStreamFailed` in the
  symbol run; `safeguard_resultsonStreamFailed` is concatenation, not a
  field name).
- Classifier names and dates [VERIFIED]: `dangerous_tool_use`,
  `classifier_tool_calls`, `safeguards.\d+\.(?:dangerous_tool_use\.)?classifier_tool_calls`,
  `dangerous-tool-use-2026-09-03`, `dangerous_tool_use_20261015`,
  `auto-mode-classifier-2026-07-16`,
  `evaluate-safeguards-2026-11-21-grffcm`,
  `server-side-fallback-2026-06-01`, `thinking-display-updates-2026-08-18`,
  `request_tags_refused`, `program_use_case_stamps_v1`, `task_budgets`.
- "serverClassifierReviewLeftBehind", "serverClassifierInputRewritten",
  "noteRewriteCause", "isVoidedByAnotherCall", "inputsAsRun",
  "noteRewrittenCall", "callsAtGate", "siblingNoteCause", "byLocalCode",
  "pluginSteered", "localDenialTracking", "modeWhereGuardDidNotStart"
  [VERIFIED] — the client tracks when the server rewrote its input, when
  a review was left behind, and when a local denial fired instead.

### 3.3 The refusal fallback — what the user sees

- Fallback markers [VERIFIED]: `x-cc-fallback-trigger`,
  `x-is-refusal-fallback`, `x-cc-original-request-id`,
  `x-cc-fallback-latched-by`, `x-cc-thread-turn`,
  `x-cc-compaction-request`, `x-claude-code-route-final-answer`.
- User-facing messages, verbatim [VERIFIED]:
  - "This model's safeguards flagged this message. This sometimes happens
    with safe, normal conversations."
  - "Our intentionally broad safeguards allow us to deliver more
    capabilities faster, but can sometimes flag legitimate cybersecurity
    work." (Variants exist for biology tasks and for "legitimate coding and
    cybersecurity tasks".)
  - "Claude's safeguards flagged this message and stopped the reply"
  - "'s safeguards flagged this message
    (https://www.anthropic.com/legal/aup). This sometimes happens with safe,
    normal conversations. can't help with this. Start a new session to
    continue."
  - ", because safeguards flagged an image in it
    (https://www.anthropic.com/legal/aup). Safeguards sometimes flag
    harmless images."
  - "For a legitimate task you can start a new agent with a clearer prompt
    that asks for no more than it needs. The safeguards judge the content,
    so the same content reworded is likely to be stopped too."
  - "How to reword it:" (the client offers rewording guidance after a
    flag).
  - "switch models with /model, or use . We're working to improve our
    safeguards" (truncated; the model-switch escape is offered).
  - "To hand off work, ask for a summary of what was done and what's
    left."
- Docs the client points at [VERIFIED]:
  - `https://code.claude.com/docs/en/errors#safeguards-flagged-a-request-for-claudes-reasoning--as-uidwgdl`
  - `https://code.claude.com/docs/en/permission-modes#server-side-classifier-review`
  - `https://support.claude.com/en/articles/14604842-real-time-cyber-safeguards-on-claude`
  - `https://support.claude.com/en/articles/15363606` (refusal fallback)
  - `https://support.claude.com/en/articles/16049681`
  - `https://www.anthropic.com/legal/aup`
- Fallback latch [VERIFIED]: `servedRefusalNoticeReported`, `latchedAt`,
  `persistedLatchInEffect`, `safeguard_fallback_notices`,
  `message_left_out`, `generic_model_label`, `servedRefusalRoute`,
  `effortSetAsideByHold`, `refusalFallbackModelLane`,
  `fallbackCreditIsRefusalToken`, `reportHttpFailure`. A flagged message
  latches the fallback for the session; the client records it and routes
  later turns accordingly.
- Counting [VERIFIED]: the client counts refusal events, not calls — "one
  call can add a refusal answered on a fallback model and then that model's
  own refusal" — and counts: "a model call outside the query pipeline
  (e.g. the permission classifier, token counting) is not counted at all";
  counted stops include "an organization's data-loss-prevention denial
  (api_error dlp_request_denied), a block by a cloud provider's own
  guardrail, an advisor's refusal inside a reply that ends normally", and
  "where the build can recognise it (public builds cannot), a server-side
  safety monitor's block (api_error safety_monitor_blocked)".

### 3.4 DLP, safety monitor, regime refusals

- `api_error:dlp_request_denied` — "an organization's data-loss-prevention
  denial". [VERIFIED] "Absent when the response had no body or the body had
  no type, for a connection error, on a frame that Claude Code builds
  itself, and on dlp_request_denied: if its body said overloaded_error, a
  host could send again a request that must not be sent again."
  [VERIFIED]
- `api_error:safety_monitor_blocked` — server-side safety monitor block.
  [VERIFIED]
- `api_request_dlp_denied`, `api_request_regime_features_refused`,
  `api_request_hook_denied` — client-side error codes for the same family.
  [VERIFIED]
- `dlp_request_denied` also appears in the connection/delivery outcome
  enum alongside `network_edge_blocked`, `login_replaces_organization_sign_in`,
  `oauth_refresh_store_refused`, `named_profile_unusable`, `still_running`,
  `not_received`, `transport_error`, `host_restarted`, `dropped`,
  `unreachable`, `host_withdrawn`, `timed_out`, `host_unresponsive`,
  `host_gone`, `stalled_unsent`. [VERIFIED] The enum's own name was not
  recovered in this pass — see §11.

## 4. Rate limits and overage

### 4.1 The unified limiter — response headers

The server reports a unified rate limit in response headers, all present
as strings [VERIFIED]:

- `anthropic-ratelimit-requests-remaining`, `anthropic-ratelimit-tokens-reset`
- `anthropic-ratelimit-unified-status`, `anthropic-ratelimit-unified-reset`,
  `anthropic-ratelimit-unified-fallback`, `anthropic-ratelimit-unified-upgrade-paths`
- `anthropic-ratelimit-unified-overage-status`,
  `anthropic-ratelimit-unified-overage-reset`,
  `anthropic-ratelimit-unified-overage-utilization`,
  `anthropic-ratelimit-unified-overage-period`,
  `anthropic-ratelimit-unified-overage-scope`,
  `anthropic-ratelimit-unified-overage-disabled-reason`,
  `anthropic-ratelimit-unified-overage-surpassed-threshold`,
  `anthropic-ratelimit-unified-overage-daily-cap-paused`,
  `anthropic-ratelimit-unified-overage-group`,
  `anthropic-ratelimit-unified-overage-in-use`,
  `anthropic-ratelimit-unified-overage-period-channel-utilization`,
  `anthropic-ratelimit-unified-overage-period-monthly-utilization`
- `anthropic-ratelimit-unified-grace-status`,
  `anthropic-ratelimit-unified-grace-5h-utilization`,
  `anthropic-ratelimit-unified-grace-7d-utilization`,
  `anthropic-ratelimit-unified-grace-5h-reset`,
  `anthropic-ratelimit-unified-grace-7d-reset`

### 4.2 Windows, grace, and group pools

- "Per-window usage for the session (5-hour), weekly (7-day), and
  overage-included weekly (per-model bucket; present only for accounts
  whose responses carry that window)" [VERIFIED]
- "Side calls, and responses with no `anthropic-ratelimit-unified-status`
  (the limiter did not run), are not read. A refused request's 429 is not
  read either, so while requests are refused the last value persists: still
  expire any UI derived from this field via resetsAt." [VERIFIED]
- "overflow (nothing will be cut off). Stays true at hard exhaustion
  (status rejected); combine with status instead of reading this field
  alone as "still usable"." [VERIFIED]
- "Which spend limit blocked the request when it is not the member's own
  cap: 'group_pool' means a pooled group budget shared by the member's
  team is used up (the denial otherwise looks like the member's own monthly
  cap). Absent on a plain member denial and from older CLIs." [VERIFIED]
- Client tracking state [VERIFIED]: `extractQuotaStatusFromHeaders`,
  `overageResetsAt`, `overageStatus`, `replaceUsageCreditsRequired`,
  `unifiedRateLimitFallbackAvailable`, `surpassedThreshold`,
  `weekly_resets_at`, `overagePeriodMonthly`, `overagePeriodChannel`,
  `canUserPurchaseCredits`, `hasExtraUsageEnabled`, `noteExtraUsage`,
  `applyWindowReadings`, `recordSeenWindows`, `observe`, `deriveTrackedLimits`,
  `currentWindows`, `statusChanged`, `emitStatusChange`,
  `creditsExhaustedNotifiedThisTurn`, `paidBy`, `overagePeriodChannel`,
  `rateLimitGracePaidBy`, `overagePeriodMonthly`,
  `user_rate_limit_tier`, `organization_rate_limit_tier`.
- Spend-limit taxonomy [VERIFIED]: `spend_limit_reached`,
  `used_credits`, `monthly_limit`, `free_dollars`, `ended_promo_credits`,
  `member_zero_credit_limit`, `seat_tier_level_disabled`,
  `group_zero_credit_limit`, `org_service_level_disabled`,
  `overage_not_provisioned`, `out_of_credits`,
  `no_limits_configured`, `sent_once_oversized`, `sent_once_mislabeled`.
- User notices [VERIFIED]: "Now using usage credits for checkpoint; don't
  start subagents or long work.", "Now using your usage allocation",
  `tengu_rate_limit_promo_notices`.

### 4.3 Retry algorithm — verbatim code

The retry classifier, recovered verbatim from the binary [VERIFIED]:

> "const transient = status === 429 || status === 529 || (status >= 500 && status < 600) || ['rate_limit_error', 'overloaded_error', 'api_error', 'timeout_error'].includes(type); if (!transient || attempt >= tries - 1) throw e; const delay = Math.min(60_000, 1000 * 2 ** attempt) * (0.5 + Math.random());"

- So: 429, 529, any 5xx, and the four error types are retried; everything
  else throws immediately. Delay is exponential backoff capped at 60s with
  ±50% jitter. [VERIFIED]
- `Retry-After` / `retry-after` is parsed as a unique header (HTTP/1.1 and
  HTTP/2 header tables both list it). [VERIFIED]
- Retry-after-too-long [VERIFIED]: `x-cc-retry-after-too-long`,
  `tengu_api_retry_after_too_long`, `api_request_retry_after_too_long`.
- Retry knobs (env vars) [VERIFIED]: `CLAUDE_CODE_MAX_RETRIES`,
  `CLAUDE_CODE_OVERLOADED_RETRY_BASE_DELAY_MS`,
  `CLAUDE_CODE_OVERLOADED_RETRY_MAX_DELAY_MS`,
  `CLAUDE_CODE_OVERLOADED_RETRY_MAX_WAIT_MS`,
  `CLAUDE_CODE_NONSTREAMING_TIMEOUT_RETRIES`,
  `CLAUDE_CODE_RETRY_WATCHDOG_MAX_SUBAGENT_MODEL_LIMIT_WAIT_MS`,
  `CLAUDE_CODE_RETRY_WATCHDOG_END_AT_ADMIN_LIMIT`,
  `CLAUDE_CODE_RETRY_WATCHDOG_MAX_USAGE_LIMIT_WAIT_MS`,
  `CLAUDE_CODE_RETRY_WATCHDOG_MAX_WAIT_MS`, `CLAUDE_CODE_MAX_TURNS`,
  `CLAUDE_CODE_MAX_CONTEXT_TOKENS`, `CLAUDE_CODE_MAX_OUTPUT_TOKENS`.
- "max_retries_clamp_warning" and "CLAUDE_CODE_MAX_RETRIES=" appear with
  the `ccs_front_*` log fields. [VERIFIED]
- Overload handling [VERIFIED]: `api_request_overload_repeated`,
  `api_request_overload_background_dropped`,
  `tengu_api_529_background_dropped`, `tengu_api_persistent_retry_wait`,
  `api_request_no_response_exhausted`, `api_request_attempts_exhausted`,
  `api_request_last_resort_fallback`, "Not sent: no API attempts left",
  `api_request_nonstreaming_timeout_exhausted`.
- Error-type passthrough [VERIFIED]: "The error.type of the response body
  for this API error, such as rate_limit_error, overloaded_error or
  invalid_request_error, copied through when it is an identifier
  (^[a-z][a-z0-9_]{0,63}$) and dropped otherwise. Where it is present, a
  host can read the class here and need not work it out from" (truncated).
- Other rate-limit surfaces [VERIFIED]: `rate_limit_event`,
  `rate_limit_info`, `rate_limit_headers`, `rate_limit_repeats`,
  `rate_limit_empty`, `rate_limit_fill`, `server_unavailable_rate_limited`,
  `http_429`, `plugin_content_scan_rate_limited`,
  `ccs_container_stop_request_after_rate_limit`,
  `bridge_rate_limit_forward`, `bridge_rate_limit_attach_recheck`,
  `publish_rate_limited`, `workflow_rate_limit_wait`.

## 5. The refusal taxonomies

### 5.1 terminal_reason — the turn outcome enum

Verbatim run from the binary [VERIFIED]:

> "completed tool_deferred image_error model_error blocking_limit stop_hook_prevented aborted_streaming aborted_tools malformed_tool_use_exhausted prompt_too_long rapid_refill_breaker api_error profile_base_url_mismatch unsupported_subscription sandboxed_entrypoint unpinned_gateway claude_tag hermetic_remote_session host_gateway_not_accepted third_party_provider restrictions_from_the_worker custom_base_url hybrid_yields_to_device_policy no_auth hybrid_credential_set_aside profile_base_url_mismatch oauth_no_inference_scope unsupported_subscription sandboxed_entrypoint unpinned_gateway claude_tag hermetic_remote_session host_gateway_not_accepted third_party_provider prosumer_oauth restrictions_from_the_worker custom_base_url no_auth automode-blocked automode-parsing-error permission-rule automode-unavailable user-rejected cancelled interrupted tool_call user_message non_user_message skills_discovered assistant_text turn_ended tool_result guidance_loaded"

The same run also lists, in a second context [VERIFIED]:
"completed tool_deferred image_error model_error blocking_limit stop_hook_prevented aborted_streaming aborted_tools malformed_tool_use_exhausted prompt_too_long rapid_refill_breaker api_error profile_base_url_mismatch unsupported_subscription sandboxed_entrypoint unpinned_gateway claude_tag hermetic_remote_session host_gateway_not_accepted third_party_provider restrictions_from_the_worker custom_base_url hybrid_yields_to_device_policy no_auth hybrid_credential_set_aside profile_base_url_mismatch oauth_no_inference_scope unsupported_subscription sandboxed_entrypoint unpinned_gateway host_gateway_not_accepted third_party_provider prosumer_oauth"

- `rapid_refill_breaker_tripped` is the auto-compact breaker:
  `tengu_auto_compact_rapid_refill_breaker`,
  `compact_auto_rapid_refill_breaker`. [VERIFIED]
- `prompt_too_long` variants [VERIFIED]: `held_turn_prompt_too_long`
  ("Auto mode cannot check code that contains a \\uXXXX escape. This is
  not a judgment that the action is unsafe, so don't rework the action to
  get around it. Try this action again once, as-is. If it is denied the
  same way ag" — truncated), `compact_prompt_too_long`,
  `compact_partial_prompt_too_long`, `tengu_hook_prompt_too_long_retry`,
  `adopt_cron_prompt_too_long`, `max_tokens overflow adjustment made no
  progress` (adjacent; the max-tokens overflow retry).
- `safety_stops` / `safety_stop` is a telemetry field; `safetyStopRecorded`
  and `spendRecorded` are adjacent session counters. [VERIFIED]

### 5.2 Control-plane refusal enums — verbatim

**set_model** [VERIFIED]:

> "set_model: invalid_request, catalog_unknown (not shaped like a model id), not_found (the API serves no such model), restricted_by_org, unavailable_for_account, not_offered (this build does not offer it; `error` names the Claude Code version it requires only when its catalog row states one above this build), alias_1m_disabled (CLAUDE_CODE_DISABLE_1M_CONTEXT), alias_1m_unsupported, blocked_by_hook (also when the model kept changing while the hooks ran, which a retry may get past), hooks_unchecked and hooks_unchecked_plugin_not_loaded (sent only by older builds, where a managed plugin that failed to load refused the switch), check_failed (the API settled nothing about the model and no finer code fits, which includes every failure at the re-check of a remembered refusal; a retry may pass), check_unreachable (the API settled nothing because no usable answer came: the connection failed, none came within the deadline, or one came after the account changed; a retry may pass), check_server_error (the API settled nothing because it answered with a 408 or a 5xx; a retry may pass, but a 5xx of a gateway whose body relays a refusal of the model has this code too), check_rejected (the API answered with an error no retry or sign-in clears), credits_required (a 429 whose body carries that error_code, and nothing clears it by itself), rate_limit (any other 429, even a usage-credits refusal that has no such code or that clears by itself), auth_failed (sign in again), oauth_org_not_allowed (the API does not allow OAuth for this organization or seat, for its plan, subscription, seat or a block; that says nothing about the model, and a retry or a new sign-in to the same organization does not clear it), model_not_current, verdict_pending (from older builds only; not a refusal: the outcome follows as a system/informational message), internal_error (the switch may or may not have applied)."

- `model_not_current` detail [VERIFIED]: "ehaves_as mapping points at
  another model is a different model. If the session's model is another
  model, the request fails with error_code 'model_not_current' and changes
  nothing. The request also fails that way while the session's records of
  its model disagree. A fallback that changes the session's model can cause
  that state until its turn ends, or longe" (truncated). Also: "del setting
  is 'opusplan', 'opusplan[1m]' or 'haiku' runs a different model in plan
  mode. For such a session the request always fails with
  'model_not_current'."
- **apply_flag_settings** [VERIFIED]: "rarely internal_error, and
  verdict_pending from older builds."
- **set_permission_mode** [VERIFIED]: "invalid_mode, bypass_restricted,
  bypass_disabled, bypass_not_launched, and for auto auto_mode_settings,
  auto_mode_circuit_breaker, auto_mode_fast_mode, auto_mode_model or
  auto_mode_unavailable."
- **update_settings** [VERIFIED]: "invalid_effort_level (effortLevel is a
  string that names no level that this build knows, and "auto" is one only
  where the session offers it; nothing was written)."
- **remote_control** (a failed enable whose cause the bridge reported)
  [VERIFIED]: "remote_control_auth (sign in again), remote_control_terminal,
  remote_control_ended_elsewhere, remote_control_policy_disabled, for the
  rollout gate, whose `error` is the generic text, remote_control_flags_disabled
  (feature flags are off in this process, and the check that admits a paid
  plan without them did not admit this session)."
- **force_login_method_refused** [VERIFIED]: "Invalid
  set_chrome_browser_hints: force_login_method_refused"

### 5.3 api_error: values seen in the binary

`api_error:` appears 15 times [VERIFIED]. Values recovered:
`account_on_hold`, `overloaded`, `server_error`, `billing_error`,
`model_not_found`, `authentication_failed`, `verification_required`,
`unknown`, `max_output_tokens`, `cloud_credential_error`,
`oauth_org_not_allowed`, `rate_limit`. [VERIFIED]
- "api_error:overloaded", "api_error:server_error",
  "api_error:authentication_failed", "api_error:model_not_found",
  "api_error:billing_error", "api_error:verification_required",
  "api_error:unknown", "api_error:max_output_tokens",
  "api_error:account_on_hold", "api_error:cloud_credential_error".
  [VERIFIED]
- "api_error: status= retry_in=" and "api_error: status=" fragments show
  the client logs API status with a retry-in. [VERIFIED]
- `apiErrorStatus`, `apiErrorCode` are the client-side fields.
  [VERIFIED]

### 5.4 api_request_* — the client-side request failure enum

One long run, verbatim in sequence [VERIFIED]:
"api_request_retry_exhausted", "is not available to this account. Ask your
cloud admin to enable it, or choose another model.", "still_down",
"OAuthAccountOnHoldError", "api_request_non_retryable", "other_failure",
"api_request_host_auth_exhausted", "api_request_oauth_refresh_store_refused",
"api_request_oauth_refresh_disk_full", "model not available to this
account", "api_request_nonstreaming_timeout_exhausted", "callback_aborted",
"api_request_host_managed_auth_fail", "api_request_oauth_refresh_lock_timeout",
"api_request_oauth_refresh_exhausted", "api_request_verification_required",
"model_access_refused", "api_request_api_key_helper_auth_exhausted",
"api_request_account_on_hold", "tengu_api_529_background_dropped",
"api_request_custom_auth_header_refused", "api_request_api_key_helper_failed",
"api_request_ccr_auth_exhausted", "OAuthRefreshStoreRefusedError",
"api_request_regime_features_refused", "api_request_dlp_denied",
"tengu_api_persistent_retry_wait", "api_request_aws_sign_in_failed",
"api_request_overload_background_dropped", "api_request_overload_repeated",
"api_request_hook_denied", "api_request_attempts_exhausted",
"api_request_aws_auth_exhausted", "api_request_wif_exchange_401",
"api_request_last_resort_fallback", "api_request_no_response_exhausted",
"cloud_refused_twice", "no_bearer".
- OAuth refresh failure messages, verbatim [VERIFIED]:
  - "OAuth access token could not be refreshed: can't save to the macOS
    Keychain. Unlock it, run claude outside any sandbox, retry, or sign in
    again"
  - "OAuth access token could not be refreshed: the disk that holds the
    Claude Code config directory, or the disk quota on it, is full; delete
    files you no longer need on that disk and try again"
  - "api_request_oauth_refresh_lock_timeout"
  - "The refresh token in CLAUDE_CODE_OAUTH_REFRESH_TOKEN was used for this
    attempt and cannot be used again; issue a new one to retry."
- "Your sign-in was not accepted. Run `claude auth login` (or /login in a
  local session), then try again." [VERIFIED]
- "code_credits_required" [VERIFIED]
- Other members of the same family [VERIFIED]: `token_revoked`,
  `network_edge_blocked`, `request_too_large`, `hook_denied`,
  `system_role_misplaced`, `wif_credential_error`,
  `cloud_credential_error`, `api_request_host_managed_auth_fail`,
  `api_request_host_auth_exhausted`, `api_request_oauth_refresh_store_refused`,
  `api_request_oauth_refresh_disk_full`.

## 6. Permission modes and local denials

### 6.1 set_permission_mode and bypass

- `set_permission_mode` errors (see §5.2): `invalid_mode`,
  `bypass_restricted`, `bypass_disabled`, `bypass_not_launched`,
  `auto_mode_settings`, `auto_mode_circuit_breaker`, `auto_mode_fast_mode`,
  `auto_mode_model`, `auto_mode_unavailable`. [VERIFIED]
- "bypassPermissions is refused until a set_permission_mode with
  answers_bypass_switch_back. Beside bypass_auto_offer, nothing is held
  until a yes. Only in answer to offersBypassSwitchBack or keepsBypassHeld."
  [VERIFIED]
- "Claude Code started it in auto instead, or holds bypassPermissions
  again (keepsBypassHeld)." [VERIFIED]
- "Never wait for a person to answer a tool permission prompt: a call that
  would prompt is denied at once, the model" (truncated; the
  no-interactive-approval behavior). [VERIFIED]
- `permission_denials` — "lists them with auto_mode_unchecked. Kept out of
  the public types so that 'errors' in result still narrows to
  SDKResultError." [VERIFIED] "Why is_error is true although result has
  the final assistant text: some actions did not run because auto mode
  could not check them." [VERIFIED]
- "Permission for this tool use was denied: it requires interactive
  approval" [VERIFIED]
- "Auto mode couldn't check this action, so it needs your approval"
  [VERIFIED]
- "Latest blocked action: permission check crashed; tool declares a
  fail-closed posture" [VERIFIED]
- "permission check failed and its fail-closed posture could not be
  determined" [VERIFIED]
- "[server-classifier] no usable verdict for
  tengu_auto_mode_unavailable_stop responses in a row; stopping the
  responses in a row, so" (truncated; auto mode stops after repeated
  unusable classifier verdicts). [VERIFIED]
- "auto mode classifies locally for the rest of this session" (fallback
  when the server classification is missing — see §3.1). [VERIFIED]
- `automode-blocked`, `automode-parsing-error`, `automode-unavailable`,
  `user-rejected`, `cancelled`, `interrupted`, `tool_call`,
  `user_message`, `non_user_message`, `skills_discovered`,
  `assistant_text`, `turn_ended`, `tool_result`, `guidance_loaded`.
  [VERIFIED]
- `permission-rule` (the local rule kind in the terminal_reason run) and
  `permission_deny_instead_of_prompting`, `permission_check_crashed`.
  [VERIFIED]

### 6.2 Permission rules — editing and sources

- `claude edit-permission-rules` reads one JSON edit from stdin; "it is
  run by the VS Code extension, not by hand". [VERIFIED]
- "rules must be an array of 1 to 100 strings" / "rule must be a
  non-empty string of at most 10000 characters" / "the edit is not a valid
  permission-rule edit" / "rules from this source cannot be removed here
  (removable sources: op must be one of: add, remove, compose, check
  destination must be one of: enterprise managed settings allow only
  managed permission rules" (fragments). [VERIFIED]
- Local enforcement strings [VERIFIED]: `deniedByPermissionRules`,
  `denied_by_policy`, `denied_by_session_read_deny`, `session_deny_rules`,
  `blockedPath`, `startHeldByPolicy`, `matchedAskRule`,
  `decisionReasonType`, `scopeStates`, `checkPermissions`,
  `hookAskFloorReason`, `ownChecksNotAllowed`, `standsInUnderHookAsk`,
  `checkIncom` (truncated), `hookBlockedFiles`, `barredRuns`, `suspicion`,
  `denied_by_policy`, `serverObjects`, `anthropic/requiresUserInteraction`,
  `refused_not_entitled`, `requester-refuses-inbound`,
  `user_rejected_action`, `deniedUnderForcedAsk`, `hardBlockUnder`,
  `refusedByCaller`, `withEditResult`, `tooLargeFromTokens`,
  `ownCallDirectory`, `deniedHostsamazon-bedrock-guardrailConfig`,
  `permissions.defaultMode`, `per_command_deny_materialize_failed`,
  `auto_mode_soft_deny_rule_count`, `refuse_under_other_rules`,
  `refuse_missing_target_if_usage_limited`, `denyMatchNames`,
  `verifySkillRolloutGateLatch`, `refusedReservedSkillNames`,
  `blocked_tainted`, `blocked_no_verdict`, `blocked_auth_token_env`,
  `blocked_restriction`, `blocked_cache_miss`, `blocked_scopeless_oauth`,
  `blocked_api_key_helper`, `blocked_unsettled`, `blocked_due` (see §8
  for the credential taints).
- "This action needs a person's approval, because an automatic safety
  check couldn't review it." [VERIFIED]
- "Your organization requires approval for this tool" [VERIFIED]
- "An upload from a subagent can't be approved here. Upload the file from
  the main conversation, or ask the user to choose it in their browser
  themselves." [VERIFIED]
- "In this session Claude in Chrome can be used only by calling its tools
  from a script, not through Monitor or a hook." [VERIFIED]
- Hooks as a denial surface [VERIFIED]: `stop_hook_prevented`,
  `blocking_limit`, `hook_stopped`, `hook_denied`,
  "compact_blocked_by_hook", "hook_request_held_back",
  "compact_not_needed_at_blocking_limit", "hook_forwarding_not_ready:
  internal_error; retry", "the hook could not check it. The hook's request
  to the model was stopped because of this session's sign-in or the
  allowedProviders setting." (see §2.2), "hooks modules not loaded until
  workspace trust is accepted", "the repository-trust answer hook threw:
  Permission dialog failed: Permission dispatcher unmounted".

## 7. Provider selection and gateway guards

### 7.1 Third-party providers

- Provider switches [VERIFIED]: `CLAUDE_CODE_USE_BEDROCK`,
  `CLAUDE_CODE_USE_VERTEX`, `CLAUDE_CODE_USE_FOUNDRY`,
  `CLAUDE_CODE_USE_MANTLE`, `CLAUDE_CODE_USE_GATEWAY`,
  `CLAUDE_CODE_USE_ANTHROPIC_AWS`, `CLAUDE_CODE_USE_ANTHROPIC_GOOGLE_CLOUD`.
- "Claude Code is configured for a third-party model provider here, so it
  does not call the Anthropic API. Run this command without the provider
  settings (such as CLAUDE_CODE_USE_BEDROCK or CLAUDE_CODE_USE_VERTEX)"
  [VERIFIED]
- "not set up: the session's model provider is not Anthropic's own API
  (CLAUDE_CODE_USE_BEDROCK, another provider's switch or a gateway), and
  the built-in gh sends its requests to Anthropic" [VERIFIED]
- "this runner's environment selects a model provider other than
  Anthropic's own API (CLAUDE_CODE_USE_BEDROCK, another provider's switch
  or a gateway), and the built-in gh sends its requests to Anthropic"
  [VERIFIED]
- Provider help text [VERIFIED]: "Amazon Bedrock: set CLAUDE_CODE_USE_BEDROCK=1
  with AWS credentials (https://code.claude.com/docs/en/amazon-bedrock)",
  "Microsoft Foundry: set CLAUDE_CODE_USE_FOUNDRY=1
  (https://code.claude.com/docs/en/microsoft-foundry)", "Google Vertex AI:
  set CLAUDE_CODE_USE_VERTEX=1 with Google Cloud credentials
  (https://code.claude.com/docs/en/google-vertex-ai)", "Claude Platform on
  AWS: set CLAUDE_CODE_USE_ANTHROPIC_AWS=1
  (https://code.claude.com/docs/en/claude-platform-on-aws)".
- Per-provider base URLs [VERIFIED]: `ANTHROPIC_BEDROCK_BASE_URL`
  ("To route Bedrock through a gateway for a fleet, pin
  ANTHROPIC_BEDROCK_BASE_URL there (it is what the clients use, ahead of an
  endpoint_url in ~/.aws/config, which this list does not judge)"),
  `ANTHROPIC_BEDROCK_MANTLE_BASE_URL`, `ANTHROPIC_BEDROCK_REGION_PREFIX`,
  `ANTHROPIC_BEDROCK_SERVICE_TIER`, `ANTHROPIC_VERTEX_BASE_URL`,
  `ANTHROPIC_FOUNDRY_BASE_URL` ("ANTHROPIC_FOUNDRY_RESOURCE is set but
  allowedProviders does not list "customEndpoint"; add it"),
  `ANTHROPIC_FOUNDRY_RESOURCE` ("a bare name, 64 letters, digits and
  hyphens, not starting or ending with a hyphen, such as my-resource), not
  a URL or host name. To use a full URL, set ANTHROPIC_FOUNDRY_BASE_URL
  instead."), `ANTHROPIC_GOOGLE_CLOUD_BASE_URL`,
  `ANTHROPIC_GOOGLE_CLOUD_LOCATION`, `ANTHROPIC_GOOGLE_CLOUD_PROJECT`,
  `ANTHROPIC_GOOGLE_CLOUD_WORKSPACE_ID`, `ANTHROPIC_AWS_BASE_URL`,
  `ANTHROPIC_AWS_WORKSPACE_ID`, `ANTHROPIC_SMALL_FAST_MODEL_AWS_REGION`,
  `ANTHROPIC_UNIX_SOCKET`, `ANTHROPIC_VERTEX_PROJECT_ID`.

### 7.2 Gateway mode

- `CLAUDE_CODE_USE_GATEWAY` requires `ANTHROPIC_BASE_URL` plus
  `ANTHROPIC_AUTH_TOKEN`. [VERIFIED]
- "CLAUDE_CODE_USE_GATEWAY is set but ANTHROPIC_BASE_URL is invalid"
  [VERIFIED]
- "ANTHROPIC_BASE_URL is missing" / "no ANTHROPIC_AUTH_TOKEN and no token
  on a gateway descriptor / snapshot" [VERIFIED]
- "ANTHROPIC_BASE_URL must name a gateway, set at the start and unchanged
  since, with no other provider selected and no ANTHROPIC_UNIX_SOCKET"
  [VERIFIED]
- "ANTHROPIC_AUTH_TOKEN was set after the start, so it is not the
  launcher's own. Look for what sets it: the managed settings' env, or a
  plugin" [VERIFIED]
- "CLAUDE_CODE_USE_GATEWAY is on, and the managed settings that a gateway
  serves come only with a token that the launcher hands over. Have the
  launcher export the token and not ask for this helper" [VERIFIED]
- "CLAUDE_CODE_USE_GATEWAY is on, and in gateway mode no helper is run. Do
  not ask for this helper there" [VERIFIED]
- "CLAUDE_CODE_USE_GATEWAY is set but the credential hand-off file is still
  locked by another process (an antivirus scan?). Try again."
  [VERIFIED]
- "gateway_set_aside", "tengu_bg_gateway_lost", "gateway_unconfirmed",
  "gatewaySignInCredential" [VERIFIED]
- "No LLM gateway: session stopped. No model request was sent."
  [VERIFIED]
- "moves your other sessions to the gateway too, open ones included, with
  what was said in them" [VERIFIED]
- "your gateway's variables (e.g. ANTHROPIC_BASE_URL)" [VERIFIED]
- "the start lacks CLAUDE_CODE_PROVIDER_MANAGED_BY_HOST or
  CLAUDE_CODE_HOST_AUTH_ENV_VAR" [VERIFIED]
- "CLAUDE_CODE_SDK_HAS_HOST_AUTH_REFRESH was set at the start, so
  ANTHROPIC_AUTH_TOKEN counts as a host's own." [VERIFIED]
- "the gateway must be reached over https, with
  NODE_TLS_REJECT_UNAUTHORIZED a" (truncated). [VERIFIED]
- "Set it in ~/.claude/settings.json or managed settings instead." (for a
  host-managed credential) [VERIFIED]
- Gateway sign-in refusal enum [VERIFIED]: `gatewaySignInRefusal`,
  `gatewayOverruled`, `enterpriseGateway`, `safety_monitor_blocked`,
  `claude_code_version_too_old`, `AUTH_HEADER_REJECTED`,
  `HEADERS_HELPER_AUTH_REJECTED`, `dlp_request_denied`, `claudeai-proxy`,
  `CLI_OWNED_BEARER_REJECTED`, `ERR_TLS_HANDSHAKE_TIMEOUT`,
  `ERR_HTTP_REQUEST_TIMEOUT`, `user_config`, `503`, `504`, `500`.
- "the gateway that this computer's managed settings name" / "Claude
  Desktop's gateway is not an accepted source of managed settings on this
  machine (not the gateway" (truncated). [VERIFIED]
- "[gatewayDiscovery] skipped: no credential (ANTHROPIC_AUTH_TOKEN,
  apiKeyHelper, or API key)" / "[gatewayDiscovery] cached ANTHROPIC_BASE_URL
  is unset" / "[gatewayDiscovery] 0 usable models after filter
  /v1/models?limit=1000" / "[gatewayDiscovery] ANTHROPIC_BASE_URL is a
  first-party host" / "[gatewayDiscovery] skipped: apiKeyHelper requires
  workspace trust" / "[gatewayDiscovery] skipped: the address is the
  gateway of an organization sign-in" [VERIFIED]
- "in gateway mode no helper is run" (see above); "Set any other value in
  ~/.claude/settings.json or managed settings; in a remote or Cowork
  session, only in the environment" (for CLAUDE_CODE_USE_GATEWAY).
  [VERIFIED]

## 8. Auth credential guards

### 8.1 API key authentication disabled by the org

Verbatim [VERIFIED]:

- "Your organization has disabled API key authentication Unset the
  apiKeyHelper setting and run /login to sign in with your claude.ai
  account"
- "Your organization has disabled API key authentication Unset
  ANTHROPIC_API_KEY and run /login to sign in with your claude.ai account"
- "Your organization has disabled API key authentication Sign in again
  with your claude.ai account"
- "Your ANTHROPIC_API_KEY belongs to a disabled organization Unset the
  environment variable to use your subscription instead" / "Your
  ANTHROPIC_API_KEY belongs to a disabled organization Update or unset the
  environment variable"
- "ANTHROPIC_API_KEY not used here turn on "Use custom API key" in
  /config"

### 8.2 Credential precedence and taints

- "An exported `ANTHROPIC_API_KEY` or `ANTHROPIC_AUTH_TOKEN` silently
  beats every profile, unless the block sets `profile`." (Terraform
  provider docs, embedded in the binary.) [VERIFIED — quoted from the
  embedded docs text, not from Anthropic's live docs]
- "Anthropic auth is strictly ANTHROPIC_API_KEY or apiKeyHelper via
  --settings (OAuth and keychain are never read)" — under
  `CLAUDE_CODE_SIMPLE` / `--bare`. [VERIFIED]
- "a key in that platform's secret store, or Workload Identity Federation"
  (credential placement guidance embedded in the binary). [VERIFIED]
- "Never take a login code, a key or a token through this chat. Never open,
  print or copy anything in the sign-in s" (truncated; the binary's own
  instruction to the agent about credentials). [VERIFIED]
- "ANTHROPIC_CUSTOM_HEADERS holds an authorization or x-api-key line. Take
  that line out in the launcher" [VERIFIED]
- "Invalid X-Api-Key header value from ANTHROPIC_API_KEY" /
  "Invalid Authorization header value from ANTHROPIC_AUTH_TOKEN" /
  "Invalid request header name: the HTTP runtime does not accept it" /
  "Invalid request header value: Invalid X-Api-Key header value from
  CLAUDE_AGENT_SDK_CLIENT_APP" [VERIFIED]
- "Invalid ANTHROPIC_CUSTOM_HEADERS Fix the environment variable"
  [VERIFIED]
- "ANTHROPIC_CUSTOM_HEADERS holds a Host line, ALL_PROXY is the only proxy
  variable (set HTTPS_PROXY), or ANTHROPIC_BASE_URL or the profile's
  base_url isn't just https://" ([Bootstrap] partial answer note).
  [VERIFIED]
- apiKeyHelper [VERIFIED]:
  - "Your apiKeyHelper script is failing This usually means you need to
    re-authenticate with your provider Run /status to see the script's
    error output"
  - "apiKeyHelper is taking a while"
  - "Error getting API key from apiKeyHelper"
  - "apiKeyHelper is not run, though the launcher asked for it"
  - "The launcher asked for apiKeyHelper, so that gives this session's
    token, and the one that the launcher exported is not used."
  - "launcher_api_key_helper:not_judged — Whether apiKeyHelper is run could
    not be judged: a reader of the token that the launcher exported gets it
    as it lies, and a request may still fail on the same error."
  - "api_key_helper_not_claimable: the API key comes from a helper that the
    project names, which a parked process does not run; start this session
    cold"
  - "policy_has_api_key_helper"
  - "apiKeyHelper requires workspace trust" (gatewayDiscovery skip reason)
  - "apiKeyHelper is not run, though the launcher asked for it: t" (truncated)
- Credential taints (session blocked until settled) [VERIFIED]:
  `blocked_tainted`, `blocked_no_verdict`, `blocked_auth_token_env`,
  `blocked_restriction`, `blocked_cache_miss`, `blocked_scopeless_oauth`,
  `blocked_api_key_helper`, `blocked_unsettled`, `owed_taints_clean`.
- "ANTHROPIC_PROFILE unusable" / "ANTHROPIC_PROFILE stays as it is" /
  "Claude Code didn't start this sign-in, and nothing on this computer
  changed. This sign-in creates an API key, which Claude Code won't use
  while ANTHROPIC_PROFILE stays as it is" [VERIFIED]
- "is set, so this session is using are set, so this session is using ,
  which does not support" (truncated credential-conflict notice).
  [VERIFIED]

### 8.3 Not-logged-in states

- Live, observed on this VM [VERIFIED]: `{"api_error":"no_credential",
  "result":"Not logged in · Please run /login"}` — the only guard in this
  file observed firing.
- Other verbatim strings [VERIFIED]:
  - "Not logged in Please run /login"
  - "Not logged in Run /status for details"
  - "Not logged in run /login"
  - "Not logged in. This session uses a Cloud gateway; start `claude` and
    sign in with /login."
  - "Not logged in to Anthropic. Sessions use this organization's cloud
    provider if it sets one."
  - "Not logged in. Run claude auth login to authenticate."
  - "Couldn't log out:" (truncated)
  - "Not signed in to gateway /login"
  - "No usable connection /status"
  - "Not logged in, so this conversation can't be resumed."
  - "couldn't copy while selecting for native copy to tmux buffer paste
    with prefix + ]" is unrelated noise — excluded.
  - "Organization sign-in (settings only): API key: ANTHROPIC_API_KEY"
  - "Organization sign-in: ended. Claude Code sessions won't start."
  - "Not logged in. The Profile line above says what to do."
  - "Couldn't authenticate try again, or run /compact"
  - "agent_no_credential" / "agent_credential_refused" (cloud relay
    credential refusals) [VERIFIED]
  - "client_no_credentials" / "refused_credential" /
    "unavailable_credential_refresh" (MCP/transport credential outcomes)
    [VERIFIED]

## 9. MCP and connector policy

- `POLICY_BLOCKED` — "an MCP allow or deny list refuses the entry". The
  full string [VERIFIED]: "A code for each server in errors whose failure
  has one: the values of McpServerStatus.error_code, POLICY_BLOCKED (an MCP
  allow or deny list refuses the entry) and CONNECTOR_LIST_UNREAD (the
  claude.ai connector list has not been read, so the MCP allow and deny
  lists could not judge the entry). Absent over a transport that stores
  it" (truncated).
- `CLAUDEAI_CONNECTOR_POLICY_BLOCKED`, `CLIENT_REGISTRATION_UNAVAILABLE`.
  [VERIFIED]
- "Can't authenticate MCP servers while no terminal is attached to this
  background session. Attach to it and try again." [VERIFIED]
- "MCP verb refused" / "MCP verb failed" [VERIFIED]
- "MCP_REQUIRED_KEY_ABSENT" [VERIFIED]
- `deniedMcpServers`, `allowManagedMcpServersOnly`,
  `managedMcpServersUnreadable`, `managedMcpServersOnly`. [VERIFIED]
- "hooks modules not loaded until workspace trust is accepted"
  [VERIFIED]
- "A bundled MCP server needs setup before it can start. Select its plugin
  in /plugin's Installed tab and choose Configure." [VERIFIED]
- `mcp_oauth_refresh_issuer_echo_denied`,
  `mcp_oauth_refresh_issuer_echo_mismatch`, `dcr_rejected`, `dcr_failed`,
  `sdk_auth_failed`, "Issuer mismatch in authorization server metadata",
  "Server returned non-standard error code: legacy_path_fallback",
  "Path-aware auth server discovery failed: rfc9728_chain", "RFC 9728
  discovery failed, fallin" (truncated). [VERIFIED]
- "tengu_mcp_oauth_issuer_echo_mismatch", "network_failed",
  "metadata_discovery_failed". [VERIFIED]

## 10. What objdump / nm could and could not settle

- `nm` on the binary: 1,257 lines, and the symbols are Bun/V8 runtime
  internals (e.g. `_ZN2v85Array7IterateE...`, `dl_iterate_phdr`). A grep
  for guard/policy/safeguard/rate/retry/oauth/managed/org_config/permission
  across `/tmp/claude-nm.txt` returns only V8 symbols — no Claude Code
  application symbols at all. [VERIFIED] The app logic is embedded JS
  compiled to bytecode inside a Bun single executable; there is no
  application symbol table to disassemble against. Function-level
  attribution of any guard via objdump is therefore not possible from the
  symbol table.
- `nm -D` (dynamic symbols): 1,257 lines; a grep for curl/ssl/http/fetch
  returns nothing — the binary does not dynamically link libcurl or
  libssl. TLS and HTTP are static inside the executable. [VERIFIED]
  (This matches the parent lane's finding: Bun 1.2 single executable.)
- `readelf -h`: ELF64, x86-64, entry point 0x3611c80, 25 program headers,
  54 section headers, section headers at offset 300525032.
  [VERIFIED]
- Binary-level evidence that *is* available: string file offsets. The
  redirect refusal sits at offsets 100725590 and 104322204; the safeguards
  proxy rule at 101875580 and 112959331. Each appears twice, consistent
  with the string table being embedded twice (bundle + snapshot) —
  [UNVERIFIED] as to the reason for duplication; the offsets themselves are
  [VERIFIED] (from `grep -abo` on the binary).
- Method note (from IDENTITY.md §VIII, Dec 10, 2026): strings first,
  symbols second, disassembly where the strings don't settle it, never
  fill a gap with a plausible specific. This lane followed that order; the
  strings settled nearly everything, the symbols settled the transport
  (no dynamic HTTP/TLS), and no guard required disassembly beyond the
  string offsets above.

## 11. Unsettled items — exact greps that failed

Each item below could not be settled from the binary in this pass. The
exact grep is given so a later lane can re-run it.

1. **The guard's live trigger.** Whether the redirect refusal fires on
   `ANTHROPIC_BASE_URL` alone, or only under managed-settings enforcement.
   Failed to settle because auth fails first: the live run returned
   `no_credential` before any request. No grep can settle this; it needs a
   valid credential and a non-Anthropic base URL in one run.
2. **The start of the control-plane refusal list.** The recovered list
   begins mid-sentence at `blocked_by_hook`; entries before it in the same
   string run were not recovered. The window was
   `data[max(0,i-900):i+120]` around `blocked_by_hook` — it ends at
   "…send the refusal with no code. update_settings: invalid_effort_level…",
   so at least one earlier entry (the refusal-with-no-code preamble) is
   known to exist but its code list was not fully recovered.
3. **The delivery/connection outcome enum's name.** The values
   `stored_login_refused network_edge_blocked login_replaces_organization_sign_in
   dlp_request_denied safety_monitor_blocked oauth_refresh_store_refused
   named_profile_unusable still_running not_received transport_error
   host_restarted dropped unreachable host_withdrawn timed_out
   host_unresponsive host_gone stalled_unsent` are [VERIFIED] as a run; the
   enum's own identifier was not found adjacent to them.
   `grep -c "stalled_unsent" /tmp/claude-strings.txt` = 1 (only the run
   itself).
4. **`api_request_529`.** `grep -c "api_request_529"
   /tmp/claude-strings.txt` = 0. There is no such code; 529s are handled
   as `overloaded_error` / `api_request_overload_background_dropped` /
   `tengu_api_529_background_dropped`. [VERIFIED as absent]
5. **`console.anthropic.com`.** `grep -c "console.anthropic.com"
   /tmp/claude-strings.txt` = 0 (from the parent lane's pass). The binary
   never names the Console host. [VERIFIED as absent]
6. **`assume_first_party_base_url` evaluation.** The flag name is
   [VERIFIED]; which component sets it and the exact condition under which
   the client trusts a non-Anthropic base URL were not recovered.
7. **The `organizationsLoadGate` policy_answer value set.** Described as
   "A string, since new values can be added" — the value vocabulary is
   server-defined and not enumerated in the binary. [VERIFIED as
   unenumerated]
8. **The `safeguards` request field's schema.** The field name and the
   passthrough rule are [VERIFIED]; the field's inner schema (what the
   classifier is told) is not in the binary — it is server-defined.
9. **The unified limiter's status vocabulary.** Header names are
   [VERIFIED]; the values of `anthropic-ratelimit-unified-status`
   (e.g. what "rejected" vs other statuses are) are only partly
   recoverable — "status rejected" (hard exhaustion) is named; the full
   vocabulary is not enumerated in the binary.
10. **The exact `anthropic-version` value.** `grep "anthropic-version"
    /tmp/claude-strings.txt` returns the header name (3 hits) but the
    version date is not adjacent to it in the string table. The value
    `2023-06-01` is from Anthropic's API docs, not from this binary.
    [UNVERIFIED from the binary; docs-verified per Anthropic API reference]
11. **Whether `CLAUDE_CODE_USE_GATEWAY` + a gateway token bypasses the
    redirect refusal.** The gateway strings show gateways are a sanctioned
    destination when pinned in managed settings; whether the refusal string
    fires for an unpinned gateway was not observed. [UNVERIFIED]

## 12. Observation-status table

| Guard | String present | Observed firing |
|---|---|---|
| `no_credential` ("Not logged in · Please run /login") | yes | **yes — live, this VM** |
| Redirect refusal (§1) | yes (offsets 100725590, 104322204) | no (auth fails first) |
| `organizationsLoadGate` / `turn_setup_failed` | yes | no |
| `allowedProviders` / `provider_not_allowed` / org pins (§2.2–2.3) | yes | no |
| `deniedModels` / `availableModels` (§2.4) | yes | no |
| Sandbox / network deny lists (§2.5) | yes | no |
| Experimental betas disabled (§2.6) | yes | no |
| Server-side safeguards / classifier (§3) | yes (offsets 101875580, 112959331 for the proxy rule) | no |
| DLP / safety monitor (§3.4) | yes | no |
| Unified rate limit / overage (§4) | yes | no |
| Retry algorithm (§4.3) | yes (verbatim code) | no |
| `terminal_reason` enum (§5.1) | yes | no |
| Control-plane refusal enums (§5.2) | yes (verbatim) | no |
| `api_error:` values (§5.3) | yes (15 occurrences) | no |
| `api_request_*` failure enum (§5.4) | yes | no |
| Permission-mode / bypass refusals (§6.1) | yes | no |
| Permission-rule source restrictions (§6.2) | yes | no |
| Third-party provider switches (§7.1) | yes | no |
| Gateway mode guards (§7.2) | yes | no |
| API-key-auth-disabled (§8.1) | yes | no |
| Credential taints / apiKeyHelper (§8.2) | yes | no |
| Not-logged-in states (§8.3) | yes (except `no_credential`, which fired) | no |
| MCP / connector policy (§9) | yes | no |

## 13. Counts

- `grep -c` totals in `/tmp/claude-strings.txt` (2,035,971 lines):
  `managed` 792, `organization` 981, `overage` 217, `rate_limit` 51,
  `safeguard` 44, `api.anthropic.com` 20, `content_block_delta` 20,
  `v1/messages` 13, `anthropic-version` 3, `api_error:` 15,
  `POLICY_BLOCKED` 2, `oauth_org_not_allowed` 3, `rapid_refill_breaker`
  4, `safety_stops` 1, `permission_denial` 3, `experimental betas are
  disabled` 4, `check_rejected` 1, `api_request_529` 0,
  `console.anthropic.com` 0. [VERIFIED]
- `nm` / `nm -D`: 1,257 lines each; no application symbols; no dynamic
  libcurl/libssl. [VERIFIED]
- Claim tally for this file: counted by tag at write time — see the
  receipt in the lane report. Every bullet carries its tag inline.
