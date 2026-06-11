# AI Usage Update Report

## Files Changed

- `AGENTS.md`
- `docs/AI_USAGE.md`
- `README.md`
- `AI_USAGE_UPDATE_REPORT.md`

## Sections Added

Added:

- repository-level agent guidance in `AGENTS.md`
- AI usage guidance in `docs/AI_USAGE.md`
- README link section:
  - `Using IA with AI coding agents`

## Verification Results

README/doc link verification:

- local links checked after update
- verified links:
  - `README.md -> docs/USING_CODEX.md`
  - `README.md -> docs/USING_CLAUDE_CODE.md`
  - `README.md -> docs/USING_CURSOR.md`
  - `README.md -> docs/prompts/codex_prompt.txt`
  - `README.md -> docs/prompts/claude_code_prompt.txt`
  - `README.md -> docs/V2_AUTO_SETUP.md`
  - `README.md -> AGENTS.md`
  - `README.md -> docs/AI_USAGE.md`
  - `docs/AI_USAGE.md -> ../AGENTS.md`

Validation commands:

- `python scripts\smoke_test.py`
- `python -m pytest` if available
- `git diff --check`

Observed results:

- `python scripts\smoke_test.py`
  - `FINAL: 12/12 passed`
- `python -m pytest`
  - pytest could not execute because Windows denied access to pytest temp-directory creation before test assertions
  - this was an environment permission failure, not a verifier assertion failure
  - initial direct run failed against:
  - the default Windows pytest temp root
  - rerun with repo-local temp variables and `.tmp` also failed before assertions against:
  - the repo-local `.tmp` pytest temp root
- `git diff --check`
  - passed except for the existing `README.md` line-ending warning

## Confirmation

- Verifier behavior unchanged
- Source behavior unchanged
- No telemetry added
- No cloud dependencies added
- No LLM dependencies added
