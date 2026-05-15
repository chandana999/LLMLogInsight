# AKS — CoreDNS or In-Cluster Service Discovery Failure Incident

---

## Overview

Pods resolve **Kubernetes Services** and often **external** names via **CoreDNS** (default on AKS). Failures manifest as **`ENOTFOUND`**, **5xx** from apps calling dependencies by **hostname**, or **readiness** failures when health checks use DNS. **Upstream** Foundry/OpenAI endpoints also fail if **egress** DNS is broken.

---

## Purpose

- Restore **name resolution** inside the cluster.
- Differentiate **CoreDNS** scaling issues from **NetworkPolicy** or **private DNS** zone misconfiguration.

---

## When to use this runbook

- **Intermittent** `getaddrinfo EAI_AGAIN` / `Name or service not known` in **app** logs.
- **CoreDNS** pods **CrashLoop** or **high CPU**.

---

## Symptoms

- **All namespaces** affected vs **single** namespace (helps isolate **custom** DNS configmaps).
- **External** resolution fails but **cluster.local** works (forwarding / upstream issue).

---

## Log samples

### Application container (DNS resolution failure)

```
2026-05-15T15:30:00.000Z level=ERROR trace_id=a1b2c3d4 upstream=vector_search op=resolve host=my-search.search.windows.net err="getaddrinfo EAI_AGAIN my-search.search.windows.net"
2026-05-15T15:30:01.200Z level=ERROR trace_id=a1b2c3d4 upstream=openai op=resolve host=my-openai.openai.azure.com err="ENOTFOUND my-openai.openai.azure.com"
```

### BusyBox / debug pod (`nslookup`)

```
Server:		10.0.0.10
Address:	10.0.0.10:53

** server can't find my-openai.openai.azure.com: NXDOMAIN
```

### CoreDNS container log

```
[ERROR] plugin/errors: 2 my-search.search.windows.net. A: read udp 10.244.0.5:45678->168.63.129.16:53: i/o timeout
[INFO] plugin/reload: Running configuration MD5 = 12ab34cd...
```

### Kubernetes Events (CoreDNS)

```
LAST SEEN   TYPE      REASON    OBJECT                    MESSAGE
5m          Warning   Unhealthy pod/coredns-7db8d9-abcde Readiness probe failed: Get "http://:8080/health": dial tcp 10.244.0.5:8080: connect: connection refused
```

### Log Analytics — `ContainerLogV2` (CoreDNS)

```
TimeGenerated: 2026-05-15T15:29:55Z
PodName: coredns-7db8d9-abcde
ContainerName: coredns
LogMessage: [ERROR] plugin/errors: 2 kubernetes.default.svc.cluster.local. A: server misbehaving
LogLevel: error
```

---

## Root cause analysis

### Primary causes

1. **CoreDNS** **replica** too low for QPS; **CPU limit** too aggressive.
2. **Custom** `Corefile` or **stubDomain** misconfiguration.
3. **Private DNS** for **Private Link** not linked to VNet where AKS runs.
4. **NetworkPolicy** blocking **UDP/TCP 53** to CoreDNS or from CoreDNS to upstream.

### Secondary causes

1. **Node** DNS loop with **systemd-resolved** (platform-specific mitigations in AKS docs).

---

## Troubleshooting steps

1. **CoreDNS** pod status:

   ```bash
   kubectl get pods -n kube-system -l k8s-app=kube-dns
   kubectl logs deploy/coredns -n kube-system --tail=200
   ```

2. **Test** from a debug pod:

   ```bash
   kubectl run -it --rm dns-debug --image=busybox:1.36 --restart=Never -- nslookup kubernetes.default
   ```

3. **Check** `kube-system` **ConfigMap** `coredns` for custom forwarders.

4. **Azure Private DNS**: verify **zone links** and **A** records for private endpoints used by workloads.

5. **Kusto**

   ```kusto
   ContainerLogV2
   | where TimeGenerated > ago(2h)
   | where PodName startswith "coredns"
   | where LogMessage contains "ERROR"
   | summarize count() by bin(TimeGenerated, 5m)
   ```

---

## Resolution actions

### Short-term

- **Scale** CoreDNS; raise **limits**; fix **forward** config; fix **Private DNS** association.

### Long-term

- **NodeLocal DNSCache** (AKS option) for high churn clusters; **monitor** DNS latency as **SLI**.

---

## Prevention

- **Chaos** or periodic DNS validation job from **canary** namespace.

---

## Operational checklist (post-incident)

- [ ] **Diagram** of forwarding path (CoreDNS → Azure DNS → Private zone).
- [ ] **Alert** on CoreDNS error rate.

---

## Related knowledge base files

- `aks_network_policy_or_cni_connectivity_incident.md`
- `aks_connection_tls_or_upstream_timeout_from_pod_incident.md`
- `vector_search_connection_dns_or_tls_failure_incident.md`

**CoreDNS / service discovery** incident for **AKS**.
