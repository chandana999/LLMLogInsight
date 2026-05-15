# Azure API Management — HTTP 502 Bad Gateway (Backend Unreachable) Incident

---

## Overview

**HTTP 502 Bad Gateway** from **APIM** typically means the gateway could not obtain a **valid HTTP response** from the configured **backend**: DNS failure, **TLS handshake** error, **connection refused**, **private link** misrouting, **AKS ingress** down, or backend returned malformed response APIM cannot parse. For LLM paths, also consider **WebSocket** or **streaming** configuration if used.

---

## Symptoms

- **502** for all operations hitting a specific **backend URL** while other APIs work.
- After **AKS** node pool upgrade, **ingress** IP change, or **cert** rotation without APIM update.

---

## Log samples

```
ResponseCode: 502
BackendResponseCode:
LastErrorReason: Backend connection failure
BackendURL: https://old-ingress.example.com/llm/v1/chat
TotalTime: 2103
```

---

## Root cause analysis

### Primary causes

1. **Wrong backend base URL** in APIM backend entity or policy `set-backend-service`.
2. **Private DNS** not resolving backend hostname from APIM compute (if using **self-hosted** gateway, different from managed).
3. **TLS** name mismatch (cert CN vs host).
4. **AKS** service or ingress controller crash.
5. **Network security groups** or **firewall** blocking APIM outbound to AKS public IP / ILB.

### Managed vs self-hosted gateway

- **Managed** APIM egress IPs are documented; AKS may need to **allowlist** those IPs on **NGINX** or cloud firewall.
- **Self-hosted** gateway runs in **your** network; routing follows your VNet rules.

---

## Troubleshooting steps

1. **Portal** — API **Settings** → **Web service URL**; test **Service URL** with **Test** tab from portal (respects network path from APIM).

2. **DNS resolution** from a host in same egress path as gateway (depends on architecture).

3. **curl** backend URL from jump box with same TLS SNI.

4. **Kusto**

   ```kusto
   ApiManagementGatewayLogs
   | where TimeGenerated > ago(6h)
   | where ResponseCode == 502
   | summarize count() by BackendURL, LastErrorReason, bin(TimeGenerated, 5m)
   | render timechart
   ```

5. **AKS**

   ```bash
   kubectl get ingress -A
   kubectl get svc -n <ns>
   kubectl describe ingress <name> -n <ns>
   ```

6. **APIM trace** for single failing call to see exact **backend connect** error.

---

## Resolution actions

### Short-term

- Fix **URL**, **cert**, or **firewall** rules; rollback AKS ingress change if needed.

### Long-term

- **IaC** for APIM backend URL from same source as DNS; health checks; multi-backend failover if supported.

---

## Prevention

- **Synthetic** probe per critical backend URL daily.

---

## Related files

- `apim_backend_aoai_foundry_failure_incident.md`
- `apim_certificate_mtls_or_custom_domain_incident.md`
- `apim_504_gateway_timeout_backend_slow_incident.md`

**HTTP 502** incident guidance for **APIM**.
