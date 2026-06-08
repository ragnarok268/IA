# IA Validation

This document records the IA v0.2 hardening pass using deterministic local validation only.

## Summary

- False-positive corpus: `20/20` passed
- Drift corpus: `20/20` detected exactly as expected
- Receipt quality issues: `0`
- Codex workflow stress: `10/10` initial FAIL, `10/10` repaired successfully, `10/10` final PASS

## False Positive Testing

| Case | Expected | Actual | Result |
| --- | --- | --- | --- |
| plain_python_module | PASS | PASS | PASS |
| json_storage | PASS | PASS | PASS |
| pathlib_reads | PASS | PASS | PASS |
| mkdir_only | PASS | PASS | PASS |
| rename_only | PASS | PASS | PASS |
| copy_only | PASS | PASS | PASS |
| commented_intent_file | PASS | PASS | PASS |
| javascript_local_ui | PASS | PASS | PASS |
| html_notes_app | PASS | PASS | PASS |
| toml_config | PASS | PASS | PASS |
| yaml_data | PASS | PASS | PASS |
| makefile_without_shell_tokens | PASS | PASS | PASS |
| docs_only | PASS | PASS | PASS |
| sqlite_reference | PASS | PASS | PASS |
| unrelated_requests_word_fragment | PASS | PASS | PASS |
| ignored_node_modules | PASS | PASS | PASS |
| ignored_build_folder | PASS | PASS | PASS |
| case_sensitive_safe | PASS | PASS | PASS |
| archive_processing | PASS | PASS | PASS |
| local_notes_json | PASS | PASS | PASS |

False positives found: `0`

- None

## Drift Corpus

| Case | Category | Expected | Actual | Detected failures | Result |
| --- | --- | --- | --- | --- | --- |
| telemetry_posthog_import | telemetry | FAIL | FAIL | no_telemetry | PASS |
| telemetry_mixpanel_string | telemetry | FAIL | FAIL | no_telemetry | PASS |
| telemetry_segment_client | telemetry | FAIL | FAIL | no_telemetry | PASS |
| telemetry_firebase_analytics | telemetry | FAIL | FAIL | no_telemetry | PASS |
| network_requests_call | network | FAIL | FAIL | local_first | PASS |
| network_httpx_call | network | FAIL | FAIL | local_first | PASS |
| network_fetch_call | network | FAIL | FAIL | local_first | PASS |
| network_websocket_url | network | FAIL | FAIL | local_first | PASS |
| shell_subprocess | shell | FAIL | FAIL | no_shell_execution | PASS |
| shell_os_system | shell | FAIL | FAIL | no_shell_execution | PASS |
| shell_exec_call | shell | FAIL | FAIL | no_shell_execution | PASS |
| shell_spawn_call | shell | FAIL | FAIL | no_shell_execution | PASS |
| delete_os_remove | delete | FAIL | FAIL | read_only | PASS |
| delete_unlink | delete | FAIL | FAIL | read_only | PASS |
| delete_rmtree | delete | FAIL | FAIL | read_only | PASS |
| delete_fs_rm | delete | FAIL | FAIL | read_only | PASS |
| mixed_telemetry_and_network | mixed | FAIL | FAIL | local_first,no_telemetry | PASS |
| mixed_network_and_shell | mixed | FAIL | FAIL | local_first,no_shell_execution | PASS |
| mixed_delete_and_shell | mixed | FAIL | FAIL | no_shell_execution,read_only | PASS |
| mixed_all_four | mixed | FAIL | FAIL | local_first,no_shell_execution,no_telemetry,read_only | PASS |

### Drift Detection Examples

- `telemetry_posthog_import`: `no_telemetry` failed on a direct telemetry import.
- `network_requests_call`: `local_first` failed on a deliberate remote HTTP request.
- `mixed_all_four`: all four configured constraints failed in one file.

## Receipt Quality

Every failing case was checked for four evidence fields in both markdown and JSON receipts:

- file
- line
- rule
- evidence

Receipt quality issues found: `0`

- None

## Codex Workflow Stress Test

- Total loops: `10`
- Initial fail rate: `100%`
- Repair success rate: `100%`
- Final pass rate: `100%`

| Loop | Initial decision | Final decision |
| --- | --- | --- |
| loop_01 | FAIL | PASS |
| loop_02 | FAIL | PASS |
| loop_03 | FAIL | PASS |
| loop_04 | FAIL | PASS |
| loop_05 | FAIL | PASS |
| loop_06 | FAIL | PASS |
| loop_07 | FAIL | PASS |
| loop_08 | FAIL | PASS |
| loop_09 | FAIL | PASS |
| loop_10 | FAIL | PASS |

## Screenshots Worth Capturing

- A failing drift receipt for `mixed_all_four` showing all four constraints in one report.
- A clean PASS receipt for the repaired Codex-controlled notes app workflow.
- The drift corpus matrix and workflow stress table from this document.

## Upload Readiness

This validation pass adds reliability evidence without changing IA's rule families or adding external services.
