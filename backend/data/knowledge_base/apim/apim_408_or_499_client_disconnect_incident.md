# Azure API Management — HTTP 408 or 499 Client Disconnect / Early Close Incident

---

## Overview

Clients may **abort** requests before APIM or backend completes. Depending on logging configuration, this may appear as **408 Request Timeout**, **499** (common in NGINX-style logs for “client closed request”), or **4xx/5xx** combinations with **LastErrorReason** referencing **client disconnect**. For **streaming** LLM responses, **idle** timeouts can appear similar.

---

## Symptoms

- **High** disconnect rate during **slow** model responses.
- **Mobile** app backgrounding during long streams.

---

## Log samples

```
ResponseCode: 499
LastErrorReason: Client connection closed
TotalTime: 12000
BackendTime: 11800
```

(Field availability depends on gateway logging schema.)

---

## Root cause analysis

### Primary causes

1. **User** navigated away.
2. **Client** read timeout shorter than generation time.
3. **APIM** or **ingress** closed connection on **idle** between stream chunks.

---

## Troubleshooting steps

1. Compare **TotalTime** vs client timeout settings.

2. **Kusto**

   ```kusto
   ApiManagementGatewayLogs
   | where TimeGenerated > ago(6h)
   | where ResponseCode in (408, 499)
   | summarize count() by ApiId, OperationId
   ```

3. Review **streaming** timeout chain (`apim_504_gateway_timeout_backend_slow_incident.md`).

---

## Resolution actions

### Short-term

- Tune **timeouts**; improve **UX** for long operations (async pattern).

### Long-term

- **Metrics** on client abandon rate by API.

---

## Related files

- `apim_504_gateway_timeout_backend_slow_incident.md`
- `apim_cors_preflight_failure_incident.md`

**Client disconnect / 408 / 499** patterns for **APIM**.
