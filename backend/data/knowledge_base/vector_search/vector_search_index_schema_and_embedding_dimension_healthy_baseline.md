# Vector Search — Index Schema and Embedding Dimension Healthy Baseline

---

## Overview

Vector indexes require **consistent dimensions** between **query embeddings** and **stored vectors**, plus aligned **distance metrics** (cosine, dot product, Euclidean) and **normalized** vs **raw** vector conventions. This baseline defines **healthy** configuration checks before any incident involving **dimension mismatch** or **wrong metric**.

---

## Healthy configuration checklist

- [ ] **Embedding model** output dimension **D** matches index field dimension **D**.
- [ ] **Same model** (or documented compatible model) used for **ingestion** and **query**.
- [ ] **Normalization** policy documented (e.g. L2 unit vectors for cosine).
- [ ] **Distance / similarity** configuration matches model vendor guidance.
- [ ] **Metadata** fields used for **filters** (`doc_id`, `tenant_id`) indexed with correct filterable flags.

---

## Azure AI Search — vector field sketch (illustrative)

```json
{
  "name": "contentVector",
  "type": "Collection(Edm.Single)",
  "searchable": true,
  "dimensions": 1536,
  "vectorSearchProfile": "default-profile"
}
```

Confirm `dimensions` matches embedding length for every index version in production.

---

## Qdrant — collection params (illustrative)

- **Vector size** = embedding dimension.
- **Distance** = Cosine / Dot / Euclid consistent with training.

---

## Validation tests

1. **Single-point** upsert with known vector; **query** with same vector; expect top hit self-match (distance ~0 or score ~1 depending on metric).

2. **Batch** validation script after reindex: random sample of ids round-trip.

---

## Prevention

- **CI** assertion: embedding API returns length **D** before bulk upload job starts.
- **IaC** for index schema stored in Git with PR review.

---

## Related files

- `vector_search_dimension_mismatch_embedding_vs_index_incident.md`
- `vector_search_healthy_service_baseline.md`

**Schema and dimension healthy baseline** for **vector search**.
