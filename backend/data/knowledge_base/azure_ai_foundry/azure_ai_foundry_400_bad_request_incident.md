# Azure AI Foundry — HTTP 400 Bad Request Incident

---

## Overview

**HTTP 400 Bad Request** from Azure AI Foundry indicates the server **rejected the request before inference** because the payload or parameters violate the **API contract** for the selected `api-version`, **model deployment**, or **feature combination** (for example tools, response format, or multimodal parts). In **APIM → AKS → Foundry** architectures, 400 may originate from **Foundry** (true contract violation) or from **APIM** transforming the body incorrectly.

### What does 400 mean operationally?

- The request was **parsed enough** to determine it is invalid; this is not an auth failure (**401**) nor a quota throttle (**429**).
- Fixes are almost always **client**, **gateway policy**, or **version** alignment—not “scale out the cluster.”

---

## Symptoms and indicators

- **100%** failure for a specific **client version** or route while others succeed.
- **Spike** immediately after **SDK**, **OpenAPI**, or **api-version** upgrade.
- **APIM** trace shows 400 returned to client but **backend** to Foundry shows different status (policy bug).

---

## Log samples

```
2026-05-15T16:00:00.000Z [AzureAIFoundry][inference] http_status=400 error_type=invalid_request error_message="Unsupported parameter: 'foo' for this model" request_id=fr-400-01 deployment=gpt-4o-mini-prod
```

```json
{
  "error": {
    "code": "invalid_request_error",
    "message": "Invalid value for 'temperature': must be between 0 and 2.",
    "param": "temperature",
    "type": "invalid_request_error"
  }
}
```

---

## Root cause analysis

### Primary causes

1. **Unsupported parameters** for the deployment’s model family.
2. **Malformed JSON**: trailing commas, wrong types, missing `messages` array.
3. **Tool definitions** or **JSON schema** incompatible with model capabilities.
4. **APIM** template inserting null fields or stripping required headers such as `Content-Type: application/json`.
5. **Wrong api-version** in query string relative to request body schema.

### Common scenarios

1. **Copy-paste** from outdated documentation.
2. **Dual serialization** (double JSON encoding) in AKS middleware.
3. **Feature flag** enables tools in prod without staging validation.

---

## Troubleshooting steps

### Immediate actions

1. **Capture** raw HTTP request and response **sanitized** (remove secrets). Prefer **HAR** from controlled environment.

2. **Minimal repro** with `curl` using exact same `api-version` and body shape.

   ```bash
   curl -sS -D - \
     -H "api-key: $K" -H "Content-Type: application/json" \
     "https://<host>/openai/deployments/<dep>/chat/completions?api-version=2024-02-15-preview" \
     -d @minimal.json
   ```

3. **Compare** working staging vs failing prod: **deployment name**, **api-version**, **middleware** stack.

4. **APIM** — validate **set-body** and **rewrite-uri** policies; disable suspect policies in test slot.

5. **Log Analytics**

   ```kusto
   ContainerLog
   | where TimeGenerated > ago(3h)
   | where LogEntry contains "400" and LogEntry contains "Foundry"
   | project TimeGenerated, PodName, LogEntry
   ```

### Code review checklist

- [ ] Central DTO for Foundry requests; unit tests for serialization.
- [ ] Feature matrix: which parameters allowed per **model** version.

---

## Resolution actions

### Short-term fixes

1. **Revert** bad release or APIM revision.
2. **Patch** parameter validation in AKS before calling Foundry.
3. **Hotfix** documentation for integrators.

### Long-term solutions

1. **Contract tests** in CI against live or recorded Foundry schema.
2. **JSON Schema** validation in AKS prior to outbound call.
3. **Versioned** OpenAPI published to APIM developers.

---

## Prevention strategies

1. **Automated** compatibility tests on every `api-version` bump PR.
2. **Alert** on 400 ratio per deployment; page if above SLO.
3. **Shadow traffic** in canary slot with same body shapes as prod sample.

---

## Incident response checklist

### 0 to 15 minutes

- [ ] Confirm **400** not masked TLS or DNS errors.
- [ ] Identify first failing commit or config change.

### 15 to 60 minutes

- [ ] Ship fix or rollback; validate with curl and UI smoke tests.

### 1 to 24 hours

- [ ] RCA; add tests and monitoring.

---

## Advanced troubleshooting

### Group 400 by error param

If logs include JSON error bodies, parse `param` field in aggregation jobs to prioritize fixes (temperature vs tools vs messages).

---

## Related knowledge base files

- `azure_ai_foundry_422_unprocessable_entity_incident.md`
- `azure_ai_foundry_413_payload_too_large_incident.md`

Detailed incident guidance for **HTTP 400** on **Azure AI Foundry**.
