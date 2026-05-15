# Azure OpenAI Service — HTTP 400 Bad Request Incident

---

## Overview

**HTTP 400 Bad Request** from **Azure OpenAI** means the request was rejected before model execution due to **invalid parameters**, **unsupported fields** for the chosen `api-version` or **model deployment**, or **malformed JSON**. When **APIM** sits in front of AKS, also verify **policy transforms** did not corrupt the body.

---

## Symptoms

- **100%** failure for a specific client version or route after SDK/`api-version` upgrade.
- **Intermittent** 400 only for requests with **tools** or **structured outputs** enabled.

---

## Log samples

```
2026-05-20T14:00:00.000Z [AzureOpenAI][RequestResponse] operation=ChatCompletions_Create result=400 error_message="Unsupported value: 'foo'" request_id=aoai-400-01
```

```json
{
  "error": {
    "code": "invalid_request_error",
    "message": "Unrecognized request argument supplied: foo",
    "param": null,
    "type": "invalid_request_error"
  }
}
```

---

## Root cause analysis

### Primary causes

1. **Parameter** not supported for model family (temperature, penalties, modalities).
2. **Malformed** `messages` array or wrong types.
3. **APIM** `set-body` / rewrite errors.
4. **Double-encoded** JSON from AKS middleware.

---

## Troubleshooting steps

1. **curl** minimal body with same `api-version` as failing client.

2. **Diff** staging vs prod: deployment name, `api-version`, middleware stack.

3. **APIM** — disable suspect policies in test slot; trace request body size and JSON validity.

4. **Log Analytics**

   ```kusto
   ContainerLog
   | where TimeGenerated > ago(6h)
   | where LogEntry contains "400" and LogEntry contains "openai.azure.com"
   ```

---

## Resolution actions

### Short-term

- Revert bad release; hotfix serialization; fix APIM template.

### Long-term

- JSON schema validation in AKS before outbound call; contract tests per `api-version`.

---

## Prevention

- CI compatibility tests; alert on 400 ratio per deployment.

---

## Related files

- `azure_openai_422_unprocessable_entity_incident.md`
- `azure_openai_413_payload_too_large_incident.md`

**HTTP 400** for **Azure OpenAI**.
