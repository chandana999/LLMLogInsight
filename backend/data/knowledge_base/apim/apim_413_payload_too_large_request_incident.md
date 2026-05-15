# Azure API Management — HTTP 413 Payload Too Large (Request Size) Incident

---

## Overview

**HTTP 413 Payload Too Large** at **APIM** indicates the **request body** exceeded limits enforced by **APIM configuration**, **WAF** in front of APIM, or **policy**-based checks. LLM APIs are sensitive because **RAG** contexts and **base64** attachments can grow quickly.

---

## Symptoms

- **413** only for **large** chat requests; small health checks succeed.
- After **prompt** or **document** feature launch.

---

## Log samples

```
ResponseCode: 413
LastErrorReason: Request size too large
ApiId: llm-api-v1
```

---

## Root cause analysis

### Primary causes

1. **APIM** or **front door** maximum request body size.
2. **Policy** rejecting size before forward.
3. **Client** accidentally sending entire file inline.

---

## Troubleshooting steps

1. **Measure** JSON size in staging (bytes only).

2. **Portal** — check **API settings** and any **WAF** in front.

3. **Kusto**

   ```kusto
   ApiManagementGatewayLogs
   | where TimeGenerated > ago(24h)
   | where ResponseCode == 413
   | summarize count() by ApiId, OperationId
   ```

---

## Resolution actions

### Short-term

- Reduce context; increase limit if security-approved.

### Long-term

- **Server-side** chunking / summarization before APIM.

---

## Related files

- `apim_400_bad_request_policy_or_client_incident.md`

**HTTP 413** at **APIM**.
