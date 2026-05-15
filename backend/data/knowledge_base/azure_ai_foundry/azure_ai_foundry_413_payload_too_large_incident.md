# Azure AI Foundry — HTTP 413 Payload Too Large Incident

---

## Overview

**HTTP 413 Payload Too Large** indicates the **request body** exceeded a limit imposed by **Azure API Management**, an **ingress controller**, a **WAF**, or occasionally the **Foundry** surface itself. LLM workloads hit 413 when **RAG contexts**, **base64-encoded** files, or **tool** payloads grow beyond configured maximums.

---

## Symptoms

- Failure only for **specific documents** or **power users** pasting large text.
- **Sudden** onset after enabling **image** inputs or **PDF** extraction inline.

---

## Log samples

```
2026-05-15T17:00:00.000Z [apim][request] http_status=413 message="Request size too large" api_id=llm-api
```

```
2026-05-15T17:00:00.050Z [AzureAIFoundry][inference] http_status=413 error_message="Request entity too large" request_id=fr-413-01
```

---

## Root cause analysis

### Primary causes

1. **APIM** `buffer` / **quota** / maximum message size policy.
2. **Single** giant `user` message after concatenating retrieved chunks.
3. **Base64** images embedded instead of storage references.

### Common scenarios

1. **Retriever** returns too many chunks without token budget guard.
2. **Copy-paste** of entire PDF into chat box.

---

## Troubleshooting steps

### Immediate actions

1. **Measure** approximate JSON body size in AKS before send (log size only, not content).

2. **APIM** — inspect policies; test with `curl --data-binary @large.json`.

3. **Truncate** or **summarize** RAG context as hotfix.

4. **Log Analytics**

   ```kusto
   ApiManagementGatewayLogs
   | where TimeGenerated > ago(6h)
   | where ResponseCode == 413
   | summarize count() by ApiId, OperationId
   ```

---

## Resolution actions

### Short-term

- Lower max chunks; increase APIM limit if appropriate and security-reviewed.

### Long-term

- **Token budget** module shared across features; pre-flight estimator.
- **User** guidance on attachment size limits.

---

## Prevention

- **CI** tests with boundary payload sizes; alerts on 413 rate.

---

## Related files

- `azure_ai_foundry_400_bad_request_incident.md`

Detailed guidance for **HTTP 413** with **Azure AI Foundry** and **APIM**.
