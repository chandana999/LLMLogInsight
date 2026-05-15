# AKS — Connection, TLS, or Upstream Timeout from Pod Incident

---

## Overview

Pods initiate **TLS** connections to **Azure OpenAI**, **Foundry**, **vector search**, **Key Vault**, and **APIM**. This runbook covers **timeouts**, **TLS handshake** failures, and **intermittent** resets **from the pod network path** when **DNS** is already ruled out (see DNS runbook). Often overlaps with **NetworkPolicy**, **private link**, or **egress** firewall rules.

---

## Purpose

- Isolate **client-side** (pod) network/TLS issues from **upstream** platform incidents.

---

## When to use this runbook

- Application logs show **`context deadline exceeded`**, **`TLS handshake failure`**, **`connection reset by peer`** to external HTTPS endpoints.
- **Same** URL works from **build agent** but not from **AKS**.

---

## Symptoms

- **Correlated** with **single** node pool or **region** (misconfigured **NAT** or **UDR**).
- **Spiky** failures matching **SNAT port** exhaustion patterns on large **NAT Gateway** / **LB** designs.

---

## Log samples

### Application — outbound TLS / timeout (Node.js style)

```
Error: connect ETIMEDOUT 20.232.xx.xx:443
    at TCPConnectWrap.afterConnect [as oncomplete] (net.js:xxx:16)
```

### Application — TLS handshake (wrong trust)

```
Error: unable to verify the first certificate
code: 'UNABLE_TO_VERIFY_LEAF_SIGNATURE'
```

### Application — Java style

```
javax.net.ssl.SSLHandshakeException: PKIX path building failed: sun.security.provider.certpath.SunCertPathBuilderException: unable to find valid certification path to requested target
```

### curl / openssl (debug pod)

```
* TLSv1.3 (OUT), TLS handshake, Client hello (1):
* TLSv1.3 (IN), TLS alert, unknown CA (48):
* SSL certificate problem: self signed certificate in certificate chain
curl: (60) SSL certificate problem: self signed certificate in certificate chain
```

### Azure Firewall / proxy (deny log — illustrative)

```
2026-05-15T20:00:01Z DENY TCP 10.244.3.12:52431 -> 20.232.xx.xx:443 rule=DefaultDenyOutbound threat_id=- msg="URL/AppId match: OpenAI category blocked"
```

### SNAT port exhaustion (platform-style message — varies)

```
connect() failed: Cannot assign requested address (EADDRNOTAVAIL)
```

### Application — HTTP client timeout to OpenAI

```
2026-05-15T20:05:00Z level=ERROR trace_id=sn1 upstream=openai url=https://my-openai.openai.azure.com/openai/deployments/gpt-4o/chat/completions err="context deadline exceeded" client_timeout_ms=120000
```

---

## Root cause analysis

### Primary causes

1. **Firewall** / **UDR** forcing traffic through **NVA** that blocks or **MIM** TLS incorrectly.
2. **Private Link** for Azure OpenAI / Search: **DNS** resolves public IP from pod but **route** expects private (split-horizon misconfig).
3. **SNAT** exhaustion on **outbound** path for bursty parallel completions.
4. **Corporate** TLS inspection CA not trusted in **container** trust store.

### Secondary causes

1. **HTTP proxy** env vars inconsistent between **init** and **app** containers.

---

## Troubleshooting steps

1. **curl/openssl** from **ephemeral debug** pod in **same** namespace and **node pool**:

   ```bash
   kubectl run -it --rm net-debug --image=curlimages/curl:8.5.0 --restart=Never -- \
     curl -svo /dev/null https://xxx.openai.azure.com/openai/deployments/DEPLOYMENT/chat/completions
   ```

2. **Compare** **resolved IP** (public vs private) with architecture intent.

3. **Azure Firewall** / **NSG** logs for **deny** on **443** to service tag ranges (validate against current Microsoft documentation for service tags).

4. **Scale** / **NAT** configuration review if **ephemeral** source port exhaustion suspected.

5. **Application** **timeout** values vs **APIM** / **ingress** timeouts (full chain alignment).

---

## Resolution actions

### Short-term

- Fix **routing** / **private DNS**; add **SNAT** capacity; import **CA** cert to trust store if required; increase **timeouts** only after confirming upstream health.

### Long-term

- **Dedicated** egress for LLM workloads; **connection pooling** where protocol allows; **retry with backoff** respecting **429** guidance.

---

## Prevention

- **Architecture** diagram for **egress** path; **automated** checks from **canary** pod to each dependency.

---

## Operational checklist (post-incident)

- [ ] **End-to-end** timeout budget documented (client → APIM → AKS → Foundry).
- [ ] **Correlation** ids verified across tiers in sample trace.

---

## Related knowledge base files

- `aks_dns_coredns_or_in_cluster_service_discovery_failure_incident.md`
- `aks_network_policy_or_cni_connectivity_incident.md`
- `vector_search_connection_dns_or_tls_failure_incident.md`
- `apim_504_gateway_timeout_backend_slow_incident.md`

**Pod egress TLS / timeout** incident for **AKS**.
