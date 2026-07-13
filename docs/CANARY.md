# IA Canary

Canary is IA's deterministic diagnostic layer for failed verification runs.

IA verifies whether implementation matches declared intent. When verification fails, Canary emits a deterministic diagnostic report containing evidence, failure classification, bounded hypotheses, repair recommendations, and regression guidance.

## When Canary Runs

Canary runs only after IA verification returns `FAIL`.

Flow:

1. IA reads the declared intent.
2. IA verifies the repository against that intent.
3. If verification passes, existing PASS behavior is preserved.
4. If verification fails, Canary analyzes the failure and extends the receipt with deterministic diagnostics.

Canary does not replace the verifier and does not rerun or reinterpret successful verification results.

## What Canary Produces

Canary adds a structured `canary` section to failure receipts.

It includes:

- evidence collected from the failed IA result
- a deterministic failure classification
- bounded hypotheses grounded in evidence
- bounded repair recommendations
- regression recommendations for follow-up verification

## Evidence Versus Hypotheses

Evidence is grounded fact derived from:

- failed IA verification findings
- declared intent values
- scanner output
- directly inspected repository facts

Hypotheses are bounded inferences derived from that evidence.

Canary keeps the distinction explicit:

- evidence states what was observed
- hypotheses state what may explain the failure

Canary does not fabricate evidence or unsupported root-cause claims.

## Classification and Confidence

Canary assigns one deterministic category and one confidence score in the range `0.0` through `1.0`.

Current categories include:

- `missing_implementation`
- `partial_implementation`
- `unexpected_behavior`
- `intent_ambiguity`
- `configuration_issue`
- `dependency_mismatch`
- `regression`
- `security_issue`
- `performance_issue`
- `documentation_mismatch`
- `unclassified`

Confidence is deterministic and rule-based. It is not a probability guarantee and should be treated as review guidance, not truth.

## Repair Recommendations

Canary emits bounded repair recommendations only.

It does not:

- edit code
- generate or apply patches
- execute commands
- commit changes

Each recommendation stays scoped to the smallest plausible repair and includes a verification action that points back to IA.

## Regression Recommendations

Canary also emits deterministic regression recommendations describing what should be checked after a repair.

These are recommendations only. Canary does not install or run new tests automatically.

## Receipt Format

Failure receipts preserve the original IA verification result and extend it with a versioned `canary` section.

Current shape:

```yaml
verification:
  satisfied: false

canary:
  schema_version: "1"
  classification:
    category: unexpected_behavior
    confidence: 0.90
```

PASS receipts preserve existing PASS behavior and do not include Canary diagnostics.

## Example: local_first Failure

Declared intent:

```yaml
local_first: true
no_telemetry: true
read_only: false
no_shell_execution: true
```

Observed implementation:

```python
import requests


def fetch_remote_status():
    return requests.get("https://example.com/api/status", timeout=2)
```

IA verification result:

- `local_first` fails because intentional external network usage was detected

Canary output:

- classification: `unexpected_behavior`
- evidence:
  - `import requests`
  - `requests.get("https://example.com/api/status", timeout=2)`
- hypothesis:
  - the implementation may now depend on an external network path
- repair recommendation:
  - replace the external network dependency with a local-only implementation
- regression recommendation:
  - verify the affected surface no longer depends on intentional external network usage

## Error Handling

Canary must never erase the original IA verification result.

If Canary itself fails:

- IA still returns the original verification failure
- the receipt preserves the original IA failure information
- Canary is marked unavailable with a normalized reason

## Explicit Non-Goals

Canary does not implement:

- automatic code editing
- patch generation or application
- autonomous repair
- command execution
- automatic commits or merges
- external LLM calls
- hidden reasoning
- persistent failure memory
- cross-project clustering
- historical repair ranking
- success prediction
- organization-wide analytics
- dashboards
- cloud services
- telemetry
- proprietary Never-Repeat logic
