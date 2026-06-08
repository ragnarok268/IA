# Security Policy

## Reporting a Vulnerability

If you discover a security issue in `internal-audit`, please do not open a public issue with exploit details.

Instead:

1. Prepare a short reproduction and impact summary.
2. Share the affected version or commit if known.
3. Include any suggested mitigation if you have one.

Until a dedicated private intake channel is published, treat this repository as an experimental public artifact and use responsible disclosure through the project maintainer's preferred contact path.

## Scope

This project is a local-first audit CLI. Relevant reports include:

- unsafe filesystem behavior
- unintended command execution
- unexpected network or telemetry behavior
- packaging or install issues that create security risk

Reports that are purely feature requests or rule-coverage gaps should go through the normal issue tracker.
