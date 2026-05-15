# Azure OpenAI Service — HTTP 408 Request Timeout Incident

---

## Overview

**HTTP 408** or client-side **timeout exceptions** occur when **APIM**, **ingress**, or the **HTTP client** stops waiting before Azure OpenAI completes—common for **large prompts**, **non-streaming** long completions, or **slow first token** under load.

---

## Symptoms

- Timeouts correlate with **prompt size** or **marketing events**.
- Foundry/OpenAI may still complete server-side while client already aborted (check diagnostics timing).

---

## Log samples

```
2026-05-20T14:40:00.000Z [AzureOpenAI][RequestResponse] result=408 error_message="Client connection closed before response completed" request_id=aoai-408-01
```

```
2026-05-20T14:40:00.100Z [apim][trace] backend_first_byte_latency_ms=87000 forward_request_timeout_ms=60000
```

---

## Root cause analysis

### Primary causes

1. **APIM** `forward-request` timeout too low.
2. **HttpClient** timeout too low in AKS.
3. **User** disconnect on streaming.

---

## Troubleshooting steps

1. Compare **p99** model latency to configured timeouts at each hop.

2. **APIM** policy review; increase cautiously after load test.

3. Prefer **streaming** for long answers.

4. **Log Analytics**

   ```kusto
   ContainerLog
   | where TimeGenerated > ago(6h)
   | where LogEntry contains "Timeout" or LogEntry contains "408"
   | where LogEntry contains "openai.azure.com"
   ```

---

## Resolution actions

### Short-term

- Raise timeouts where safe; reduce max tokens; enable streaming.

### Long-term

- Async job pattern for very long generations.

---

## Related files

- `azure_openai_504_gateway_timeout_incident.md`
- `azure_openai_streaming_incomplete_or_reset_incident.md`

**HTTP 408** / timeout guidance for **Azure OpenAI**.
