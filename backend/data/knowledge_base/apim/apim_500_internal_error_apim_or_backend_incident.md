# Azure API Management — HTTP 500 Internal Server Error (APIM or Backend) Incident

---

## Overview

**HTTP 500** returned to the client may originate from **APIM itself** (policy runtime error, gateway fault) or be **forwarded** from the **backend** (`BackendResponseCode` also 500). GatewayLogs and **APIM trace** are essential to split responsibility quickly.

---

## Symptoms

- **500** spike after **policy** deployment → suspect APIM-side.
- **500** with **BackendResponseCode=500** and high **BackendTime** → suspect AKS/OpenAI.

---

## Log samples

### APIM-side (illustrative)

```
ResponseCode: 500
BackendResponseCode:
LastErrorReason: Expression value evaluation failed
```

### Backend-side (illustrative)

```
ResponseCode: 500
BackendResponseCode: 500
BackendTime: 842
```

---

## Root cause analysis

### Primary causes

1. **Policy** exception (`apim_policy_expression_runtime_error_incident.md`).
2. **Backend** application or OpenAI **500** (`apim_backend_aoai_foundry_failure_incident.md`).
3. **Transient** APIM platform fault (rare; check service health).

---

## Troubleshooting steps

1. **Classify** using `BackendResponseCode` emptiness vs value.

2. **Trace** failing request.

3. **Kusto**

   ```kusto
   ApiManagementGatewayLogs
   | where TimeGenerated > ago(6h)
   | where ResponseCode == 500
   | extend be = tostring(BackendResponseCode)
   | summarize count() by isempty(be), be, LastErrorReason
   ```

4. **Correlate** with AKS and OpenAI logs using **CorrelationId** if propagated.

---

## Resolution actions

### Short-term

- Roll back **policy** or **backend** release based on classification.

### Long-term

- **SLO** dashboards split APIM vs backend 500.

---

## Related files

- `apim_policy_expression_runtime_error_incident.md`
- `apim_backend_aoai_foundry_failure_incident.md`

**HTTP 500** at **APIM** (split attribution).
