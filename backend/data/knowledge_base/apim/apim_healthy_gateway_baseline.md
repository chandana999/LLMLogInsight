# Azure API Management — Healthy Gateway Baseline

---

## Overview

This document defines a **healthy baseline** for **Azure API Management (APIM)** acting as the **front door** for APIs (including LLM traffic to **AKS** and upstream **Azure OpenAI** or **Azure AI Foundry**). A healthy APIM tier shows stable **success rates**, **predictable p95/p99 gateway latency**, **low policy error rates**, and **backend response codes** that match expectations from origin services.

### Purpose

- Compare incident windows against “normal” for **GatewayLogs**, **metrics**, and **Application Insights** if APIM is integrated.
- Anchor **SLOs** for gateway vs **backend duration** (split responsibility between APIM and AKS/OpenAI).

### Typical healthy signals

- **HTTP 2xx** for successful forwards; **4xx** limited to genuine client mistakes; **5xx** near zero sustained.
- **Trace** (when enabled) shows policies executing without **ExpressionValueEvaluationFailed** style errors.
- **Backend time** stable for fixed synthetic payloads; **gateway time** (total minus backend) within expected envelope.

---

## Representative healthy log lines (GatewayLogs shape)

Field names vary by diagnostic schema version; treat as illustrative:

```
TimeGenerated: 2026-05-21T08:00:00Z
ApiId: llm-api-v1
OperationId: chat-completions
Method: POST
Url: https://apim.example.azure-api.net/llm/v1/chat
ResponseCode: 200
BackendResponseCode: 200
CacheStatus: none
TotalTime: 612
BackendTime: 580
ClientIP: 203.0.113.10
ApimSubscriptionId: ************
```

---

## Metrics baseline (portal and Azure Monitor)

| Signal | Healthy pattern |
|--------|------------------|
| Requests | Steady vs business cycle |
| Failed requests (4xx/5xx) | Sustained low; investigate composition |
| Duration / backend duration | Stable; sudden split changes imply policy or network shift |
| Capacity (units) | Headroom vs SKU limits for throughput |

**Azure CLI — resource id**

```bash
az apim show -n <apim-name> -g <rg> --query id -o tsv
```

**List metrics definitions**

```bash
az monitor metrics list-definitions \
  --resource "<apim-resource-id>" \
  --query "[].{name:name.value}" -o table
```

---

## Correlation with AKS and OpenAI / Foundry

Standardize propagated headers where policy allows:

- `Request-Id` / `x-ms-client-request-id` from client through APIM to AKS.
- `Ocp-Apim-Trace` for **support** traces (non-prod or controlled prod use).
- **Backend URL** host should match intended **AKS ingress** or **direct** cognitive endpoint.

---

## Log Analytics — healthy volume sanity

```kusto
ApiManagementGatewayLogs
| where TimeGenerated > ago(24h)
| summarize
    requests=count(),
    p95_total=percentile(todouble(TotalTime), 95),
    p95_backend=percentile(todouble(BackendTime), 95)
    by bin(TimeGenerated, 1h), ApiId
| order by TimeGenerated asc
```

Adapt column names (`TotalTime` vs `totalTime`) to your exported schema.

---

## Prevention strategies

1. **Synthetic** canary through APIM with same **subscription key** or **OAuth** path as production clients.
2. **Dashboards** split **gateway** vs **backend** duration.
3. **Revision** discipline: test policies in **staging** APIM or **revision** before swap.

---

## Operational checklist (weekly)

- [ ] Review capacity unit utilization vs SKU.
- [ ] Review top **4xx** and **5xx** by `ApiId` / `OperationId`.
- [ ] Confirm **diagnostic settings** still flowing to Log Analytics.

---

## Related knowledge base files

- `apim_successful_request_forward_baseline.md`
- `apim_rate_limit_and_quota_policy_healthy_baseline.md`
- `apim_429_rate_limit_by_key_or_quota_incident.md`

**Healthy gateway baseline** for **Azure API Management**.
