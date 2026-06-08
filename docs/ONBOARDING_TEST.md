# IA Onboarding Test

This report captures a first-pass onboarding simulation for a new GitHub user.

Ground rules used for the test:

- Follow only the public docs in this repo.
- Do not rely on prior internal project knowledge.
- Record every place where the docs are unclear, incomplete, misleading, or require hidden context.
- Do not change IA behavior during the test.

## Source Checkout Result

Result: mostly successful, with one important workflow hazard.

What was followed:

1. From the repo root:
   - `pip install -e .`
   - `python scripts/smoke_test.py`
   - `python -m ia.cli demo`
2. In a fresh target project outside the repo:
   - `ia scaffold`
   - create a tiny local-first notes app
   - `ia check`

Observed result:

- `pip install -e .` succeeded.
- `python scripts/smoke_test.py` passed.
- `python -m ia.cli demo` succeeded and reported drifted `FAIL`, fixed `PASS`.
- In a fresh target project, `ia scaffold` created:
  - `intent.yaml`
  - `.ia/IA_INSTRUCTIONS.md`
  - `.ia/codex_check.ps1`
  - `.ia/codex_check.sh`
- The notes app passed `ia check`.
- Both `audit_receipt.md` and `audit_receipt.json` were generated.

What was unclear or missing:

- The README does not warn users not to run `ia check` in the `internal-audit` repo itself unless that repo is the audit target.
- That matters because the IA repo contains demo and validation fixtures with intentional drift, which makes a repo-root `ia check` produce a noisy `FAIL`.
- The README quick start shows `ia init` and `ia check`, but the agent-oriented flow really starts with `ia scaffold`. A brand-new user can miss that distinction.
- The docs assume the user already knows to create and switch into a separate target project before auditing it.

Hidden assumptions:

- The user understands that IA audits the current working directory, not the IA repo globally.
- The user knows what kind of repository should be created before running `ia scaffold`.

## Codex Workflow Result

Result: good for post-generation verification, not sufficient for startup intent collection.

What was followed:

- `docs/USING_CODEX.md`
- `docs/prompts/codex_prompt.txt`
- generated scaffold files from `ia scaffold`

Observed result:

- The generated `.ia/codex_check.ps1` ran successfully.
- A deliberately drifted notes app failed IA.
- `audit_receipt.md` clearly identified the drift.
- After removing the network call, rerunning the check produced `PASS`.

What worked well:

- The post-generation loop is clear:
  - build
  - run `ia check`
  - stop on `FAIL`
  - read receipt
  - repair only drift
  - rerun until `PASS`
- The generated check script is easy to run.

What was unclear or missing:

- The Codex docs do not tell Codex when to ask setup questions for a missing `intent.yaml`.
- The generated `.ia/IA_INSTRUCTIONS.md` is a post-generation rule file, not a startup onboarding file.
- A new user who wants Codex to help define intent from scratch needs the v0.2 feasibility docs, not the current v0.1 docs alone.

Hidden assumptions:

- IA is already installed or otherwise available on `PATH`.
- The user already knows what the target intent should be before Codex starts coding.

Verdict:

- Codex can understand the repair loop.
- Codex cannot infer the startup setup-question behavior from the current v0.1 docs alone.

## Claude Code Workflow Result

Result: clear enough for a manual post-generation loop, but slightly Codex-biased in naming and examples.

What was followed:

- `docs/USING_CLAUDE_CODE.md`
- `docs/prompts/claude_code_prompt.txt`

What works:

- The overall loop is clear and consistent with IA behavior.
- The prompt is short and usable.
- The setup command `ia scaffold` is easy to understand.

What was unclear or missing:

- The scaffolded helper files are still named `codex_check.ps1` and `codex_check.sh`, even in a Claude Code workflow.
- The doc does not explain whether Claude Code should use those scripts directly or just run `ia check`.
- The source-checkout command examples use `python -m ia.cli ...` but do not explain that this depends on IA being importable in the current Python environment.

Hidden assumptions:

- The user is comfortable translating a Codex-branded scaffold into a Claude Code workflow.
- The user already understands how to make the source checkout importable from another repo if IA is not installed.

Verdict:

- Good enough for a human operator.
- Slightly ambiguous for a strict first-time Claude Code user because some artifacts are still Codex-named.

