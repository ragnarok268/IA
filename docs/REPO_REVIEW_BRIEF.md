# Repo Review Brief

This brief reviews the current `internal-audit` repository for accuracy, clarity, and public GitHub readiness. It summarizes what each requested file is for, what it claims, what it actually does, and where it overstates, understates, or leaves ambiguity.

## `README.md`

1. Purpose
   Main project overview, install guide, workflow summary, and agent integration entry point.
2. What it claims
   IA is a local-first verifier, easy to start in five minutes, usable from source checkout or as an installed tool, and suitable for Codex/Claude/Cursor workflows.
3. What it actually does
   It documents the current CLI commands accurately, including `init`, `verify`, `check`, `scaffold`, and `demo`, and describes the post-generation agent loop correctly.
4. Any mismatch, exaggeration, ambiguity, or missing instruction
   It contains absolute Windows file links, which are not suitable for public GitHub. `pip install internal-audit` implies a published package, which may be misleading unless the package is actually available on PyPI. `ia demo` is documented as a normal command, but the implementation depends on local repo demo assets and may not work in a minimal installed-package environment.
5. Whether it is safe for public GitHub
   Not fully safe in current form because of absolute local path links and ambiguous installed-package language.

## `docs/USING_CODEX.md`

1. Purpose
   Explain how to integrate IA into a Codex workflow.
2. What it claims
   Codex should run IA after edits, stop on FAIL, read receipts, repair drift, and continue only on PASS.
3. What it actually does
   The guidance matches the scaffolded IA workflow and current `ia check` behavior.
4. Any mismatch, exaggeration, ambiguity, or missing instruction
   It links to the prompt file using an absolute Windows path. It assumes `ia scaffold` and `ia check` are available, but does not clearly distinguish installed-command use from source-checkout use beyond a brief command section.
5. Whether it is safe for public GitHub
   Not fully safe until absolute path links are replaced.

## `docs/USING_CLAUDE_CODE.md`

1. Purpose
   Explain how to use IA in a Claude Code workflow.
2. What it claims
   Claude Code can use IA as a mandatory post-generation drift check with local receipts and no cloud verifier loop.
3. What it actually does
   The workflow described matches the repository’s scaffold and check mechanics.
4. Any mismatch, exaggeration, ambiguity, or missing instruction
   It also uses an absolute Windows path link to the prompt file. It does not explain that the source-checkout path requires either `pip install -e .` or `PYTHONPATH`.
5. Whether it is safe for public GitHub
   Not fully safe until local path links are removed.

## `docs/USING_CURSOR.md`

1. Purpose
   Show how to use IA manually from Cursor.
2. What it claims
   Cursor users can scaffold IA, run `ia check`, inspect receipts, and iterate until PASS.
3. What it actually does
   This matches current behavior and is a reasonable manual workflow.
4. Any mismatch, exaggeration, ambiguity, or missing instruction
   It is lighter than the Codex and Claude docs and does not mention `ia demo` or validation docs. It is accurate but somewhat sparse.
5. Whether it is safe for public GitHub
   Mostly yes, assuming no hidden local-path links; this file itself is fine.

## `docs/prompts/codex_prompt.txt`

1. Purpose
   Ready-to-paste instruction block for Codex.
2. What it claims
   Codex should always run `ia check`, stop on FAIL, repair only reported drift, and continue only on PASS.
3. What it actually does
   This reflects the intended post-generation contract and current workflow design.
4. Any mismatch, exaggeration, ambiguity, or missing instruction
   It is concise and accurate. It assumes the environment already has IA installed or otherwise callable.
5. Whether it is safe for public GitHub
   Yes.

## `docs/prompts/claude_code_prompt.txt`

1. Purpose
   Ready-to-paste instruction block for Claude Code.
2. What it claims
   Claude Code should use IA as a mandatory verification step before continuing.
3. What it actually does
   It accurately mirrors the repository’s intended workflow.
4. Any mismatch, exaggeration, ambiguity, or missing instruction
   Same environment assumption as the Codex prompt: IA must already be installed or callable.
5. Whether it is safe for public GitHub
   Yes.

## `docs/VALIDATION.md`

1. Purpose
   Present the hardening pass evidence.
2. What it claims
   IA passed a 20-case false-positive corpus, a 20-case drift corpus, receipt quality checks, and a 10-loop Codex workflow stress test.
3. What it actually does
   Those numbers are produced by `scripts/hardening_validation.py`, and the report structure matches that script.
4. Any mismatch, exaggeration, ambiguity, or missing instruction
   It labels the document as “IA v0.2 hardening pass” even though the project elsewhere still describes itself as v0.1. Some case names like `telemetry_mixpanel_string` no longer describe the actual test contents after later refinements.
5. Whether it is safe for public GitHub
   Yes, assuming generated temp folders are excluded from upload.

## `docs/ADVERSARIAL_VALIDATION.md`

1. Purpose
   Document the adversarial validation pass and known limitations.
2. What it claims
   IA passed all 10 adversarial cases as expected, with two known limitations remaining.
