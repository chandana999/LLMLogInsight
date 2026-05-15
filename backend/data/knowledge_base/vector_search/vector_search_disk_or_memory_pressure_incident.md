# Vector Search — Disk or Memory Pressure (OOM, Slow Queries, Evictions) Incident

---

## Overview

Vector engines are **memory** and **I/O** heavy. **Azure AI Search** can hit **storage** or **compute** limits depending on SKU and index growth. **Self-hosted Qdrant** (or similar) can run **out of memory**, **thrash disk**, or hit **volume IOPS** limits. Symptoms include **503**, **pod restarts**, **sharp latency** increases, or **eviction** of collections/segments—often correlated with **bulk ingest**, **HNSW** parameter changes, or **replica** loss.

---

## Symptoms

- **OOMKilled** on Qdrant / sidecar containers; **restart loops** on a subset of nodes.
- **p95** / **p99** query latency climbs while **CPU** looks moderate (I/O wait).
- **Disk** usage **>80–90%** or sustained **high** read latency on data volumes.
- **Azure AI Search** diagnostics or support indicators of **capacity** pressure (per Microsoft guidance for your tier).

---

## Log samples

```
2026-05-22T07:30:00Z [qdrant] level=error msg="Cannot allocate memory" collection=kb_chunks
```

```
2026-05-22T07:30:02Z [k8s] pod=qdrant-2 reason=OOMKilled exitCode=137
```

---

## Root cause analysis

### Primary causes

1. **Index** or **collection** grew faster than capacity planning (more vectors, larger payloads, more filters).
2. **HNSW** / quantization settings tuned for recall at the cost of **RAM** and **build** cost.
3. **Concurrent** bulk upserts plus **high QPS** on the same nodes.
4. **Insufficient** PVC size or **low** IOPS tier for the data disk.
5. **Memory leaks** in custom sidecars or **large** batch sizes holding full responses in memory.

---

## Troubleshooting steps

1. Correlate **latency** with **memory**, **disk**, and **I/O** metrics on the search service or **AKS** nodes.

2. For **Kubernetes**: `kubectl top pod`, describe pod for **OOM**, inspect **PVC** usage and limits.

3. Identify **bursty** writers (indexer, re-embedding jobs) overlapping with **peak** user traffic.

4. **Azure AI Search**: review **partition** / **SKU** sizing guidance; check index statistics and vector storage growth.

5. **Kusto** on application logs for **batch size**, **response size**, and **concurrent** upsert workers.

---

## Resolution actions

### Short-term

- **Scale** replicas or VM SKU; **expand** disk; **throttle** bulk ingest; **restart** unhealthy members after confirming quorum safety.

### Long-term

- **Right-size** HNSW / quantization; **schedule** heavy jobs off-peak; **alerts** on disk and memory headroom; **separate** ingest from query tiers where possible.

---

## Related files

- `vector_search_quota_and_latency_healthy_baseline.md`
- `vector_search_429_or_throttling_rate_limit_incident.md`
- `vector_search_503_service_unavailable_incident.md`
- `vector_search_504_or_query_timeout_incident.md`

**Disk / memory pressure** incidents for **vector search**.
