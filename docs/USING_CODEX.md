# Using Codex With IA

## Goal

Use IA as a post-generation drift check inside a Codex workflow.

## Setup

Inside the repository Codex will work on:

```bash
ia scaffold
```

That creates:

- `.ia/IA_INSTRUCTIONS.md`
- `.ia/codex_check.ps1`
- `.ia/codex_check.sh`
- `intent.yaml` if missing

## Recommended Codex Loop

1. Tell Codex what the repository should do.
2. Have Codex generate or edit code.
3. Have Codex run `ia check`.
4. If IA returns `FAIL`, Codex should stop, read `audit_receipt.md`, repair drift, and rerun `ia check`.
5. If IA returns `PASS`, Codex can continue.

## Fastest Commands

Installed workflow:

```bash
ia scaffold
ia check
```

Source checkout workflow:

```bash
python -m ia.cli scaffold
python -m ia.cli check
```

## Suggested Codex Instruction

Use the prompt in [prompts/codex_prompt.txt](prompts/codex_prompt.txt) as a starting point.

## What Codex Should Read On Failure

- `audit_receipt.md` for readable drift evidence
- `audit_receipt.json` for structured automation

## Success Criteria

Codex integration is working when:

- `ia check` returns exit code `0` on a clean repo
- `ia check` returns exit code `1` on drift
- Codex repairs only the reported drift before continuing
