# Azure API Management — HTTP 400 Bad Request (Client or Policy Transform) Incident

---

## Overview

**HTTP 400 Bad Request** at **APIM** can originate from **malformed client requests** (invalid JSON, wrong content-type) or from **policies** that **reject** requests (`validate-content`, `return-response` on validation failure, **body size** checks). Distinguish from **backend 400** by checking whether **BackendResponseCode** is empty or also 400 after forward.

---

## Symptoms

- **400** only after **APIM policy** release touching `set-body` / `validate-content`.
- **400** for specific clients sending **wrong Content-Type**.

---

## Log samples

```
ResponseCode: 400
BackendResponseCode:
LastErrorReason: Invalid JSON
```

---

## Root cause analysis

### Primary causes

1. **Policy** `set-body` produced invalid JSON.
2. **validate-content** failed schema.
3. **Client** sends `text/plain` instead of `application/json`.

---

## Troubleshooting steps

1. **Trace** — inspect request body before/after policy.

2. **Kusto**

   ```kusto
   ApiManagementGatewayLogs
   | where TimeGenerated > ago(6h)
   | where ResponseCode == 400
   | summarize count() by LastErrorReason, ApiId
   ```

3. **curl** minimal valid body through APIM.

---

## Resolution actions

### Short-term

- Fix policy or client; rollback policy revision.

### Long-term

- **Schema** validation in CI for example payloads per API version.

---

## Related files

- `apim_policy_expression_runtime_error_incident.md`
- `apim_413_payload_too_large_request_incident.md`

**HTTP 400** at **APIM**.
