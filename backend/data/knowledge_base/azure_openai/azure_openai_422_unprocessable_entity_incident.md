# Azure OpenAI Service — HTTP 422 Unprocessable Entity Incident

---

## Overview

**HTTP 422 Unprocessable Entity** indicates semantic validation failure: **structured outputs** with incompatible **JSON schema**, **tool** definitions the deployment cannot honor, or **`response_format`** combinations unsupported for the model/`api-version`.

---

## Symptoms

- Errors only when **JSON mode** / **tools** enabled.
- After **model version** upgrade without regression tests.

---

## Log samples

```
2026-05-20T15:20:00.000Z [AzureOpenAI][RequestResponse] operation=ChatCompletions_Create result=422 error_message="Failed to parse structured output" request_id=aoai-422-01
```

---

## Root cause analysis

### Primary causes

1. **Schema** too strict vs stochastic completions.
2. **Tool** arguments not valid JSON from model.
3. **Feature** unsupported on deployment SKU.

---

## Troubleshooting steps

1. Disable structured output in staging; bisect schema properties.

2. Log **raw** model output in secure sandbox (no prod PII).

3. **Shrink schema**; relax `additionalProperties` where safe.

4. **Log Analytics**

   ```kusto
   ContainerLog
   | where TimeGenerated > ago(12h)
   | where LogEntry contains "422" and LogEntry contains "schema"
   ```

---

## Resolution actions

### Short-term

- Fallback path without strict JSON; server-side repair with caution.

### Long-term

- Golden tests for tools + JSON mode per deployment.

---

## Related files

- `azure_openai_400_bad_request_incident.md`

**HTTP 422** for **Azure OpenAI**.
