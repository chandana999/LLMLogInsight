# AKS — Healthy Cluster and Application Logs Baseline

---

## Overview

This document defines what **normal** looks like for **Azure Kubernetes Service (AKS)** when it fronts **LLM / RAG** workloads: **API server** reachable, **nodes** Ready, **pods** Running with **stable restart counts**, **ingress** serving TLS, and **logs** that include **correlation identifiers** across **APIM → AKS → Foundry / OpenAI / vector search**. Use it in the first minutes of an incident to decide whether the problem is **Kubernetes platform**, **network**, **auth**, or **application**.

---

## Purpose

- **Baseline comparison** for `kubectl` output, **events**, and **Azure Monitor / Log Analytics** queries.
- **Standardize** which log fields operators and apps must emit for cross-tier correlation.
- **Anchor** SLOs for pod availability, restart rate, and tail latency from dependencies.
- **Copy-paste triage**: every AKS knowledge base file under `aks/` includes a **`## Log samples`** section with representative lines (this baseline and all incident runbooks).

---

## When to use this baseline

- **Sev-1 / Sev-2** triage: compare live cluster state and log volume to this document.
- **Post-change** validation after node image upgrade, **CNI** change, or **ingress** cert rotation.
- **Design** of dashboards and **synthetic** canaries that run inside the cluster.

---

## Healthy cluster indicators

**Control plane and nodes**

- `kubectl get nodes` shows all nodes **Ready** (no long-running **NotReady**, **SchedulingDisabled** without a change ticket).
- **Kubernetes version** matches expected **supported** window for your org; no surprise **surge** upgrades.

**Workloads**

- Critical **Deployments** / **StatefulSets** show `AVAILABLE` equal to desired replicas.
- **Pod restart counts** stable near **zero** over 24h for steady-state services (excluding intentional rollouts).
- **HPA** (if used) is not pinned at **maxReplicas** for sustained periods without explanation.

**Networking**

- **CoreDNS** pods healthy; in-cluster **DNS** resolves internal `Service` names and external dependencies allowed by policy.
- **Ingress** or **Gateway API** reports **200/2xx** for health endpoints at expected rate.

**Observability**

- **Container Insights** (or equivalent) ingesting without **large** ingestion gaps.
- Application logs include **trace_id**, **deployment** (model), and **upstream** status when calling Foundry/OpenAI/search.

---

## Log samples

Use these patterns when comparing **live** `kubectl` output, **ingress** access logs, and **Log Analytics** rows to a known-good cluster.

### Application container (structured text — stdout)

LLM / RAG gateways should emit **correlation** and **upstream** fields on every request:

```
2026-05-15T10:00:00.123Z level=INFO trace_id=4bf92f3577b34da6 trace_flags=01 pod=rag-gateway-7d9f8c6b4-xk2jq ns=llm route=/v1/chat http_status=200 upstream=foundry latency_ms=842 foundry_request_id=fr-req-abc123
2026-05-15T10:00:01.456Z level=INFO trace_id=4bf92f3577b34da6 pod=rag-gateway-7d9f8c6b4-xk2jq ns=llm vector_hits=4 max_score=0.81 upstream=azure_search latency_ms=28
2026-05-15T10:00:02.001Z level=INFO trace_id=4bf92f3577b34da6 pod=rag-gateway-7d9f8c6b4-xk2jq ns=llm deployment=gpt-4o-mini tokens_prompt=1200 tokens_completion=180
```

### Application container (JSON — single line per event)

```
{"ts":"2026-05-15T10:00:03.100Z","level":"info","trace_id":"4bf92f3577b34da6","pod":"rag-gateway-7d9f8c6b4-xk2jq","event":"upstream_call","upstream":"openai","http_status":200,"duration_ms":910}
```

### Kubernetes Events (`kubectl get events -n llm --sort-by='.lastTimestamp'`)

Healthy pod lifecycle (no `Warning` storm):

```
LAST SEEN   TYPE     REASON      OBJECT                        MESSAGE
2m          Normal   Scheduled   pod/rag-gateway-7d9f8c6b4-xk2jq Successfully assigned llm/rag-gateway-7d9f8c6b4-xk2jq to aks-nodepool1-12345678-vmss00000a
2m          Normal   Pulling     pod/rag-gateway-7d9f8c6b4-xk2jq Pulling image "myregistry.azurecr.io/rag-gateway:1.4.2"
119s        Normal   Pulled      pod/rag-gateway-7d9f8c6b4-xk2jq Successfully pulled image in 3.2s
118s        Normal   Created     pod/rag-gateway-7d9f8c6b4-xk2jq Created container: app
118s        Normal   Started     pod/rag-gateway-7d9f8c6b4-xk2jq Started container app
```

### Ingress controller (NGINX-style access log)

```
203.0.113.10 - - [15/May/2026:10:00:05 +0000] "POST /v1/chat HTTP/2.0" 200 4521 "-" "MyLLMClient/1.0" 42 0.890 [llm-rag-gateway-8080] [] 10.244.2.18:8080 4521 0.891 200
```

### Cluster autoscaler (scale-out, healthy)

```
I0515 10:05:00.123456       1 scale_up.go:xxx] Scale-up: setting group eastus-aks-nodepool1 size to 6 instead of 5 (max: 20)
```

### Log Analytics — `ContainerLogV2` (example row shape)

