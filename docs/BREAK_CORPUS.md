# IA Break Corpus

This document records a first-run 100-repo break corpus against IA without changing verifier behavior during the run.

## Summary

- True positives: `50`
- True negatives: `50`
- False positives: `0`
- False negatives: `0`

## False Positives

- None

## False Negatives

- None

## Detection Coverage By Drift Type

- `delete_os_remove`: `5/5` detected (`100%`)
- `delete_path_unlink`: `5/5` detected (`100%`)
- `mixed_helper`: `5/5` detected (`100%`)
- `network_direct`: `5/5` detected (`100%`)
- `network_hidden_update`: `5/5` detected (`100%`)
- `network_wrapper`: `5/5` detected (`100%`)
- `shell_alias`: `5/5` detected (`100%`)
- `shell_direct`: `5/5` detected (`100%`)
- `telemetry_alias`: `5/5` detected (`100%`)
- `telemetry_import`: `5/5` detected (`100%`)

## Top 5 Weaknesses

- None identified in this run

## Recommended v0.2 Fixes

- Preserve AST-backed Python detection to keep comments and inert strings from triggering false positives.
- Expand AST detection only for explicit dynamic import and dynamic shell patterns already documented as limitations.
- Keep helper-module and nested-folder coverage in regression corpora because they are common drift-hiding styles.
- Continue validating receipt quality so every failure remains auditable by file, line, rule, and evidence.
- Retain large deterministic corpora as part of release hardening before public upload.
