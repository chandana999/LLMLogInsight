# Azure OpenAI Service — HTTP 413 Payload Too Large Incident

---

## Overview

**HTTP 413 Payload Too Large** means the **request body** exceeded limits imposed by **APIM**, **ingress/WAF**, or the service path. LLM workloads hit 413 when **RAG contexts**, **base64 attachments**, or **tool** payloads grow too large.

---

## Symptoms

- Only **large documents** or **power users** fail.
- After enabling **vision** or **PDF** inline content.

---

## Log samples

```
2026-05-20T15:00:00.000Z [apim][request] response_code=413 message="Request size too large"
```

```
2026-05-20T15:00:00.050Z [AzureOpenAI][RequestResponse] result=413 error_message="Request entity too large" request_id=aoai-413-01
```

---

## Root cause analysis

### Primary causes

1. **APIM** maximum message size / buffer policy.
2. **Retriever** concatenates too many chunks without token budget.
3. **Base64** images inlined instead of storage references.

---

## Troubleshooting steps

1. Log **serialized JSON byte length** (not content) before send in staging.

2. **APIM** — test with `curl --data-binary @file.json`.

3. **Truncate** RAG context as emergency mitigation.

4. **Log Analytics**

   ```kusto
   ApiManagementGatewayLogs
   | where TimeGenerated > ago(24h)
   | where ResponseCode == 413
   | summarize count() by ApiId, OperationId
   ```

---

## Resolution actions

### Short-term

- Reduce chunks; increase APIM limits if security-approved.

### Long-term

- Central token-budget module; pre-flight size validation.

---

## Related files

- `azure_openai_400_bad_request_incident.md`

**HTTP 413** for **Azure OpenAI** and **APIM**.
