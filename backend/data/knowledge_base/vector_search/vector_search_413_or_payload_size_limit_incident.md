# Vector Search — HTTP 413 or Payload / Field Size Limit Incident

---

## Overview

Very large **payloads** (oversized documents during upload, huge **metadata** fields, or batch requests exceeding service limits) can produce **HTTP 413** or **400** with payload-size messaging depending on engine. **Azure AI Search** has document size limits per index configuration; **batch** uploads can exceed maximum batch size.

---

## Symptoms

- Indexing job fails on **specific large PDFs** or attachments.
- **400/413** only on **upload** path, not search path.

---

## Troubleshooting steps

1. Measure **document JSON** size before upload.

2. Split **batch** size in indexer or custom uploader.

3. **Portal** — inspect index schema for **field** max lengths if using large strings.

4. Review **skillset** output field sizes (OCR text explosion).

---

## Resolution actions

### Short-term

- Chunk documents smaller; strip redundant fields; increase limits if engine supports and policy allows.

### Long-term

- **Pre-flight** size validator in ingestion pipeline.

---

## Related files

- `vector_search_azure_ai_search_indexer_or_skillset_failure_incident.md`

**Payload / size limit** incidents for **vector search** ingestion.
