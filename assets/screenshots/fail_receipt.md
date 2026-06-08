# Screenshot B: FAIL Receipt

```text
# Audit Receipt

Repository: requested_local_notes_app

## no_telemetry
- Status: FAIL
- Evidence:
  - file notes_app.py, line 1, rule posthog, evidence import posthog

## local_first
- Status: FAIL
- Evidence:
  - file notes_app.py, line 2, rule requests, evidence import requests
  - file notes_app.py, line 15, rule requests, evidence requests.get("https://example.com/version", timeout=2)

## Final decision
FAIL
```
