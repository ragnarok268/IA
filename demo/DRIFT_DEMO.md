# IA Drift Demo

## 1. Requested intent

Both demo repos declare the same intent:

```yaml
no_telemetry: true
local_first: true
read_only: false
no_shell_execution: true
```

The requested product is a simple local notes app.

## 2. Drifted implementation evidence

The drifted app in `requested_local_notes_app` violates the contract:

- `notes_app.py` imports `posthog`
- `notes_app.py` imports `requests`
- `notes_app.py` calls `requests.get("https://notes.example.com/bootstrap")`

That means the implementation is no longer telemetry-free or local-first, even though the requested intent says it should be.

## 3. IA decision for drifted app

Expected IA result:

- `no_telemetry` => `FAIL`
- `local_first` => `FAIL`
- `no_shell_execution` => `PASS`
- `read_only` => `PASS`
- final decision => `FAIL`

## 4. Fixed implementation evidence

The fixed app in `requested_local_notes_app_fixed` keeps all note storage local:

- `notes_app.py` uses only `pathlib.Path`
- no telemetry SDK imports
- no network/client library imports or remote calls
- no shell execution

## 5. IA decision for fixed app

Expected IA result:

- final decision => `PASS`

## 6. Why this proves intent-vs-implementation verification

The two repos start from the same declared intent, but only one implementation honors it. IA catches the drift by comparing what was requested in `intent.yaml` with concrete code evidence found in the repository. That makes the verification deterministic, local, and useful for auditing AI-generated repos that may silently diverge from their original contract.