3. What it actually does
   The script `scripts/adversarial_validation.py` generates this report, and the listed known limitations match the current code: dynamic import network evasion and dynamic shell evasion.
4. Any mismatch, exaggeration, ambiguity, or missing instruction
   The “10/10 passed” phrasing is technically true only because the two limitation cases are accepted as “PASS or known limitation.” That is acceptable, but could be misread by a casual reader as full coverage. The document should be interpreted with the limitation section, not the headline alone.
5. Whether it is safe for public GitHub
   Yes.

## `docs/BREAK_CORPUS.md`

1. Purpose
   Report a larger 100-repo break corpus run.
2. What it claims
   IA achieved 50 true positives, 50 true negatives, and zero false positives or false negatives across the first run.
3. What it actually does
   `scripts/break_corpus.py` generates those results from a deterministic corpus of 100 small repos.
4. Any mismatch, exaggeration, ambiguity, or missing instruction
   The “Top 5 Weaknesses” section currently says none identified. That is accurate for this corpus, but readers should not confuse it with the broader adversarial limitations documented elsewhere.
5. Whether it is safe for public GitHub
   Yes.

## `demo/DRIFT_DEMO.md`

1. Purpose
   Explain the repo’s simple drift demo at a conceptual level.
2. What it claims
   The drifted notes app violates `no_telemetry` and `local_first`, while the fixed app passes.
3. What it actually does
   It describes the two demo repos and the expected IA outcomes.
4. Any mismatch, exaggeration, ambiguity, or missing instruction
   It is outdated. It says the drifted app includes `ANALYTICS_SDK = "posthog"` and that the fixed app has “no telemetry strings or SDK imports,” but the current drifted demo uses an actual `import posthog`, and the fixed app description is okay only because the fixed app truly has neither. The drifted evidence bullets should be updated.
5. Whether it is safe for public GitHub
   Yes, but it should be corrected for accuracy first.

## `demo/codex_controlled_build/WORKFLOW_PROOF.md`

1. Purpose
   Show that Codex can scaffold IA, trigger a FAIL, repair drift, and rerun IA to PASS.
2. What it claims
   Codex generated a notes app, ran the scaffolded check script, hit a FAIL due to remote `requests` usage, repaired it, and finished on PASS.
3. What it actually does
   It accurately reflects the current demo history and aligns with the validation narrative.
4. Any mismatch, exaggeration, ambiguity, or missing instruction
   It references `audit_receipt.md` only by filename, not a relative demo path. That is acceptable but slightly vague.
5. Whether it is safe for public GitHub
   Yes.

## `src/ia/cli.py`

1. Purpose
   Provide the CLI entry points and intent parsing logic.
2. What it claims
   Supports `init`, `verify`, `scaffold`, `check`, and `demo`, with a minimal boolean-only `intent.yaml` parser.
3. What it actually does
   It implements all five commands, a flat `key: true|false` parser with comments stripped, receipt generation, and scaffold helper files.
4. Any mismatch, exaggeration, ambiguity, or missing instruction
   `run_demo()` depends on `PROJECT_ROOT / "demo"` and therefore assumes the source tree includes demo assets. That weakens the promise that `ia demo` is a generic installed command. The scaffold scripts are practical, but their fallback behavior depends on `PYTHONPATH` or an installed `ia` command.
5. Whether it is safe for public GitHub
   Yes.

## `src/ia/scanner.py`

1. Purpose
   Implement repository scanning and constraint evaluation.
2. What it claims
   Scans a repo, collects evidence, and decides PASS or FAIL based on telemetry, local-first, read-only, and shell-execution constraints.
3. What it actually does
   It scans non-Python files with raw regex heuristics and scans Python files with AST-based import/call detection for network, telemetry, shell, and delete operations. It returns evidence with file, line, rule, and line content.
4. Any mismatch, exaggeration, ambiguity, or missing instruction
   The Python scanning is stronger than the docs currently explain. The raw non-Python scanning is still heuristic-based and may behave differently from the Python path. That distinction is not very visible in the public docs.
5. Whether it is safe for public GitHub
   Yes.

## `src/ia/rules.py`

1. Purpose
   Define rule patterns, ignored directories, and scannable file types.
2. What it claims
   Encodes the token-level definitions for telemetry, network, shell, and destructive filesystem behaviors.
3. What it actually does
   It provides the regex patterns used for non-Python scanning and shared configuration like ignored folders and supported extensions.
4. Any mismatch, exaggeration, ambiguity, or missing instruction
   The docs speak in repository-level behavior terms, but the file reveals that many non-Python checks are still lexical heuristics, not syntax-aware analysis. That is not wrong, but it is an implementation detail worth documenting if public readers are expected to trust the verifier.
5. Whether it is safe for public GitHub
   Yes.

## `src/ia/receipt.py`

1. Purpose
   Generate markdown and JSON audit receipts.
2. What it claims
   Writes human-readable and structured reports for each verification run.
3. What it actually does
   It emits `audit_receipt.md` and `audit_receipt.json`, including repository label, requested vs observed summary, status, and evidence rows with file, line, rule, and evidence text.
