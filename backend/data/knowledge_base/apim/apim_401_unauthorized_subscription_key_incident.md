# Azure API Management — HTTP 401 Unauthorized (Subscription Key or Auth Policy) Incident

---

## Overview

**HTTP 401 Unauthorized** at **APIM** usually means the request failed **gateway authentication** before reaching the backend: missing or invalid **`Ocp-Apim-Subscription-Key`** (or legacy **`subscription-key`** header), wrong **header name** configured in policy, **product** not associated with API, or **JWT** validation failed (see dedicated JWT doc). This playbook focuses on **subscription key** and **basic APIM auth** paths common for **internal** LLM BFFs.

---

## Symptoms

- **401** on all calls from a **mobile** app build after header rename.
- **401** only for **external** partners using wrong **product** subscription.

---

## Log samples

```
ResponseCode: 401
LastErrorReason: Access denied due to missing subscription key
ApiId: llm-api-v1
Method: POST
```

---

## Root cause analysis

### Primary causes

1. **Header** not sent by client (`Ocp-Apim-Subscription-Key`).
2. **Key** rotated in portal but **mobile** config not updated.
3. **Policy** `check-header` expects different header name than client sends.
4. **Subscription** disabled or **expired** (if using term-based products).

---

## Troubleshooting steps

1. **curl** with explicit header:

   ```bash
   curl -sS -D - -o /dev/null \
     -H "Ocp-Apim-Subscription-Key: $KEY" \
     -H "Content-Type: application/json" \
     "https://<apim-host>/llm/v1/health"
   ```

2. **Portal** — **Subscriptions** under Product; confirm **enabled** and tied to user/partner.

3. **Kusto**

   ```kusto
   ApiManagementGatewayLogs
   | where TimeGenerated > ago(6h)
   | where ResponseCode == 401
   | summarize count() by ApiId, OperationId, LastErrorReason
   ```

4. **APIM trace** for failing call to see which **authentication** policy failed.

---

## Resolution actions

### Short-term

- Fix client header; re-enable subscription; fix policy `check-header`.

### Long-term

- **OAuth** migration for external; keys in **Key Vault** referenced via **Named Values** with rotation automation.

---

## Related files

- `apim_jwt_oauth_authentication_failure_incident.md`
- `apim_cors_preflight_failure_incident.md`

**HTTP 401** (subscription key / gateway auth) for **APIM**.
