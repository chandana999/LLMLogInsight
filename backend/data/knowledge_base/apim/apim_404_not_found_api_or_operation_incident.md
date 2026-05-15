# Azure API Management — HTTP 404 Not Found (API, Revision, or Operation) Incident

---

## Overview

**HTTP 404 Not Found** from **APIM** usually means the **URL path**, **API revision**, or **operation** does not exist in the gateway configuration: wrong **API suffix**, **revision** not set as current, **mock** vs **real** backend mismatch, or **developer portal** cache confusion. For **LLM** proxies, also verify **wildcard** templates in `rewrite-uri`.

---

## Symptoms

- **404** immediately after **import** of new OpenAPI spec or **revision** change.
- **Works** on primary host but fails on **custom domain** routing rules.

---

## Log samples

```
ResponseCode: 404
LastErrorReason: Resource not found
Url: https://apim.example.azure-api.net/wrong-prefix/v1/chat
```

---

## Root cause analysis

### Primary causes

1. **Incorrect API URL suffix** in portal.
2. **Non-current** API revision published.
3. **Operation** template path mismatch (`{deployment}` segment).
4. **Routing** at **Application Gateway** in front of APIM pointing to wrong **base path**.

---

## Troubleshooting steps

1. **Portal** — APIs list; confirm **revision** marked current; test in **Test** tab.

2. **ARM / Git** export diff for recent routing changes.

3. **Kusto**

   ```kusto
   ApiManagementGatewayLogs
   | where TimeGenerated > ago(24h)
   | where ResponseCode == 404
   | summarize count() by Url, ApiId
   | top 20 by count_
   ```

---

## Resolution actions

### Short-term

- Fix suffix / revision; fix upstream Application Gateway path map.

### Long-term

- **Automated** smoke tests per **revision** before swap.

---

## Related files

- `apim_502_bad_gateway_backend_unreachable_incident.md`

**HTTP 404** at **APIM**.
