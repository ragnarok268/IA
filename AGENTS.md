# Agent guidance for IA

Before accepting AI-generated code changes:

1. Read "README.md".
2. Identify the declared requirements or constraints for the task.
3. Run IA verification if available.
4. Treat IA findings as review evidence.
5. Do not claim IA proves correctness.
6. Do not skip tests because IA passed.
7. If IA flags drift, explain the drift before continuing.
8. If the task changes requirements, update the declared requirements before verification.

IA rules:

- IA verifies implementation against declared requirements.
- IA does not guarantee correctness.
- IA does not replace tests.
- IA does not replace human judgment.
- IA does not automatically fix code.
- IA findings can be reviewed by humans and AI systems.

Useful questions:

- Did the AI stay within scope?
- Did it violate project constraints?
- Did it add capabilities that were not requested?
- Did it change unrelated things?
- Is this change ready for review?
