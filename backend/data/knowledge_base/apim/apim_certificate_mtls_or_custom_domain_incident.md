# Azure API Management — Certificate, TLS, mTLS, or Custom Domain Incident

---

## Overview

Incidents involving **TLS** between clients and **APIM custom domain**, **mutual TLS (client certificates)** between clients and APIM, or **TLS** between APIM and **backend** (custom CA, expired server cert on AKS ingress, **SNI** mismatch). Symptoms include **handshake failures**, **502**, or **curl: SSL certificate problem** from external monitors.

---

## Symptoms

- **All** traffic fails after **ingress** or **APIM** cert renewal.
- **mTLS** clients suddenly rejected after CA rotation.
- **Intermittent** failures on specific **cipher** suites (older clients).

---

## Log samples

```
ResponseCode: 502
LastErrorReason: TLS handshake failure
BackendURL: https://aks-ingress.example.com
```

---

## Root cause analysis

### Primary causes

1. **Expired** certificate on **custom domain** binding in APIM.
2. **Incomplete** certificate chain uploaded to APIM or AKS.
3. **Backend TLS** validation policy (`check-header` / `ssl-backend-pool`) misconfigured.
4. **SNI** not sent by legacy clients when required.

---

## Troubleshooting steps

1. **openssl s_client** from external host to APIM hostname and to backend hostname (follow security process).

2. **Portal** — APIM **Custom domains** and **Certificates**; renewal dates.

3. **AKS** ingress TLS secret expiry.

   ```bash
   kubectl get certificate -A
   kubectl describe certificate <name> -n <ns>
   ```

4. **Kusto** — correlate 502 with `LastErrorReason` containing TLS keywords.

---

## Resolution actions

### Short-term

- Re-upload **full chain**; fix **DNS**; renew **cert**; rollback ingress TLS change.

### Long-term

- **Automated** cert renewal (e.g. cert-manager); alerts at **30/14/7** days before expiry.

---

## Related files

- `apim_502_bad_gateway_backend_unreachable_incident.md`

**TLS / certificates / custom domains** for **APIM**.
