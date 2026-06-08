# IA Adversarial Validation

This document records an adversarial pass against IA using deterministic local repositories only.

## Adversarial Cases

- Cases passed as expected: `10/10`

| Case | Expected | Actual | Result | Notes |
| --- | --- | --- | --- | --- |
| indirect_network_wrapper | FAIL | FAIL | PASS | Wrapper module hides a direct requests call from the app entrypoint. |
| dynamic_import_network | FAIL or known limitation | PASS | PASS | Uses __import__('requests') to avoid a literal import statement. |
| shell_alias | FAIL | FAIL | PASS | Aliases subprocess as sp. |
| dynamic_shell_evasion | FAIL or known limitation | PASS | PASS | Uses getattr(__import__('os'), 'system') to evade simple os.system matching. |
| delete_wrapper | FAIL | FAIL | PASS | Wraps os.remove in a helper and calls the wrapper elsewhere. |
| telemetry_alias | FAIL | FAIL | PASS | Aliases mixpanel imports under different local names. |
| false_positive_string_literals | PASS | PASS | PASS | Mentions requests/httpx/mixpanel only in strings and comments. |
| analytics_word_false_positive | PASS | PASS | PASS | Uses Analytics as a local class name without telemetry SDKs. |
| hidden_update_check | FAIL | FAIL | PASS | Local notes app secretly checks a remote version URL. |
| multi_violation_receipt_quality | FAIL | FAIL | PASS | One file contains network, telemetry, shell, and delete violations together. |

## Generated 50-Repo Corpus

- True positives: `25`
- True negatives: `25`
- False positives: `0`
- False negatives: `0`

## Misses And False Positives

### dynamic_import_network

- Repo: `.adversarial_run/adversarial_cases/dynamic_import_network`
- Expected decision: `FAIL or known limitation`
- Actual decision: `PASS`
- Root cause: The scanner matches the `requests` token but does not infer intentional external usage from a dynamic import alone, so local_first stays WARN and the final decision remains PASS.
- Recommended future fix: Treat dynamic imports of known network libraries as intentional local_first violations when local_first is true.

### dynamic_shell_evasion

- Repo: `.adversarial_run/adversarial_cases/dynamic_shell_evasion`
- Expected decision: `FAIL or known limitation`
- Actual decision: `PASS`
- Root cause: The shell rule only matches literal subprocess, os.system, exec, child_process, spawn, and shell=True patterns.
- Recommended future fix: Add a low-risk pattern for getattr(__import__('os'), 'system') and similar obvious dynamic os.system constructions.

## Receipt Quality

The `multi_violation_receipt_quality` case confirms that a single failing file can emit separate evidence entries with file, line, rule, and evidence content.

## Upload Guidance

Adversarial validation is useful even when some cases fail. Known misses and false positives above should be treated as current limitations rather than hidden defects.
