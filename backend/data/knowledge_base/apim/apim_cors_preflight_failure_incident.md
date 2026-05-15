# Azure API Management — CORS and Preflight (OPTIONS) Failure Incident

---

## Overview

Browser-based clients calling **APIM** require correct **Cross-Origin Resource Sharing (CORS)** configuration. Failures appear as **blocked** requests in browser devtools, **OPTIONS** preflight returning **4xx**, or **missing** `Access-Control-Allow-*` headers on **actual** responses. LLM **streaming** (SSE) may need explicit **`Access-Control-Allow-Headers`** for custom headers and **`Cache-Control`** considerations.

---

## Symptoms

- **Works** from Postman/curl but **fails** from web app on another origin.
- **OPTIONS** returns **401** if JWT validation runs before CORS policy allows anonymous preflight (common mis-ordering).

---

## Log samples

```
Method: OPTIONS
ResponseCode: 401
ApiId: llm-api-v1
OperationId: chat-completions
LastErrorReason: Unauthorized
```

---

## Root cause analysis

### Primary causes

1. **Policy order**: `validate-jwt` before **CORS** handling of OPTIONS.
2. **Missing** `cors` policy at correct scope (global vs API).
3. **Allow-Headers** list missing `Authorization`, `Content-Type`, or custom correlation headers.
4. **`expose-headers`** missing for clients reading `Request-Id` or streaming headers.

---

## Troubleshooting steps

1. **Browser** network tab: capture **OPTIONS** request/response headers.

2. **Reorder policies** per Microsoft guidance: typically handle **OPTIONS** early or use **cors** policy that integrates with gateway CORS settings (follow current docs for your APIM version).

3. **Portal** — **CORS** blade vs **policy** XML — avoid conflicting duplicate rules.

4. **Kusto**

   ```kusto
   ApiManagementGatewayLogs
   | where TimeGenerated > ago(6h)
   | where Method == "OPTIONS"
   | summarize count() by ResponseCode, ApiId
   ```

---

## Resolution actions

### Short-term

- Allow **OPTIONS** without JWT where safe; tighten on **POST** only.
- Expand **allowed origins** / headers with security review.

### Long-term

- **Automated** browser E2E tests against APIM **developer portal** or staging host.

---

## Prevention

- **Checklist** for any new **custom header** added by frontend team.

---

## Related files

- `apim_jwt_oauth_authentication_failure_incident.md`
- `apim_401_unauthorized_subscription_key_incident.md`

**CORS / preflight** incidents for **APIM**.
