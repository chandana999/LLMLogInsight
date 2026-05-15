# Azure API Management — Rate Limit and Quota Policy Healthy Baseline

---

## Overview

**Rate-limit** and **quota** policies (`rate-limit-by-key`, `quota-by-key`, `rate-limit`, `quota`) protect backends and enforce commercial tiers. A **healthy** configuration shows **429** from APIM **only** when expected (abusive clients or honest overage), with **clear client messaging**, **stable** key resolution (`id` / `key` expressions), and **no accidental** throttling of legitimate bulk traffic after autoscale events.

### Policy concepts

- **Rate limit**: requests per rolling window (e.g. per second/minute) per key.
- **Quota**: longer window caps (per day/week) per subscription or custom key.
- **Counter scope**: subscription id, IP, JWT claim, header value — mis-scoping causes surprise collisions.

---

## Healthy indicators

- **429** rate from APIM aligns with product expectations; not correlated with **legitimate** traffic growth unless quotas intentionally tight.
- **Named Values** and **keys** used in `rate-limit-by-key` resolve consistently in all regions (if multi-region APIM).
- **No** `ExpressionValueEvaluationFailed` in traces for counter key expressions.

---

## Representative policy sketch (illustrative XML)

```xml
<rate-limit-by-key calls="100" renewal-period="60"
  counter-key="@(context.Subscription.Id)" />
```

Production policies are usually richer; document **your** actual keys and renewal periods in internal wiki and link from runbooks.

---

## Metrics and logs

**GatewayLogs**

- Filter `ResponseCode == 429` and inspect **LastErrorSource** / **ErrorSource** fields (names vary) to see if marked as **rate limit** vs backend 429.

**Kusto**

```kusto
ApiManagementGatewayLogs
| where TimeGenerated > ago(7d)
| where ResponseCode == 429
| summarize count() by ApiId, OperationId, bin(TimeGenerated, 1h)
| render timechart
```

---

## Cross-check with backend OpenAI 429

If **both** APIM and Azure OpenAI can return **429**, join on time and **subscription** identity:

```kusto
let apim = ApiManagementGatewayLogs
| where ResponseCode == 429
| project TimeGenerated, CorrelationId, ApiId, OperationId, LastErrorReason;
apim
| take 100
```

Refine with **CorrelationId** propagation if your AKS adds it.

---

## Prevention strategies

1. **Document** every rate limit / quota policy with **business owner** and **reset** semantics.
2. **Load test** quotas before launch; include **retry** client behavior.
3. **Separate** internal vs partner vs public products with different policies.

---

## Operational checklist

- [ ] Quarterly review of counter keys after JWT or header changes.
- [ ] Validate **Named Values** references after secret rotation.

---

## Related files

- `apim_429_rate_limit_by_key_or_quota_incident.md`
- `apim_policy_expression_runtime_error_incident.md`

**Rate limit / quota healthy baseline** for **APIM**.
