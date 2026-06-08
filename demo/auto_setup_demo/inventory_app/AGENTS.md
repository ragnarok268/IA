# AGENTS

If `intent.yaml` is missing, ask setup questions before coding:

- What are you building?
- Should it be local-first?
- Is telemetry allowed?
- Is shell execution allowed?
- Are destructive file operations allowed?
- What defines success?

After collecting answers:

1. Generate `intent.yaml`.
2. Generate `.ia/IA_INSTRUCTIONS.md`.
3. Continue implementation under that contract.
4. Run `ia check` before completion.
5. If IA returns `FAIL`, read the receipt, repair the reported drift, and rerun IA.

Project setup summary:

- product: inventory app
- local_first: true
- no_telemetry: true
- no_shell_execution: false
- read_only: false
- success: users can track item counts and update stock locally on one machine
