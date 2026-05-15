# Azure OpenAI Service — Streaming Incomplete or Connection Reset Incident

---

## Overview

**Streaming** completions from Azure OpenAI (chunked HTTP or SDK stream iterators) can fail with **partial content** when **clients disconnect**, **proxies hit idle timeouts**, **pods restart**, or **backpressure** is mishandled. HTTP status on the initial response may still be **200** while the stream **aborts** mid-way.

---

## Symptoms

- Truncated answers; **IOException** / **premature end** in AKS logs.
- **APIM** or ingress logs show client disconnect or upstream reset during stream.

---

## Log samples

```
2026-05-20T13:00:00.000Z [AzureOpenAI][RequestResponse] operation=ChatCompletions_Create stream=true result=200 outcome=client_disconnect bytes_sent=6144 request_id=aoai-str-01
```

```
2026-05-20T13:00:00.150Z [ns=prod][pod=chat-api][ERROR] Stream closed unexpectedly — trace_id=corr-7711
```

---

## Root cause analysis

### Primary causes

1. **Idle timeout** between chunks on APIM, ingress, or corporate proxy.
2. **User** navigation or mobile suspend.
3. **Pod** killed during rollout.
4. **Slow consumer** on client not reading stream fast enough.

---

## Troubleshooting steps

1. Measure **inter-chunk gap** p95 from client metrics.

2. **APIM** — review `forward-request` timeout and streaming compatibility.

3. **Kubernetes** — correlate pod restarts with stream errors.

   ```bash
   kubectl get pods -n prod -w
   kubectl describe pod <pod> -n prod
   ```

4. **Log Analytics**

   ```kusto
   ContainerLog
   | where TimeGenerated > ago(6h)
   | where LogEntry contains "stream" and (LogEntry contains "reset" or LogEntry contains "premature" or LogEntry contains "closed")
   ```

---

## Resolution actions

### Short-term

- Increase idle-friendly timeouts where approved; prefer streaming for long answers.
- **PDB** / minReadySeconds to reduce mid-stream kills.

### Long-term

- SLO on stream completion ratio; chaos tests killing pods during synthetic streams in staging.

---

## Prevention

- Document full timeout chain: browser → CDN → APIM → ingress → AKS → Azure OpenAI.

---

## Related files

- `azure_openai_504_gateway_timeout_incident.md`
- `azure_openai_408_request_timeout_incident.md`

**Streaming** incident guidance for **Azure OpenAI**.
