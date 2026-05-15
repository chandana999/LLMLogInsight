# Azure AI Foundry — Streaming Incomplete or Connection Reset Incident

---

## Overview

**Streaming** completions from Azure AI Foundry (Server-Sent Events, chunked HTTP, or SDK stream iterators) improve perceived latency but introduce **partial delivery** failure modes: **client disconnect**, **intermediate proxy idle timeout**, **pod restart** mid-stream, or **incomplete terminal event**. These often appear as **user-visible truncation** while HTTP status may remain **200** on the first response line, or the client may surface a **wrapped error** after the stream aborts.

### What distinguishes this from 504 gateway timeout?

- **504** often reflects a **gateway** giving up waiting for a **complete** non-streaming response.
- **Streaming reset** often reflects **idle** time between chunks, **LB timeout**, or **client** navigation away while the server is still generating.

---

## Symptoms and indicators

- Answers **cut off** mid-sentence; token count lower than expected.
- **AKS** logs: `broken pipe`, `connection reset by peer`, `write tcp use of closed network connection`.
- **APIM** or ingress logs: **499** client closed request (NGINX style) or mid-stream reset.
- **Spike** after increasing **max_tokens** or model **latency** without increasing timeouts.

---

## Log samples

```
2026-05-15T14:30:00.000Z [AzureAIFoundry][inference] stream=true http_status=200 outcome=client_disconnect bytes_sent=8192 request_id=fr-str-001
2026-05-15T14:30:00.100Z [apim][forward-request] backend_latency_ms=45000 client_connection=closed_before_completion=true
```

```
2026-05-15T14:30:00.200Z [ns=prod][pod=chat-api][ERROR] StreamingReader: IOException — The response ended prematurely trace_id=corr-aa99
```

---

## Root cause analysis

### Primary causes

1. **Idle timeout** between chunks exceeds proxy or load balancer limit.
2. **Client** timeout or cancellation (browser tab close, mobile background).
3. **AKS pod** terminated during stream (rolling update, OOM, node drain).
4. **APIM** buffer or **chunked** encoding mishandling after policy change.
5. **Bug** in client stream reader not consuming fast enough (backpressure).

### Common scenarios

1. **Long reasoning** or **tool** loops with sparse early tokens.
2. **Chat UI** timeout shorter than model generation for large answers.
3. **Blue/green** rollout killing old pods with active streams.

---

## Troubleshooting steps

### Immediate actions

1. **Measure chunk gaps**

   - From client metrics: time between **first token** and **last token**; max gap between chunks.
   - Compare healthy vs failing sessions.

2. **APIM policy review**

   - Confirm **timeout** settings for `forward-request` and whether **streaming** is enabled end-to-end.
   - Trace a single session; inspect **timing** between backend chunks.

3. **Ingress / LB**

   - Note **idle timeout** values (e.g. 60s, 100s, 240s) vs worst-case inter-chunk delay for your workload.

4. **Kubernetes**

   ```bash
   kubectl get pods -n prod -o wide
   kubectl describe pod <pod> -n prod | findstr /i "Reason State"
   ```

   Correlate **pod restart** times with user reports.

5. **Log Analytics**

   ```kusto
   ContainerLog
   | where TimeGenerated > ago(6h)
   | where LogEntry contains "stream" and (LogEntry contains "reset" or LogEntry contains "premature" or LogEntry contains "closed")
   | project TimeGenerated, PodName, LogEntry
   ```

### Client and server code review

- [ ] Async consumption of stream; no blocking calls on event loop.
- [ ] **Cancellation** cooperatively stops upstream if supported by SDK.
- [ ] **Graceful** UX when partial content saved with disclaimer.

---

## Resolution actions

### Short-term fixes

1. **Increase** idle-friendly timeouts on APIM, ingress, and **client**.
2. **Send** periodic **comment** or keep-alive lines if your stack supports SSE comments and intermediaries honor them.
3. **Stagger** rollouts: **minReadySeconds**, **PDB**, or connection draining if available.

### Long-term solutions

1. **Adaptive** UX: switch to **non-streaming** for known-long jobs where streaming is fragile.
2. **SLO** on stream completion ratio vs total streams.
3. **Automated** load tests with **slow consumer** simulation.

---

## Prevention strategies

1. **Dashboards**: stream completion %, mid-stream errors, p95 chunk gap.
2. **Documentation** of full timeout chain: browser → CDN → APIM → ingress → AKS → Foundry.
3. **Chaos**: kill pod during synthetic stream in staging.

---

## Incident response checklist

### 0 to 15 minutes

- [ ] Confirm **truncation** pattern vs model **max_tokens** limit.
- [ ] Check recent **deployments** or **config** changes to timeouts.

### 15 to 60 minutes

- [ ] Adjust timeouts or rollout strategy; hotfix client if needed.
- [ ] Status update.

### 1 to 24 hours

- [ ] RCA; add tests and monitoring.

---

## Advanced troubleshooting

### Correlate pod restarts with stream errors

```kusto
let restarts = KubePodInventory
| where TimeGenerated > ago(6h)
| where PodRestartCount > 0
| project TimeGenerated, PodName, PodRestartCount;
ContainerLog
| where TimeGenerated > ago(6h)
| where LogEntry contains "premature" or LogEntry contains "reset"
| join kind=inner restarts on $left.PodName == $right.PodName
| project TimeGenerated, PodName, LogEntry, PodRestartCount
```

Table names depend on your Container Insights configuration; adapt as needed.

---

## Related knowledge base files

- `azure_ai_foundry_504_gateway_timeout_incident.md`
- `azure_ai_foundry_408_request_timeout_incident.md`
- `azure_ai_foundry_successful_inference_baseline.md`

This document supports detailed handling of **streaming** failures and **connection reset** patterns with **Azure AI Foundry**.
