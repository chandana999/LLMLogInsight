# Azure API Management — HTTP 504 Gateway Timeout (Backend Slow) Incident

---

## Overview

**HTTP 504 Gateway Timeout** from **APIM** means the **`forward-request`** (or equivalent) **timeout** was exceeded waiting for the **backend** to respond. For **LLM** APIs, this is common when **non-streaming** calls run longer than the configured **timeout**, or when **AKS** queues requests under load. **Streaming** can reduce perceived failures if clients consume chunks incrementally, but **idle** timeouts still matter.

---

## Symptoms

- **504** correlates with **large prompts** or **slow** upstream OpenAI latency.
- **BackendTime** in GatewayLogs approaches configured **forward-request** timeout.

---

## Log samples

```
ResponseCode: 504
BackendResponseCode: 504
LastErrorReason: Backend request timeout
TotalTime: 120015
BackendTime: 120000
BackendURL: https://aks-ingress.example.com/llm/v1/chat
```

---

## Root cause analysis

### Primary causes

1. **`forward-request` timeout** too low vs model **p99**.
2. **AKS** saturation; queueing before application calls OpenAI.
3. **Backend** itself waiting on OpenAI without streaming.

---

## Troubleshooting steps

1. **Policy XML** — search `forward-request` for `timeout` attribute (value in **seconds** for classic policy; confirm docs for your version).

2. **Plot** `BackendTime` p95/p99 from GatewayLogs.

   ```kusto
   ApiManagementGatewayLogs
   | where TimeGenerated > ago(24h)
   | where ApiId == "<your-api-id>"
   | extend be = todouble(BackendTime)
   | summarize percentile(be,95), percentile(be,99) by OperationId, bin(TimeGenerated, 1h)
   ```

3. **AKS** metrics and pod CPU/memory during same window.

4. **OpenAI** latency metrics if backend calls Azure OpenAI directly from AKS.

---

## Resolution actions

### Short-term

- **Increase** `forward-request` timeout within security-approved maximum.
- **Enable streaming** end-to-end; reduce **max_tokens** where safe.

### Long-term

- **Async** job pattern for very long operations; **202 Accepted** + polling from client.

---

## Prevention

- **Load test** worst-case prompts through APIM; document timeout ladder.

---

## Related files

- `apim_successful_request_forward_baseline.md`
- `apim_backend_aoai_foundry_failure_incident.md`

**HTTP 504** incident guidance for **APIM**.