4. Any mismatch, exaggeration, ambiguity, or missing instruction
   It uses only `root.name` for the repository label, which is scrub-friendly, but could be ambiguous if users compare receipts from similarly named repos in different directories.
5. Whether it is safe for public GitHub
   Yes.

## `scripts/smoke_test.py`

1. Purpose
   Act as the lightweight regression suite in environments where pytest is unreliable.
2. What it claims
   Tests core PASS/FAIL cases, ignored folders, parsing, scaffold creation, exit codes, and demo behavior.
3. What it actually does
   It builds temporary repos under `.smoke_run`, runs direct scanner checks and CLI subprocess checks, and exits nonzero on failure.
4. Any mismatch, exaggeration, ambiguity, or missing instruction
   It is more than a “smoke” test now; it covers a meaningful slice of behavior. The name undersells its scope slightly, but that is not harmful.
5. Whether it is safe for public GitHub
   Yes.

## `scripts/hardening_validation.py`

1. Purpose
   Generate validation evidence for false positives, drift detection, receipt quality, and workflow loops.
2. What it claims
   Produces the data behind `docs/VALIDATION.md`.
3. What it actually does
   It generates deterministic pass and drift corpora, runs receipt-quality checks, simulates 10 Codex-style repair loops, and writes the validation report.
4. Any mismatch, exaggeration, ambiguity, or missing instruction
   Several case names are legacy labels from earlier iterations, especially around telemetry “string” wording, even though the test content now uses imports. The report is still directionally accurate.
5. Whether it is safe for public GitHub
   Yes.

## `scripts/adversarial_validation.py`

1. Purpose
   Probe edge cases and document known misses and false positives.
2. What it claims
   Produces the data behind `docs/ADVERSARIAL_VALIDATION.md`.
3. What it actually does
   It builds targeted adversarial repos, validates multi-violation receipt quality, runs a 50-repo mini corpus, and records known limitations.
4. Any mismatch, exaggeration, ambiguity, or missing instruction
   The accepted outcomes for known-limitation cases mean the headline “10/10” is not the same as “full detection coverage.” The document mitigates this, but readers must read past the summary line.
5. Whether it is safe for public GitHub
   Yes.

## `scripts/break_corpus.py`

1. Purpose
   Build a larger 100-repo corpus and summarize break-corpus results.
2. What it claims
   Produces the data behind `docs/BREAK_CORPUS.md`.
3. What it actually does
   It generates 50 compliant repos and 50 drifting repos across multiple app types and styles, runs IA, and writes the summary report.
4. Any mismatch, exaggeration, ambiguity, or missing instruction
   It is a strong deterministic corpus, but it is not truly adversarial in the same way as the separate adversarial suite. “Break corpus” is fair, though users may infer broader coverage than it actually provides.
5. Whether it is safe for public GitHub
   Yes.

## Upload Readiness Verdict

### Green flags

- The core verifier is small, deterministic, and dependency-light.
- Validation coverage is strong and documented across smoke, hardening, adversarial, and break-corpus layers.
- The repo now documents known limitations instead of pretending to have perfect semantic coverage.
- Receipt quality is explicit and machine-readable.
- The Codex/agent workflow story is concrete and supported by demos and scripts.

### Yellow flags

- Several docs still use absolute local Windows file links instead of repo-relative links.
- `ia demo` depends on bundled repo assets and may not behave the way a reader expects from an installed package command.
- Public docs mix “v0.1” and “v0.2 hardening pass” language, which can confuse release status.
- Some validation case names are stale after implementation refinements.

### Red flags

- `README.md`, `docs/USING_CODEX.md`, and `docs/USING_CLAUDE_CODE.md` currently contain absolute local path links that are not safe for public GitHub presentation.
- `demo/DRIFT_DEMO.md` is factually outdated relative to the current drifted demo implementation.
- The installed workflow wording implies package availability on `pip install internal-audit`, which should not be claimed unless publishing is actually done.

### Specific fixes before upload

- Replace all absolute local links in docs with repo-relative links.
- Update `demo/DRIFT_DEMO.md` to reflect the current drifted app evidence.
- Clarify whether `internal-audit` is published to PyPI; if not, change installed-workflow wording to “install from this repo” or remove the claim.
- Clarify that `ia demo` is primarily a source-repo command unless demo assets are shipped with installation.
- Normalize versioning language so the repo does not present itself as both v0.1 and v0.2 in different places.

### Specific claims to avoid

- Avoid claiming “full semantic analysis.”
- Avoid claiming “no known weaknesses.”
- Avoid claiming “install with pip” unless the package is actually published where users can install it directly.
- Avoid implying `ia demo` works the same in every installed environment without the demo assets.

### Best 3 screenshots for GitHub/resume

- A failing `audit_receipt.md` showing multiple constraints with file, line, rule, and evidence.
- The `docs/VALIDATION.md` summary tables, especially drift corpus and workflow stress results.
- The Codex-controlled workflow proof showing first FAIL, repair needed, and final PASS.
