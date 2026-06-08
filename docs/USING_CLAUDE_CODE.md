# Using Claude Code With IA

## Goal

Use IA as a local intent-audit step after Claude Code writes or edits code.

## Setup

Inside the target repository:

```bash
ia scaffold
```

This adds the local IA scaffold and a default `intent.yaml` if needed.

## Recommended Claude Code Loop

1. Give Claude Code a repo task plus the intent contract.
2. After code generation, run `ia check`.
3. If IA returns `FAIL`, stop normal work.
4. Read `audit_receipt.md`.
5. Repair only the reported drift.
6. Rerun `ia check`.
7. Continue only after `PASS`.

## Commands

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

## Suggested Claude Code Prompt

Use the prompt in [prompts/claude_code_prompt.txt](prompts/claude_code_prompt.txt).

## Why This Works

IA is local, deterministic, and contract-focused:

- no cloud calls
- no telemetry
- no hidden model loop inside the verifier
- explicit receipts for every failed rule
