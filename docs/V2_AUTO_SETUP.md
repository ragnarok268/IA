# IA v0.2 Auto Setup Feasibility Spike

## Status

This document describes a prototype workflow only.

- It is a v0.2 feasibility spike.
- It is not current v0.1 default behavior.
- It does not change IA verification behavior.
- It requires Codex or another cooperating agent to follow `AGENTS.md` or equivalent startup instructions.

## Goal

Evaluate whether IA could reduce startup friction by helping Codex collect intent before coding begins.

## User Workflow Before

Current startup flow:

1. User creates or opens a repository.
2. User or agent remembers to add `intent.yaml`.
3. User or agent optionally runs `ia scaffold`.
4. Coding begins.
5. IA is usually introduced after some code already exists.

Main friction points:

- intent collection is easy to skip
- agent instructions may not exist yet
- drift checks often begin after early implementation choices are already made

## User Workflow After

Proposed startup flow:

1. Codex detects that `intent.yaml` is missing.
2. Codex asks a short setup sequence:
   - What are you building?
   - Should it be local-first?
   - Is telemetry allowed?
   - Is shell execution allowed?
   - Are destructive file operations allowed?
   - What defines success?
3. Codex generates:
   - `intent.yaml`
   - `AGENTS.md`
   - `.ia/IA_INSTRUCTIONS.md`
4. Codex begins implementation under that contract.
5. Before completion, Codex runs `ia check`.
6. If IA fails, Codex reads the receipt, repairs drift, and reruns IA.

## What This Prototype Shows

This spike demonstrates that the startup flow is operationally feasible as documentation and prompt behavior:

- Codex can be instructed to pause when `intent.yaml` is missing
- Codex can collect intent answers from the user
- Codex can generate the core startup files before coding
- Codex can reuse the existing `ia check` workflow without changing the verifier

## Example Startup Outputs

See:

- `demo/auto_setup_demo/local_first_notes_app`
- `demo/auto_setup_demo/inventory_app`
- `demo/auto_setup_demo/calculator_app`

Each example includes:

- `intent.yaml`
- `AGENTS.md`
- `.ia/IA_INSTRUCTIONS.md`

## Expected Adoption Benefits

- Fewer repos start without a declared contract.
- Agent behavior becomes more consistent earlier in the workflow.
- Drift detection happens against an explicit starting intent, not a reconstructed one.
- Users do less manual setup before they get value from IA.

## What Is Automatic

- Detecting missing `intent.yaml`
- Asking setup questions
- Generating `intent.yaml`
- Generating `AGENTS.md`
- Generating `.ia/IA_INSTRUCTIONS.md`
- Running `ia check` before completion

## What Still Requires User Action

- Answering the setup questions
- Confirming policy choices like telemetry, shell usage, and destructive operations
- Defining what success means for the project
- Reviewing or editing the generated intent if the project scope changes

## Limitations

- This is prompt-and-workflow level behavior, not a built-in IA feature yet.
- Codex needs an instruction source such as `AGENTS.md` to behave consistently.
- The quality of generated `intent.yaml` depends on the quality of the user's answers.
- Different agent environments may vary in how reliably they honor startup instructions.
- This does not solve all product-scoping ambiguity; it only captures a minimal operational contract.

## Interaction With Codex `AGENTS.md` Behavior

`AGENTS.md` is the key bridge between "missing intent" detection and repeatable agent behavior.

In the proposed model:

- `AGENTS.md` tells Codex to stop and ask setup questions before coding if `intent.yaml` is missing
- `AGENTS.md` tells Codex to generate the startup contract files
- `AGENTS.md` tells Codex to run `ia check` before completion
- `AGENTS.md` tells Codex to repair reported drift before continuing

This means the auto-setup experience can be prototyped today without changing IA's verifier.

## Complexity Estimate

Estimated production complexity: `MEDIUM`

Why not `LOW`:

- The prompting flow is simple, but consistent startup behavior across agent environments is not guaranteed.
- Good default question wording matters.
- File generation needs to be stable enough for real project bootstrapping.

Why not `HIGH`:

- IA already has the core artifacts and verification flow.
- The spike does not require new rule families or deeper static analysis.
- Most of the work is startup orchestration and agent guidance, not verifier redesign.

## What A Production v0.2 Implementation Would Require

- A stable startup prompt template for intent collection
- A generated `AGENTS.md` format that is short and consistent
- A documented "missing intent" startup flow in README and agent docs
- Possibly a dedicated command such as `ia scaffold --interactive` or equivalent agent-facing startup mode
- Regression examples proving the startup flow works across a few representative project types

## Feasibility Verdict

Yes, this is technically feasible with current Codex workflows.

The strongest path is:

1. rely on `AGENTS.md` for startup instructions
2. generate intent before coding
3. reuse `ia check` unchanged as the final contract gate

## Current-State Truth

This prototype is not automatically active in IA v0.1.

Today, IA does not:

- automatically detect startup state on its own
- automatically ask setup questions by default
- automatically generate `AGENTS.md` unless an agent is instructed to do so

Today, the workflow becomes real only when Codex or another agent is explicitly instructed to follow the startup pattern described here.
