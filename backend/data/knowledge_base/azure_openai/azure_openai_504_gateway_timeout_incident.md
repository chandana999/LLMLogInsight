# Azure OpenAI Service — HTTP 504 Gateway Timeout Incident

---

## Overview

**HTTP 504 Gateway Timeout** indicates a **gateway** (Azure edge, **APIM**, or ingress) stopped waiting for a **complete response** from Azure OpenAI. Often tied to **non-streaming** long completions or **APIM timeout** shorter than realistic model latency.

---

## Symptoms

- **504** on heaviest prompts only.
- **APIM** logs show backend duration exceeding forward timeout.

---

## Log samples

```
2026-05-20T16:20:00.000Z [AzureOpenAI][RequestResponse] result=504 error_message="Gateway timeout" gateway_wait_ms=120000 request_id=aoai-504-01
```

```
2026-05-20T16:20:00.100Z [apim][GatewayLogs] response_code=504 backend_response_code=504
```

---

## Root cause analysis

### Primary causes

1. **APIM** timeout too low vs model p99.
2. **Large max_tokens** without streaming.
3. **Stuck upstream** — if persistent, treat like platform incident with **request_id**.

---

## Troubleshooting steps

1. Plot **latency p99** by prompt-size bucket vs timeout chain.

2. **APIM** — adjust `forward-request` timeout after load test approval.

3. Enable **streaming** for chat UI long answers.

4. **Log Analytics**

   ```kusto
   ApiManagementGatewayLogs
   | where TimeGenerated > ago(6h)
   | where ResponseCode == 504
   | extend be = todouble(BackendTime)
   | summarize percentile(be,95) by OperationId
   ```

---

## Resolution actions

### Short-term

- Align timeouts; reduce max tokens; stream.

### Long-term

- Async jobs for very long generations; documented max duration per UX flow.

---

## Related files

- `azure_openai_408_request_timeout_incident.md`
- `azure_openai_streaming_incomplete_or_reset_incident.md`

**HTTP 504** for **Azure OpenAI** and **APIM**.