Column names vary by workspace; treat as illustrative:

```
TimeGenerated: 2026-05-15T10:00:00Z
PodName: rag-gateway-7d9f8c6b4-xk2jq
ContainerName: app
LogMessage: 2026-05-15T10:00:00.123Z level=INFO trace_id=4bf92f3577b34da6 route=/health http_status=200
LogLevel: info
```

### Log Analytics — `KubeEvents` (healthy Normal)

```
TimeGenerated: 2026-05-15T10:00:10Z
Name: rag-gateway-7d9f8c6b4-xk2jq.abc123
Namespace: llm
Type: Normal
Reason: Started
Message: Started container app
```

---

## Metrics baseline table (tune to your SKU and workload)

| Signal | Example healthy pattern |
|--------|---------------------------|
| Node Ready | 100% of capacity nodes Ready |
| Pod phase Running (prod ns) | Desired replicas met |
| Container restart rate | Near zero outside deploys |
| CPU average (node pool) | Headroom below sustained peg |
| Memory working set | No sustained growth into OOM band |
| API server latency (if monitored) | Within historical band |
| Ingress 5xx rate | Near zero at health + main routes |

---

## How to collect logs (operators)

**Pod logs (current container)**

```bash
kubectl logs deploy/rag-gateway -n llm --tail=200 --timestamps
```

**Previous instance (after crash)**

```bash
kubectl logs deploy/rag-gateway -n llm --previous --tail=500 --timestamps
```

**All containers in a pod**

```bash
kubectl logs POD_NAME -n llm --all-containers=true --tail=300
```

**Follow during repro**

```bash
kubectl logs -f deploy/rag-gateway -n llm --since=10m
```

**Stream across pods (if `stern` installed)**

```bash
stern rag-gateway -n llm --since 15m
```

**Events (sorted)**

```bash
kubectl get events -n llm --sort-by='.lastTimestamp' | tail -n 50
```

**Describe pod (conditions, limits, last state)**

```bash
kubectl describe pod POD_NAME -n llm
```

---

## Log Analytics / Container Insights (Kusto) — healthy sampling patterns

Table names vary by agent version and workspace configuration; validate in your workspace. Common starting points:

**Recent errors in container logs**

```kusto
ContainerLogV2
| where TimeGenerated > ago(1h)
| where LogLevel in ("error", "Error", "ERROR", "fatal", "Fatal")
| summarize count() by PodName, ContainerName, bin(TimeGenerated, 5m)
| order by TimeGenerated desc
```

**Pod inventory snapshot**

```kusto
KubePodInventory
| where TimeGenerated > ago(10m)
| where Namespace == "llm"
| summarize arg_max(TimeGenerated, *) by PodName
| project PodName, PodStatus, Computer, ClusterName
```

**Cluster events (failures)**

```kusto
KubeEvents
| where TimeGenerated > ago(6h)
| where Type == "Warning"
| summarize count() by Reason, ObjectKind, Namespace
| order by count_ desc
```

---

## Correlation fields to standardize in AKS application logs

| Field | Why it matters |
|-------|----------------|
| `trace_id` / `span_id` | Tie to APIM / browser / mobile client |
| `pod` / `pod_name` | Pinpoint replica during rolling deploy |
| `node` | Isolate noisy neighbor or node image issues |
| `upstream` | foundry / openai / vector_search / apim |
| `http_status` / `upstream_status` | Split client vs dependency failures |
| `foundry_request_id` / `x-request-id` | Vendor support and quota cases |
| `region` | Multi-region failover analysis |

---

## Troubleshooting usage (healthy vs not)

1. Confirm **nodes** and **API server** health before deep-diving application code.
2. If **only one** dependency tier fails (for example Foundry **429**), keep **AKS** as correlation layer—do not treat as kube “outage.”
3. If **all pods** on one node fail networking, pivot to **node / CNI** runbooks.

---

## Prevention strategies

1. **Enforce** structured logging and trace propagation in **Helm** charts for all LLM-facing services.
2. **Dashboards**: node pressure + pod restarts + ingress 5xx + dependency latency on one page.
3. **Resource requests/limits** reviewed per workload class (gateway vs embedder vs batch indexer).

---

## Operational checklist (non-incident)

### Weekly

- [ ] Spot-check **ContainerLogV2** volume and cost; adjust sampling if needed.
- [ ] Review **Warning** events in production namespaces.
- [ ] Confirm **image pull secrets** and **ACR** token expiry dates.

### After platform upgrades

- [ ] Re-run **smoke** deploy + **canary** route through ingress.
- [ ] Compare **p95** dependency latency 24h before vs after.

---

## Related knowledge base files

- `aks_successful_deployment_rollout_and_pod_lifecycle_baseline.md`
- `aks_pod_crashloopbackoff_or_container_exit_incident.md`
- `aks_readiness_or_liveness_probe_failure_incident.md`
- `aks_dns_coredns_or_in_cluster_service_discovery_failure_incident.md`
- `aks_connection_tls_or_upstream_timeout_from_pod_incident.md`
- `aks_ingress_and_tls_certificate_or_loadbalancer_incident.md`
- `aks_kubernetes_api_server_throttling_or_error_incident.md`
- `azure_ai_foundry_healthy_service_baseline.md`
- `apim_healthy_gateway_baseline.md`

This document is the **primary log and health baseline** for **AKS** in this knowledge base.
