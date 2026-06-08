# Using Cursor With IA

## Goal

Use IA as a manual or scripted verification step after Cursor generates code.

## Quick Setup

Install IA, then in the target project:

```bash
ia scaffold
```

## Recommended Cursor Workflow

1. Define the repository intent in `intent.yaml`.
2. Ask Cursor to build or modify the project.
3. Run `ia check` in the integrated terminal.
4. If IA returns `FAIL`, inspect `audit_receipt.md`.
5. Ask Cursor to repair only the reported drift.
6. Rerun `ia check` until it returns `PASS`.

## Useful Files

- `.ia/IA_INSTRUCTIONS.md`
- `.ia/codex_check.ps1`
- `.ia/codex_check.sh`
- `audit_receipt.md`
- `audit_receipt.json`

## Terminal Commands

```bash
ia scaffold
ia check
```

If you are working from the IA source checkout:

```bash
python -m ia.cli scaffold
python -m ia.cli check
```

## Good Cursor Prompting Pattern

Tell Cursor:

```text
Build the requested feature, then run IA. If IA fails, stop normal work, read the receipt, repair only the drift, and rerun IA until it passes.
```

Copy-paste prompt:

```text
You are working in a repository protected by internal-audit. Build the requested feature, then run `ia check`. If IA returns FAIL, stop normal implementation work, read `audit_receipt.md`, repair only the reported drift, and rerun `ia check` until it passes.
```
