# Azure AI Foundry — HTTP 408 Request Timeout Incident

---

## Overview

**HTTP 408 Request Timeout** (or client-side timeout errors without a clean HTTP mapping) occurs when a **caller or intermediate proxy** stops waiting for Foundry before a response completes. For **non-streaming** long completions, **large RAG contexts**, or **slow first token**, this is common if **APIM**, **ingress**, or **HTTP client read timeout** is shorter than realistic model latency. This document separates **408/timeout** from **504** (gateway gave up waiting upstream) where possible, but in practice teams should investigate **both** together.

---

## Symptoms

- **Intermittent** failures proportional to **prompt size** or **time-to-first-byte**.
- **AKS** logs show `TaskCanceledException`, `TimeoutException`, or `408` while Foundry may still log a **late** completion or cancel server-side work.
- **APIM** diagnostics show **client connection closed** or **backend first byte** delay exceeding policy threshold.

---

## Log samples

```
2026-05-15T16:40:00.000Z [AzureAIFoundry][inference] http_status=408 error_message="Client connection closed before response completed" request_id=fr-408-01
```

```
2026-05-15T16:40:00.100Z [apim][trace] client_request_id=apim-aa client_disconnect_during_backend_wait=true
```

---

## Root cause analysis

### Primary causes

1. **APIM** `forward-request` timeout too low.
2. **Ingress / LB** idle timeout shorter than inter-chunk gap for streaming misuse (sometimes mislogged).
3. **HttpClient** `Timeout` in .NET or equivalent too low.
4. **User** navigates away; mobile OS suspends app.

### Common scenarios

1. **New model** slower p95 without timeout updates.
2. **Batch** job uses same timeout as interactive chat.

---

## Troubleshooting steps

### Immediate actions

1. Measure **p95** and **p99** Foundry latency for representative prompts from metrics.

2. **List APIM policy** timeout values; compare to p99.

3. **kubectl** logs for cancellation stack traces.

4. **Log Analytics**

   ```kusto
   ContainerLog
   | where TimeGenerated > ago(6h)
   | where LogEntry contains "Timeout" or LogEntry contains "408" or LogEntry contains "canceled"
   | where LogEntry contains "Foundry" or LogEntry contains "services.ai.azure.com"
   ```

### Mitigation tests

- Increase timeout **in staging** only; replay heaviest production prompt shapes (sanitized).

---

## Resolution actions

### Short-term

- Raise **safe** timeouts; prefer **streaming** for long answers.
- **Queue** long jobs asynchronously and poll status from client.

### Long-term

- **SLO-based** timeout ladder documented in architecture.
- **Adaptive** timeout based on estimated tokens (advanced).

---

## Prevention

- Load tests with **max-sized** prompts; chaos on slow networks.

---

## Incident response checklist

- [ ] Map timeout chain end-to-end in first 30 minutes.
- [ ] Ship config change; verify with canary.

---

## Related files

- `azure_ai_foundry_504_gateway_timeout_incident.md`
- `azure_ai_foundry_streaming_incomplete_or_reset_incident.md`

Detailed guidance for **HTTP 408** and **client timeout** patterns with **Azure AI Foundry**.
