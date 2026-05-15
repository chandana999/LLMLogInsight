# Azure AI Foundry — Content Filter Blocked or Altered Response Incident

---

## Overview

**Responsible AI** and **content management** features on Azure AI Foundry (and underlying model policies) can **block**, **redact**, or **alter** model output—or refuse a request—based on **content safety** rules. A critical operational detail is that many outcomes appear as **HTTP 200** with a **non-success semantic state** in the JSON body (`finish_reason=content_filter`, empty assistant message, or nested `content_filter_results`). Teams that only alert on **HTTP 5xx** will **miss** these incidents even while users see “the bot said nothing.”

### What is a content filter incident?

- **True positive**: harmful or policy-violating input/output correctly blocked.
- **False positive**: benign content blocked due to **overly strict** policy tier, **language** edge cases, or **domain** vocabulary (healthcare, law enforcement training, etc.).
- **Partial filter**: model output truncated or replaced with safe fallback text.

### Why correlate with APIM and AKS?

- **APIM** may log **200** with large response size drop when body is empty.
- **AKS** may log “empty completion” exceptions in app code that assumes non-null assistant content.

---

## Symptoms and indicators

- User-visible **blank reply**, **“I can’t help with that”** templated string, or sudden **drop in average response length**.
- **Spike** in blocked category in safety or content filter metrics (if exported to Monitor).
- **Support** tickets cluster on specific **topics** or **locales** after policy change.
- **finish_reason** distribution shifts toward **content_filter** in sampled logs.

---

## Log samples

### Inference log (HTTP 200 with filter outcome)

```
2026-05-15T14:00:00.000Z [AzureAIFoundry][inference] http_status=200 finish_reason=content_filter deployment=gpt-4o-mini-prod request_id=fr-cf-001 trace_id=corr-ui-7788
2026-05-15T14:00:00.050Z [foundry][policy] content_filter=hate action=block severity=high request_id=fr-cf-001
```

### Response JSON (illustrative — fields vary)

```json
{
  "id": "chatcmpl-example",
  "choices": [
    {
      "finish_reason": "content_filter",
      "index": 0,
      "message": { "role": "assistant", "content": "" }
    }
  ],
  "usage": { "prompt_tokens": 120, "completion_tokens": 0, "total_tokens": 120 }
}
```

### AKS application log

```
2026-05-15T14:00:00.200Z [ns=prod][pod=chat-api][WARN] Empty assistant content after Foundry 200 trace_id=corr-ui-7788 user_segment=enterprise
```

---

## Root cause analysis

### Primary causes

1. **Policy tier** too strict for product requirements.
2. **Prompt injection** attempts or toxic user content (**true positive**).
3. **Retrieval** (RAG) injecting borderline third-party text into context.
4. **Multimodal** inputs triggering image or text categories unexpectedly.
5. **Mis-handled** API response in app code treating filtered output as error.

### Common scenarios

1. **Policy update** rolled region-wide; false positives jump.
2. **New vertical** (e.g. mental health keywords) without policy tuning.
3. **Jailbreak** strings in enterprise paste attachments.

---

## Troubleshooting steps

### Immediate actions

1. **Inspect actual JSON** returned to AKS (redact PII; use secure log sink). Confirm `finish_reason` and any `content_filter_results` structure.

2. **Sample prompts** from affected **trace_id** (with privacy review). Classify true vs false positive rate qualitatively.

3. **Metrics and dashboards**

   - If you emit custom metrics: `content_filter_block_total`, breakdown by **category** if allowed by governance.
   - Compare block rate **before and after** known releases or policy changes.

4. **Log Analytics**

   ```kusto
   ContainerLog
   | where TimeGenerated > ago(6h)
   | where LogEntry contains "content_filter" or LogEntry contains "finish_reason"
   | project TimeGenerated, PodName, LogEntry
   | take 500
   ```

5. **Portal**

   - Review Foundry / project **content filter** or **safety** settings (names vary by product surface).
   - Confirm which **policy** applies to the deployment in question.

### Application code review

- [ ] Null-safe handling of **assistant.content**.
- [ ] User-facing message when `finish_reason=content_filter` with support link.
- [ ] Do not infinite-retry filtered responses (wastes TPM).

---

## Resolution actions

### Short-term fixes

1. **Tune** policy tier or category scope with **governance approval**.
2. **Improve** RAG sanitization or **blocklist** for known benign phrases that false-trigger.
3. **Template** UX: explain that content could not be generated for policy reasons.

### Long-term solutions

1. **Human review queue** for false positives in high-value workflows.
2. **Separate** internal vs external policies (different deployments).
3. **Automated** evaluation set (synthetic prompts) run after every policy change in staging.

---

## Prevention strategies

1. **Dashboard** block rate and empty-completion rate **per deployment**.
2. **Canary** prompt suite including **sensitive-domain** benign examples.
3. **Training** for support staff on interpreting filter outcomes vs outages.

---

## Incident response checklist

### 0 to 15 minutes

- [ ] Confirm not a **429** or **5xx** masking as “empty answer.”
- [ ] Pull sample JSON with `finish_reason`.
- [ ] Check for recent **policy** or **model version** change.

### 15 to 60 minutes

- [ ] Decide temporary **policy** adjustment vs **UX** messaging only.
- [ ] Communicate to product/legal if needed.

### 1 to 24 hours

- [ ] RCA with category breakdown and false positive examples.
- [ ] Update evaluation suite and documentation.

---

## Advanced troubleshooting

### Rate of empty completions

```kusto
// If application logs structured JSON per completion
AppTraces
| where TimeGenerated > ago(24h)
| where Message contains "completion_length"
| extend len = toint(customDimensions.completion_chars)
| summarize below5=countif(len < 5), total=count() by bin(TimeGenerated, 1h)
| extend ratio = below5 * 1.0 / total
| render timechart
```

---

## Related knowledge base files

- `azure_ai_foundry_successful_inference_baseline.md`
- `azure_ai_foundry_400_bad_request_incident.md`

This document supports detailed handling of **content filter** and **policy-block** style incidents on **Azure AI Foundry**, including **HTTP 200** semantic failures.
