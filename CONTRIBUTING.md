# Contributing

Thanks for your interest in improving `internal-audit`.

## Ground Rules

- Keep the tool deterministic and local-first.
- Do not add cloud calls, telemetry, or hidden AI behavior.
- Prefer small, reviewable changes.
- Preserve existing CLI behavior unless the change explicitly targets a bug.

## Development

From a source checkout:

```bash
python -m pip install -e .
python scripts/smoke_test.py
python scripts/hardening_validation.py
python scripts/adversarial_validation.py
python scripts/break_corpus.py
```

## Pull Requests

Please include:

- a short problem statement
- the smallest viable fix
- validation notes
- any new limitations or tradeoffs introduced

Documentation-only improvements are welcome, especially when they reduce onboarding friction or clarify current behavior versus prototype ideas.
