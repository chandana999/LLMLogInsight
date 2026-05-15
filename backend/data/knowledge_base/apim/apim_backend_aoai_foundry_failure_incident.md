# Azure API Management — Backend Azure OpenAI or Foundry Failure Incident

---

## Overview

APIM may route **directly** to **Azure OpenAI** (`*.openai.azure.com`) or **Azure AI Foundry** endpoints, or more commonly to **AKS** which then calls those services. This playbook covers diagnosing when **GatewayLogs** show **502/504/429/401** as **BackendResponseCode** from the cognitive endpoint, versus failures originating in **APIM policy** before forward.

---

## Symptoms

- **BackendResponseCode** matches OpenAI/Foundry error (e.g. **429**, **401**).
- **BackendTime** high with **200** or **5xx** from backend.
- **Policy** injects `api-key` incorrectly → **401** at backend.

---

## Log samples

```
ResponseCode: 429
BackendResponseCode: 429
BackendURL: https://myopenai.openai.azure.com/openai/deployments/gpt-4o-mini/chat/completions
TotalTime: 120
BackendTime: 95
```

---

## Root cause analysis

### Primary causes

1. **Missing or wrong** `api-key` / `Authorization` forwarded by APIM `set-header`.
2. **OpenAI** quota / TPM limits (see `azure_openai_429_rate_limit_quota_incident.md`).
3. **Foundry** throttling or deployment misconfiguration (see Foundry KB).
4. **TLS** or **private endpoint** issues from APIM managed gateway egress to cognitive endpoints.

---

## Troubleshooting steps

1. **Isolate** APIM vs backend: compare **ResponseCode** vs **BackendResponseCode**.

2. **Trace** — verify outbound headers to backend.

3. **Named Value** for API key — confirm not expired; compare to portal key.

4. **Kusto**

   ```kusto
   ApiManagementGatewayLogs
   | where TimeGenerated > ago(6h)
   | where BackendURL contains "openai.azure.com" or BackendURL contains "services.ai.azure.com"
   | summarize count() by BackendResponseCode, ResponseCode
   ```

5. **Network** — confirm APIM **managed** gateway egress allows destination (public internet or private link design).

---

## Resolution actions

### Short-term

- Fix **headers** or **URL** template; tune **timeouts**; coordinate with OpenAI/Foundry quota playbooks.

### Long-term

- Prefer **AKS** BFF pattern for secret management if direct APIM→OpenAI is operationally heavy.

---

## Related files

- `apim_502_bad_gateway_backend_unreachable_incident.md`
- `apim_504_gateway_timeout_backend_slow_incident.md`
- Azure OpenAI / Foundry KB folders

**Backend OpenAI / Foundry** failures through **APIM**.
