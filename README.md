# internal-audit

`internal-audit` is a small local-first CLI that checks whether a repository matches a declared `intent.yaml` contract.

It does not call any cloud service, LLM, or telemetry endpoint.

## Why do I need this?

AI tools save time—until they quietly change something you didn't ask for.

You told the AI to fix one function. It changed three others.

You asked for a local-first tool. It added network calls.

The code looks reasonable, but now you're asking:

* Did the AI actually follow my instructions?
* Did it stay within scope?
* Did it add something I didn't ask for?
* Can I trust this change?

## What does it do?

IA checks AI-generated code against requirements you define and highlights where the implementation drifted from those requirements.

It helps verify that the generated implementation matches the requirements you defined before changes are accepted.

IA verifies whether implementation matches declared intent. When verification fails, Canary emits a deterministic diagnostic report containing evidence, failure classification, bounded hypotheses, repair recommendations, and regression guidance.

## How does it help?

IA helps answer:

* Did the AI stay within scope?
* Did it violate project constraints?
* Did it add capabilities I did not request?
* Did it change things unrelated to the task?
* Is this change ready for review?

## Humans and AI

IA produces findings that can be reviewed by both humans and AI systems.

It helps:

* Developers review AI-generated changes.
* Teams verify project constraints.
* Reviewers understand where implementation drift occurred.
* AI assistants evaluate previous AI-generated work.
* Future workflows build on verifiable evidence instead of assumptions.

## What it does not do

IA does not:

* guarantee correctness
* replace testing
* automatically fix code
* replace human judgment
* magically understand unlimited natural-language intent

It verifies implementation against declared requirements and produces evidence that can be reviewed.

## 5-Minute Quick Start

Source checkout:

```bash
git clone <repo-url>
cd internal-audit
pip install -e .
python scripts/smoke_test.py
```

Source checkout usage:

If you have not installed IA as a package, run commands with `PYTHONPATH=src`.

PowerShell:

```powershell
$env:PYTHONPATH="src"
python -m ia.cli check
```

macOS/Linux:

```bash
PYTHONPATH=src python -m ia.cli check
```

Or install from the repo:

```bash
python -m pip install -e .
ia check
```

Verify a target repository:

```bash
cd /path/to/your/project
ia init
ia check
```

Do not run `ia check` from the `internal-audit` repo root unless you intentionally want to scan IA's own demo and validation fixtures. Run IA from the project you want to verify.

Expected output:

```text
Wrote audit_receipt.md
Wrote audit_receipt.json
Final decision: PASS
```

## Source Checkout Workflow

Use this when you are working directly from the IA source tree:

```bash
git clone <repo-url>
cd internal-audit
pip install -e .
python scripts/smoke_test.py
python scripts/hardening_validation.py
python scripts/adversarial_validation.py
python scripts/break_corpus.py
```

From the IA source checkout, you can also run the CLI module directly:

```bash
python -m ia.cli verify
python -m ia.cli check
python -m ia.cli demo
```

## Installed Workflow

Use this when you want IA available as a normal command in another repository after installing it from this repo or another package source you control:

```bash
pip install /path/to/internal-audit
cd /path/to/target-repo
ia scaffold
ia check
```

If `intent.yaml` does not exist yet:

```bash
ia init
ia check
```

## Commands

Initialize a contract:

```bash
ia init
```

Verify the current repository:

```bash
ia verify
```

Agent-friendly alias:

```bash
ia check
```

Create Codex-ready scaffolding:

```bash
ia scaffold
```

Run the built-in drift demo:

```bash
ia demo
```

## Agent Integration

IA is designed to sit after code generation, not before it.

Recommended workflow:

1. Agent generates or edits code.
2. Agent runs `ia check`.
3. If IA returns `FAIL`, the agent stops, reads `audit_receipt.md`, repairs drift, and reruns `ia check`.
4. If IA returns `PASS`, the agent continues.

Agent setup docs:

- [Using Codex](docs/USING_CODEX.md)
- [Using Claude Code](docs/USING_CLAUDE_CODE.md)
- [Using Cursor](docs/USING_CURSOR.md)

Ready-to-paste prompts:

- [Codex prompt](docs/prompts/codex_prompt.txt)
- [Claude Code prompt](docs/prompts/claude_code_prompt.txt)

Auto-setup prototype:

- [IA v0.2 Auto Setup Feasibility Spike](docs/V2_AUTO_SETUP.md)
- This is a prototype only.
- It is not current v0.1 default behavior.
- It requires Codex or another cooperating agent to follow `AGENTS.md` or equivalent startup instructions.

## Using IA with AI coding agents

- [AGENTS.md](AGENTS.md)
- [AI usage guidance](docs/AI_USAGE.md)

## Canary diagnostics

- [Canary documentation](docs/CANARY.md)

## Architecture

```text
              +-------------------+
              |   intent.yaml     |
              | declared contract |
              +---------+---------+
                        |
                        v
              +-------------------+
              |   ia verify/check |
              | parse + scan repo |
              +---------+---------+
                        |
         +--------------+--------------+
         |              |              |
         v              v              v
   telemetry       local-first      shell/delete
    detector         detector         detectors
         \              |              /
          \             |             /
           +------------+------------+
                        |
                        v
              +-------------------+
              | audit_receipt.md  |
              | audit_receipt.json|
              +-------------------+
```

## Default Intent

`ia init` creates this file when `intent.yaml` is missing:

```yaml
no_telemetry: true
local_first: true
read_only: false
no_shell_execution: true
```

The parser is intentionally small for v0.1. It supports only flat boolean lines like `key: true` or `key: false`, ignores blank lines and `#` comments, and rejects nested YAML.

## Evidence

Retain existing evidence sections and examples.

If receipts, reports, scans, tests, or verification artifacts already exist, keep them visible.

Evidence should support claims rather than replace them.

## Verified Smoke Test

- `pass_repo` => `PASS`
- `fail_repo` => `FAIL`
- receipts generated: `audit_receipt.md` and `audit_receipt.json`

IA v0.1 intentionally uses a minimal boolean-only `intent.yaml` parser to remain offline and dependency-free.
