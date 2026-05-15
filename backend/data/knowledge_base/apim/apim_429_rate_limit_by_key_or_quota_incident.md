# Azure API Management — HTTP 429 Rate Limit or Quota Policy Incident

---

## Overview

**HTTP 429 Too Many Requests** returned **by Azure API Management** (distinct from **429** returned by **Azure OpenAI** or **Foundry** on the **backend**) means a **policy** such as `rate-limit-by-key`, `quota-by-key`, `rate-limit`, or `quota` rejected the call because a **counter** exceeded configured limits for the resolved **key** (subscription id, IP, JWT claim, custom header, etc.). LLM workloads can hit APIM 429 when **per-user** keys collide under autoscaling, when **counter-key expressions** mis-resolve to a **shared** bucket, or when **legitimate** traffic growth exceeds static quotas without review.

### APIM 429 vs backend 429

- **APIM 429**: `ApiManagementGatewayLogs` shows **LastErrorSource** / reason consistent with **rate limit**; **BackendResponseCode** may be empty or not reached.
- **Backend 429**: APIM forwards response; **BackendResponseCode** is **429**; fix upstream quota and client backoff.

---

## Symptoms and indicators

- **Spike** in APIM **429** without matching spike in Azure OpenAI **throttling** metrics.
- **All** tenants or a **single** subscription id blocked depending on counter key bug.
- After **policy** deployment, legitimate traffic shows 429 even at low RPS.

---

## Log samples (GatewayLogs illustrative)

```
TimeGenerated: 2026-05-21T10:00:00Z
ApiId: llm-api-v1
OperationId: chat-completions
ResponseCode: 429
BackendResponseCode:
CacheStatus: none
LastErrorReason: Rate limit exceeded
TotalTime: 12
ClientIP: 198.51.100.22
ApimSubscriptionId: sub-internal-llm
```

---

## Root cause analysis

### Primary causes

1. **Quota too low** for current product traffic or **burst** patterns.
2. **Counter key** resolves to same value for many users (bug in `@(context.User.Id)` when anonymous, etc.).
3. **Renewal period** too aggressive for LLM **long** requests (each call counts as one “call” even if heavy).
4. **Retry storm** from clients on **429** without backoff, burning counters faster.
5. **Duplicate** policies applied at **API** and **global** scope stacking limits.

### Common scenarios

1. **New mobile app** version removes `Apim-Subscription-Key` header → all traffic appears as one key or **anonymous** bucket.
2. **JWT** claim used as key but token missing claim → fallback key constant.
3. **Partner** and **internal** traffic accidentally share same **product** subscription.

---

## Troubleshooting steps

### Immediate actions (0–15 minutes)

1. **Confirm** 429 is from APIM: open **GatewayLogs** in Log Analytics; check **LastErrorReason** / **ErrorSource** fields for your schema.

2. **Identify** `ApiId`, `OperationId`, `ApimSubscriptionId`, `UserId` (if logged), **Region**.

3. **Portal** — open the API **policy** XML at **global**, **product**, **API**, and **operation** scopes; look for `rate-limit` / `quota` blocks and **inheritance**.

4. **Trace** (non-prod or controlled prod): reproduce with `Ocp-Apim-Trace: true` and **subscription key**; inspect **policy trace** for which statement returned 429.

5. **Kusto — top keys / subscriptions for 429**

   ```kusto
   ApiManagementGatewayLogs
   | where TimeGenerated > ago(3h)
   | where ResponseCode == 429
   | summarize c=count() by ApimSubscriptionId, ApiId, OperationId
   | order by c desc
   ```

6. **Kusto — correlate with backend code**

   ```kusto
   ApiManagementGatewayLogs
   | where TimeGenerated > ago(3h)
   | where ResponseCode == 429
   | extend be = tostring(BackendResponseCode)
   | summarize count() by isempty(be), be
   ```

   If backend code is often **empty**, APIM likely blocked before forward.

### Policy review checklist

- [ ] Counter key expression evaluated for **anonymous** and **authenticated** paths.
- [ ] **calls** vs **bandwidth** limits — LLM may need bandwidth limits if supported and configured.
- [ ] **Renewal period** units (seconds) match intent.

---

## Resolution actions

### Short-term

- **Raise** limits temporarily with approval; or **disable** specific rate-limit block in emergency (document risk).
- **Fix** counter key expression; redeploy policy.
- **Guide** clients to **honor Retry-After** if you return it via `return-response` policy.

### Long-term

- **Tiered** products: internal high quota vs external low quota.
- **Automated** policy validation in CI (XML lint + synthetic tests).
- **Dashboards** on APIM 429 by subscription for capacity planning.

---

## Prevention strategies

1. **Load tests** with production-like **parallelism** and **key** diversity.
2. **Alert** when 429 rate exceeds baseline for a given subscription tier.
3. **Documentation** of counter key semantics for each API.

---

## Incident response checklist

### 0 to 15 minutes

- [ ] Confirm APIM vs backend 429.
- [ ] Identify blast radius (one API vs all).
- [ ] Check recent **policy** or **Named Value** releases.

### 15 to 60 minutes

- [ ] Apply hotfix policy or quota adjustment.
- [ ] Communicate to partners if external.

### 1 to 24 hours

- [ ] RCA; add tests and monitoring.

---

## Advanced troubleshooting

### Find policies referencing rate-limit (export / Git)

Use your **repo** or **ARM export** to search for `<rate-limit` and `<quota` across layers; document stacking.

---

## Related knowledge base files

- `apim_rate_limit_and_quota_policy_healthy_baseline.md`
- `apim_policy_expression_runtime_error_incident.md`
- `apim_backend_aoai_foundry_failure_incident.md`

Detailed **HTTP 429 (APIM policy)** incident response for **Azure API Management**.
