# Azure API Management — HTTP 503 Service Unavailable (Gateway or Backend) Incident

---

## Overview

**HTTP 503** at **APIM** can indicate **APIM capacity** limits (scale/unit exhaustion in extreme cases), **maintenance**, **backend pool** all unhealthy, or **forwarded** 503 from AKS/OpenAI. Use **GatewayLogs**, **resource health**, and **capacity metrics** together.

---

## Symptoms

- **503** across **all** APIs on instance → platform or capacity.
- **503** for one **backend URL** only → targeted outage.

---

## Log samples

```
ResponseCode: 503
LastErrorReason: Service unavailable
BackendResponseCode: 503
BackendURL: https://aks-ingress.example.com
```

---

## Root cause analysis

### Primary causes

1. **Backend** overload or **pod** crash loops.
2. **APIM** **developer** SKU throttling (if applicable to your tier story).
3. **Regional** incident.

---

## Troubleshooting steps

1. **Azure Resource Health** for APIM service.

2. **Capacity / metrics** for APIM units.

3. **AKS** health for affected backend host only.

4. **Kusto**

   ```kusto
   ApiManagementGatewayLogs
   | where TimeGenerated > ago(6h)
   | where ResponseCode == 503
   | summarize count() by BackendURL, LastErrorReason, bin(TimeGenerated, 5m)
   ```

---

## Resolution actions

### Short-term

- Scale APIM **units** if capacity-bound (per Microsoft guidance); fix backend availability.

### Long-term

- **Multi-region** APIM or traffic manager patterns if required by RTO.

---

## Related files

- `apim_502_bad_gateway_backend_unreachable_incident.md`
- `apim_429_rate_limit_by_key_or_quota_incident.md`

**HTTP 503** at **APIM**.
