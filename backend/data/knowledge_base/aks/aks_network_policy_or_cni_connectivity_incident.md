# AKS — NetworkPolicy or CNI Connectivity Incident

---

## Overview

**NetworkPolicy** (Calico, Cilium, Azure NPM) and **CNI** bugs can **drop** traffic between **pods**, from **ingress** to **pods**, or from **pods** to **APIs** / **private endpoints**. Symptoms mimic **application** bugs: **timeouts**, **RST**, partial **availability** when only certain **labels** are affected.

---

## Purpose

- Prove or disprove **L4/L3** policy as root cause.
- Restore **least privilege** without breaking **LLM** egress to Foundry / OpenAI / search.

---

## When to use this runbook

- **Sudden** connectivity loss after **policy** GitOps change or **CNI** upgrade.
- **Works** from one namespace, **fails** from another with identical app config.

---

## Symptoms

- **curl** from debug pod in **same** namespace succeeds; from **ingress-nginx** namespace fails.
- **kube-proxy** / **CNI** metrics show **drops** (engine-specific).

---

## Log samples

### Application container (connection timeout to dependency)

```
2026-05-15T16:00:00.000Z level=ERROR trace_id=9f8e7d6c pod=rag-gateway-7d9f8c6b4-xk2jq upstream=vector_search host=10.0.5.12 port=443 err="dial tcp 10.0.5.12:443: i/o timeout"
```

### Cilium (policy verdict — format varies by version)

```
level=info msg="Policy verdict log" flow=0xabc direction=egress action=deny policyName=llm-default-deny policyNamespace=llm dstIdentity=0 dstIP=10.0.5.12 dstPort=443 proto=TCP
```

### Calico / felix (deny — illustrative)

```
2026-05-15 16:01:05.000 [INFO][12345] felix_calc_graph.go:xxx: Validation failed; packet denied to 10.0.5.12 on port 443
```

### Azure NPM (iptables / npm log — high level)

```
2026-05-15T16:02:00.0000000Z npm: DENY on rule AZURE-NPM-EGRESS-xxx for POD IP 10.244.3.8 -> 10.0.5.12:443
```

### `kubectl describe networkpolicy` (does not show denies; use CNI tools)

```
Name:         llm-default-deny
Namespace:    llm
Spec:
  PodSelector:  {}
  PolicyTypes:
    Ingress
    Egress
```

### tcpdump / curl (debug pod — operator capture)

```
curl -sv --connect-timeout 3 https://10.0.5.12/ 2>&1 | tail -n 5
* Connected to 10.0.5.12 (10.0.5.12) port 443
* Empty reply from server
```

---

## Root cause analysis

### Primary causes

1. **Default deny** policy added without required **egress** to `kube-dns`, **API**, or **private endpoint** subnets.
2. **Label selector** mismatch between **pod** and **policy** (unintended match).
3. **CNI** version incompatibility with **Kubernetes** minor version after **AKS** upgrade.

### Secondary causes

1. **MTU** / **encapsulation** issues across **peered** VNets.

---

## Troubleshooting steps

1. **Confirm** NetworkPolicy resources:

   ```bash
   kubectl get networkpolicy -A
   kubectl describe networkpolicy NAME -n llm
   ```

2. **Temporary** isolate: clone policy in **staging**; **remove** suspect policy in **controlled** window if approved.

3. **Debug pod** with **curl** to **ClusterIP**, **FQDN**, and **private IP** of dependency.

4. **Azure NPM** / **Cilium** CLIs (per vendor docs) to trace **flow**.

5. **Correlate** timeline with **GitOps** commit or **AKS** maintenance.

---

## Resolution actions

### Short-term

- **Patch** policy with explicit **allow** rules (DNS, API, Foundry, ACR, Key Vault as per architecture).

### Long-term

- **Policy tests** in CI; **tiered** policies (baseline + app-specific); **diagram** of allowed egress.

---

## Prevention

- **Dry-run** `kubectl diff`; **canary** namespace with stricter policies first.

---

## Operational checklist (post-incident)

- [ ] **Inventory** of all egress dependencies attached to LLM chart.
- [ ] **Postmortem** item if policy bypassed in emergency—close with hardening.

---

## Related knowledge base files

- `aks_dns_coredns_or_in_cluster_service_discovery_failure_incident.md`
- `aks_connection_tls_or_upstream_timeout_from_pod_incident.md`
- `aks_ingress_and_tls_certificate_or_loadbalancer_incident.md`

**NetworkPolicy / CNI** incident for **AKS**.
