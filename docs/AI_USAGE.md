# Using IA With AI Coding Agents

IA can be used as review evidence before accepting AI-generated changes.

## Core Idea

IA verifies implementation against declared requirements and produces reviewable evidence.

Use that evidence to support a review decision, not to replace one.

IA does not guarantee correctness.

## Recommended Agent Workflow

Before accepting AI-generated changes:

1. Read `README.md`.
2. Identify the declared requirements or constraints for the task.
3. Run IA verification if available.
4. Treat IA findings as review evidence.
5. Do not claim IA proves correctness.
6. Do not skip tests because IA passed.
7. If IA flags drift, explain the drift before continuing.
8. If the task changes requirements, update the declared requirements before verification.

## How Codex Can Use `AGENTS.md`

Codex can read [AGENTS.md](../AGENTS.md) as repository-level guidance.

That file is designed to stay concise and always-on:

- read the repo documentation first
- identify declared requirements
- run IA if available
- treat IA results as evidence
- do not overclaim what IA proves

For Codex-style review loops, the important pattern is:

1. generate or modify code
2. run IA
3. inspect evidence
4. explain drift if present
5. continue only with the actual review context in view

## How Cursor and Claude Users Can Reuse the Same Guidance

Cursor and Claude users can copy the same guidance from [AGENTS.md](../AGENTS.md) into:

- project rules
- workspace instructions
- reusable review prompts
- repository-specific agent setup files

The wording is intentionally generic so it can work across Codex, Cursor, Claude, and similar coding-agent workflows.

## What IA Evidence Means

IA findings can help answer:

- Did the AI stay within scope?
- Did it violate project constraints?
- Did it add capabilities that were not requested?
- Did it change unrelated things?
- Is this change ready for review?

IA evidence is useful because it is reviewable by both humans and AI systems.

That makes it suitable for:

- code review support
- AI-to-AI verification workflows
- team review handoff
- documenting observed implementation drift

## Important Limits

IA produces reviewable verification evidence, not a correctness guarantee.

It does not:

- guarantee correctness
- replace testing
- replace human judgment
- automatically fix code

Use IA as one review input alongside tests, task requirements, and normal engineering judgment.
