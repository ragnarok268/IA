# IA v0.1 Release Notes

## What IA Does

`internal-audit` is a local-first CLI that checks whether a repository matches a declared `intent.yaml` contract.

Current rule coverage:

- telemetry/tracking indicators
- external network/client usage in local-first repos
- shell execution
- destructive delete operations

Outputs:

- `audit_receipt.md`
- `audit_receipt.json`

## Quick Start

Source checkout:

```bash
python -m pip install -e .
ia check
```

Without installation:

```bash
PYTHONPATH=src python -m ia.cli check
```

Typical target-repo flow:

```bash
ia scaffold
ia check
```

## Validation Summary

Release-prep validation includes:

- smoke tests for CLI and receipt behavior
- hardening corpus runs for clean and drift repos
- adversarial cases for aliases, wrappers, and false-positive pressure
- large break corpus coverage across compliant and drifting tiny repos

## Known Limitations

Known current limitations documented in validation materials:

- dynamic network imports such as `__import__("requests")`
- dynamic shell evasion such as `getattr(__import__("os"), "system")(...)`

IA v0.1 intentionally favors deterministic, low-dependency detection over full semantic analysis.

## v0.2 Note

The repository also includes a v0.2 feasibility spike for auto-setup and startup intent collection.

That work is a prototype only:

- it is not current v0.1 default behavior
- it depends on cooperating agent instructions such as `AGENTS.md`
