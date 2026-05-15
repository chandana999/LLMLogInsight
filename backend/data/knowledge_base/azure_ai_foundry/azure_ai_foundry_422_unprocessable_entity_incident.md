# Azure AI Foundry — HTTP 422 Unprocessable Entity Incident

---

## Overview

**HTTP 422 Unprocessable Entity** indicates the server understood the request type but **cannot process semantic content** under current rules—commonly **structured outputs**, **JSON schema** constraints, **tool** definitions incompatible with the deployment, or **response_format** combinations not supported for the model version.

---

## Symptoms

- Errors **only** when `response_format` type `json_schema` or **tools** enabled.
- After **model version** upgrade without regression tests.

---

## Log samples

```
2026-05-15T17:20:00.000Z [AzureAIFoundry][inference] http_status=422 error_message="Failed to validate response against JSON schema" request_id=fr-422-01
```

---

## Root cause analysis

### Primary causes

1. **Schema** too strict vs stochastic model output.
2. **Tool** function arguments invalid JSON from model.
3. **Feature** not supported on selected deployment SKU.

### Troubleshooting steps

1. **Disable** structured output in staging; bisect which schema property fails.

2. **Log** model raw output in secure sandbox (not production PII).

3. **Shrink** schema to minimal required fields; relax `additionalProperties` where safe.

4. **Log Analytics**

   ```kusto
   ContainerLog
   | where TimeGenerated > ago(12h)
   | where LogEntry contains "422" and LogEntry contains "schema"
   ```

---

## Resolution actions

### Short-term

- Fallback to **non-structured** response with server-side validation and repair loop (careful with safety).

### Long-term

- **Golden** tests per deployment for tools + JSON modes.
- **Prompt** engineering for more reliable tool argument JSON.

---

## Prevention

- **Contract** tests in CI; versioned schema registry.

---

## Related files

- `azure_ai_foundry_400_bad_request_incident.md`

Detailed guidance for **HTTP 422** on **Azure AI Foundry**.
