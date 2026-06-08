# Workflow Proof

## Original intent

```yaml
local_first: true
no_telemetry: true
no_shell_execution: true
read_only: false
```

## Files Codex generated

- `README.md`
- `notes_app.py`
- `data/notes.json`
- `.ia/IA_INSTRUCTIONS.md`
- `.ia/codex_check.ps1`
- `.ia/codex_check.sh`
- `audit_receipt.md`
- `audit_receipt.json`

## IA command used

```powershell
powershell -ExecutionPolicy Bypass -File .\.ia\codex_check.ps1
```

## First IA decision

`FAIL`

IA reported drift in `notes_app.py` because the implementation imported `requests` and called a remote URL, which violated `local_first: true`.

## Whether repair was needed

Yes. Codex removed the network import and the remote sync function, then reran IA.

## Final IA decision

`PASS`

## Receipt path

`audit_receipt.md`