## Cursor Workflow Result

Result: understandable for manual use, but lighter than the Codex and Claude docs.

What was followed:

- `docs/USING_CURSOR.md`

What works:

- The manual loop is easy to follow.
- `ia scaffold` then `ia check` is simple.
- The inline prompting pattern is useful.

What was unclear or missing:

- There is no dedicated prompt file for Cursor comparable to the Codex and Claude prompt assets.
- The listed helper scripts are still Codex-named, which is a little awkward in a Cursor-specific doc.
- The doc does not explain whether the user should prefer `ia check` directly or the generated scripts.

Missing copy-paste help:

- Cursor has a short inline prompt example.
- It does not have a dedicated reusable prompt file like Codex and Claude Code do.

Verdict:

- Manual use is clear.
- Cursor-specific onboarding is thinner than the other agent docs.

## Installed Package Result

Result: partially validated, but not cleanly proven as a fresh-user path in this environment.

What was followed:

- README installed workflow:
  - `pip install /path/to/internal-audit`
  - `ia scaffold`
  - `ia check`

Observed result:

- `ia --help` worked.
- `ia scaffold` worked in a fresh target project.
- `ia check` worked and generated both receipts.
- `ia demo` also ran and reported drifted `FAIL`, fixed `PASS`.

Important limitation in this test:

- `pip install .` in this environment ended with a permission error in the temp/build area.
- Despite that, `ia` commands still worked because IA was already available from an earlier editable install.
- A direct import check resolved `ia` to the source checkout path, not a clean standalone installed package location.

Hidden assumptions:

- The user has a writable install path or is using a virtual environment.
- IA is not already preinstalled in a way that masks installation problems.

Verdict:

- The command experience after installation looks good.
- The docs do not fully prepare a new user for install-permission issues or for validating whether they are using an installed package versus a source checkout.
- `ia demo` appears to work from the command path, but this test did not prove a clean wheel-style installation.

## Unclear Instructions Found

- README does not clearly distinguish:
  - auditing the IA repo itself
  - auditing a separate target repo
- README quick start highlights `ia init` and `ia check`, but the agent workflow really wants `ia scaffold`.
- The source-checkout examples in the agent docs use `python -m ia.cli ...` without explaining import-path requirements when run outside the IA repo.
- Codex docs do not explain startup intent collection or missing-`intent.yaml` questioning behavior.
- Cursor docs do not provide a dedicated reusable prompt file.

## Hidden Assumptions Found

- The user knows IA scans the current directory recursively.
- The user knows to create a fresh target repo before running `ia scaffold`.
- The user already understands the intent contract well enough to edit `intent.yaml`.
- The user has a working Python install path or virtual environment for `pip install`.
- Agent users already know whether they should run `ia check` directly or use the generated helper script.

## Broken Commands Found

- No README command was definitively broken in the final rerun.
- The installed workflow was not cleanly proven because `pip install .` ended with a permission error and the environment already had IA available from an editable source install.

Commands that worked as documented:

- `pip install -e .`
- `python scripts/smoke_test.py`
- `python -m ia.cli demo`
- `ia scaffold`
- `ia check`
- `ia --help`

Command-path ambiguity that remains:

- `python -m ia.cli scaffold`
- `python -m ia.cli check`

These are documented as source-checkout commands in agent docs, but they depend on IA being importable from the current Python environment when run from another repository.

## Recommended Doc Fixes

1. In the README quick start, add one sentence explaining that IA audits the current working directory and should usually be run inside the target project, not inside the `internal-audit` repo itself.
2. In the README, mention `ia scaffold` alongside `ia init` as the preferred starting point for agent-assisted workflows.
3. In each agent doc, clarify when to use:
   - `ia check`
   - `.ia/codex_check.ps1`
   - `.ia/codex_check.sh`
4. In the Codex docs, explicitly say that startup setup questions are not current v0.1 default behavior and point users to `docs/V2_AUTO_SETUP.md` if they want that pattern.
5. In the source-checkout sections of the agent docs, explain that `python -m ia.cli ...` requires IA to be installed into the current environment or otherwise importable.
6. In the installed workflow, recommend a virtual environment or `--user` install if system-wide install permissions are unavailable.
7. Add a dedicated Cursor prompt file under `docs/prompts/` so Cursor has parity with Codex and Claude Code.
