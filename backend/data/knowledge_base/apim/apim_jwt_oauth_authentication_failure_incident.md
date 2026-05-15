# Azure API Management — JWT or OAuth Authentication Failure Incident

---

## Overview

This incident class covers **`validate-jwt`** failures, **OAuth2** (`authenticate-authorization` / token validation) errors, missing **Bearer** tokens, wrong **audience** / **issuer**, **clock skew**, and misconfigured **openid-config** URLs. Clients see **401 Unauthorized** (or **403** when additional `validate-azure-ad-token` / scope checks fail) at **APIM** before traffic reaches **AKS**.

---

## Symptoms

- **401** immediately after **Entra** app config change, **secret** rotation, or **tenant** migration.
- **Intermittent** 401 at token **refresh** boundary if client refresh broken.
- **Works** with subscription key path but fails on **OAuth**-only product.

---

## Log samples

```
ResponseCode: 401
LastErrorReason: JWT validation failed
ApiId: llm-api-v1
OperationId: chat-completions
```

---

## Root cause analysis

### Primary causes

1. **Wrong `openid-config` URL** or **required-claims** too strict.
2. **Audience (`aud`)** mismatch between token and APIM policy.
3. **Issuer (`iss`)** mismatch for multi-tenant vs single-tenant apps.
4. **Clock skew** on client devices for mobile apps.
5. **APIM** not receiving `Authorization: Bearer` because **CORS** or **browser** stripped preflight incorrectly (see CORS doc).

---

## Troubleshooting steps

1. **Decode JWT** (use jwt.ms or internal tooling) with **redacted** tokens; verify `aud`, `iss`, `exp`, `nbf`, `tid`.

2. **Portal** — validate policy `validate-jwt` block: `header-name`, `failed-validation-httpcode`, `require-expiration-time`.

3. **APIM trace** with reproducing token (non-prod preferred).

4. **Kusto**

   ```kusto
   ApiManagementGatewayLogs
   | where TimeGenerated > ago(6h)
   | where ResponseCode == 401
   | where LastErrorReason contains "JWT" or LastErrorReason contains "OAuth"
   | summarize count() by ApiId, OperationId
   ```

5. **Entra** app registration — redirect URIs, **expose an API** scopes, **authorized** client apps.

---

## Resolution actions

### Short-term

- Fix **audience/issuer** in policy; align **openid-config** URL.
- Extend **clock skew** tolerance if documented safe (`require-scopes` / `clock-skew` attributes per policy version).

### Long-term

- **Automated** token contract tests in CI; **rotation** runbooks for client secrets with overlap.

---

## Prevention

- **Synthetic** OAuth login + APIM call in staging matching prod **scopes**.

---

## Related files

- `apim_403_forbidden_policy_or_scope_incident.md`
- `apim_cors_preflight_failure_incident.md`

**JWT / OAuth authentication** failures at **APIM**.
