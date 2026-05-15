# AKS — Ingress, TLS Certificate, or Load Balancer Incident

---

## Overview

**Ingress controllers** (NGINX, App Gateway ingress, **Gateway API**) terminate **TLS** and route to **Services**. Failures include **cert expiry**, **wrong** `host` rule, **annotation** mis-set **timeouts** for **streaming** LLM responses, or **health probe** mismatch on **Azure Load Balancer** fronting **NodePort**/direct nodes.

---

## Purpose

- Restore **HTTPS** edge and correct **routing** to RAG/LLM pods.
- Tune **timeouts** for **long** completions without masking backend failures.

---

## When to use this runbook

- Clients see **certificate errors**, **502/504** at edge, or **WebSocket** disconnects.
- **ACME/Let's Encrypt** orders **fail** in cert-manager logs.

---

## Symptoms

- **`NET::ERR_CERT_DATE_INVALID`** in browser.
- **504** only on **long** chat completions (idle timeout too low).
- **404** from ingress while **in-cluster** `curl` to **Service** works.

---

## Log samples

### Ingress controller (NGINX — SSL expiry)

```
W0515 17:00:00.123456       7 controller.go:xxx] SSL certificate for host "api.example.com" expired (2026-05-10 23:59:59 +0000 UTC)
```

### cert-manager (`kubectl describe certificate`)

```
Events:
  Type     Reason        Age   From                                       Message
  ----     ------        ----  ----                                       -------
  Warning  FailedOrder   5m    cert-manager-challenges/challenges-xxx     Accept challenge failed: 403 urn:ietf:params:acme:error:unauthorized
```

### Ingress access log (499 client disconnect — streaming)

```
203.0.113.44 - - [15/May/2026:17:05:12 +0000] "POST /v1/chat HTTP/2.0" 499 0 "-" "LLMClient/2" 901 120.000 [llm-rag-gateway-8080] [] 10.244.2.18:8080 0 120.001 -
```

### Ingress error log (upstream timeout)

```
2026/05/15 17:06:00 [error] 21#21: *9900 upstream timed out (110: Operation timed out) while reading upstream, client: 203.0.113.44, server: api.example.com, request: "POST /v1/chat HTTP/2.0", upstream: "http://10.244.2.18:8080/v1/chat"
```

### Application behind ingress (slow path)

```
2026-05-15T17:06:00.000Z level=INFO trace_id=xyz route=/v1/chat stream=true first_token_ms=8500
```

### Azure Load Balancer health probe (platform message — illustrative)

```
Backend health: Unhealthy — probe path /health returned HTTP 503 for backend pool llm-ingress
```

---

## Root cause analysis

### Primary causes

1. **Certificate** not renewed (`cert-manager` **Challenge** failed, **DNS-01** misconfigured).
2. **Ingress** `host` mismatch vs **APIM** or client **Host** header.
3. **`proxy-read-timeout`** / **`proxy-send-timeout`** shorter than **LLM** max latency.
4. **Backend** **Service** `port` or **named port** wrong after Helm refactor.

### Secondary causes

1. **Azure LB** **health probe** hits **wrong** path → nodes removed from rotation.

---

## Troubleshooting steps

1. **Ingress** describe for **events** and **TLS** section:

   ```bash
   kubectl describe ingress -n llm
   ```

2. **cert-manager** (if used):

   ```bash
   kubectl get certificate,certificaterequest,order,challenge -n llm
   kubectl describe certificate TLS_NAME -n llm
   ```

3. **Controller** logs:

   ```bash
   kubectl logs deploy/ingress-nginx-controller -n ingress-nginx --tail=200
   ```

4. **Test** TLS from outside:

   ```bash
   curl -v https://api.example.com/health --resolve api.example.com:443:PUBLIC_IP
   ```

5. **Compare** **APIM** backend URL **SNI** vs cert **CN/SAN**.

---

## Resolution actions

### Short-term

- **Renew** cert (fix **ACME** challenge); fix **ingress** rules; raise **timeouts** for streaming routes; fix **Service** port.

### Long-term

- **Short-lived** cert automation with **alerts** at **T-30d**; **IaC** for ingress annotations per **SLO**.

---

## Prevention

- **Synthetic** TLS expiry checks; **staging** mirrors production **hostname** patterns.

---

## Operational checklist (post-incident)

- [ ] **Timeout** values documented per route (`/v1/chat` vs `/health`).
- [ ] **Runbook** link in APIM backend doc for **504** correlation.

---

## Related knowledge base files

- `apim_502_bad_gateway_backend_unreachable_incident.md`
- `apim_504_gateway_timeout_backend_slow_incident.md`
- `aks_readiness_or_liveness_probe_failure_incident.md`
- `aks_connection_tls_or_upstream_timeout_from_pod_incident.md`

**Ingress / TLS / load balancer** incident for **AKS**.
