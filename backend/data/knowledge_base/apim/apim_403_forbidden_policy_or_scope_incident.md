# Azure API Management — HTTP 403 Forbidden (Policy, Scope, or IP Rules) Incident

---

## Overview

**HTTP 403 Forbidden** at **APIM** means the caller passed initial authentication but a **policy** denied access: **`ip-filter`**, **`check-header`**, **`validate-jwt`** with failed **required scopes**, **`rewrite-uri`** combined with **route** deny rules, or **custom** `return-response` policies. Distinguish from **backend 403** using **BackendResponseCode** in GatewayLogs.

---

## Symptoms

- **403** only from certain **IP ranges** (corporate VPN vs public).
- **403** after adding **required claim** in JWT policy.

---

## Log samples

```
ResponseCode: 403
LastErrorReason: IP address not allowed
ClientIP: 198.51.100.10
```

---

## Root cause analysis

### Primary causes

1. **`ip-filter`** missing new **APIM egress** or partner IP ranges.
2. **JWT** missing **scope** / **role** claim required by policy.
3. **`check-header`** for internal **API key** mismatch.
4. **Product** subscription lacks **API** scope (if using newer access control features).

---

## Troubleshooting steps

1. **Policy XML** search for `ip-filter`, `return-response`, `validate-jwt`, `choose/when`.

2. **Trace** with reproducing identity.

3. **Kusto**

   ```kusto
   ApiManagementGatewayLogs
   | where TimeGenerated > ago(6h)
   | where ResponseCode == 403
   | summarize count() by LastErrorReason, ApiId
   ```

---

## Resolution actions

### Short-term

- Adjust **ip-filter** allowlist; fix **JWT** scope requirements; fix **header** checks.

### Long-term

- **IaC** for IP lists; automated tests for **claims** present in tokens for each client type.

---

## Related files

- `apim_jwt_oauth_authentication_failure_incident.md`
- `apim_401_unauthorized_subscription_key_incident.md`

**HTTP 403** at **APIM**.
