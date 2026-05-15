# Azure API Management — Successful Request Forward Baseline (HTTP 200 / 2xx)

---

## Overview

This baseline describes a **successful end-to-end** request through APIM: client receives **HTTP 200** (or other expected **2xx**), **backend** returns the same class of success, and **policy chain** completes without runtime errors. Use when distinguishing **slow** traffic from **failing** traffic, and when attributing latency to **APIM** vs **AKS** vs **OpenAI/Foundry**.

### Key timings in GatewayLogs

- **TotalTime**: end-to-end observed at gateway.
- **BackendTime**: time spent waiting for backend (AKS or PaaS URL).
- **Gateway-only overhead** ≈ TotalTime − BackendTime (plus serialization; interpret with care).

---

## Expected patterns for LLM APIs

- **First request** after cold start may be slower; subsequent requests stabilize.
- **Streaming** responses may show longer **total** time with acceptable **time-to-first-byte** at client (not always visible as a separate APIM field unless you emit custom metrics from AKS).

---

## Representative success rows

```
ResponseCode: 200
BackendResponseCode: 200
BackendURL: https://aks-ingress.example.com/llm/v1/chat
TotalTime: 640
BackendTime: 605
LastErrorSource: none
```

---

## Troubleshooting usage (performance-only)

If users report slowness but **200** persists:

1. Plot **p95 BackendTime** — if high, focus on **AKS** or **OpenAI** path.
2. If **BackendTime** normal but **TotalTime** high, inspect **policy** steps (transformations, `send-request`, large `set-body`).

**Kusto — latency breakdown**

```kusto
ApiManagementGatewayLogs
| where TimeGenerated > ago(6h)
| where ResponseCode == 200
| extend totalMs = todouble(TotalTime), beMs = todouble(BackendTime)
| extend gwMs = totalMs - beMs
| summarize
    p95_total=percentile(totalMs,95),
    p95_backend=percentile(beMs,95),
    p95_gw=percentile(gwMs,95)
    by ApiId, OperationId
```

---

## Prevention

- Per-API **SLO** dashboards; synthetic probes with realistic payload sizes.

---

## Related files

- `apim_healthy_gateway_baseline.md`
- `apim_504_gateway_timeout_backend_slow_incident.md`

**Successful forward baseline** for **APIM**.
