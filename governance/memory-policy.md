
# LoanFlow Agent Memory Policy

## Purpose

Maintain continuity across agent tasks and sessions.

## Memory categories

### Short-term

- Current task.
- Current reasoning context.
- Temporary tool results.

### Long-term

- Application architecture.
- Coding standards.
- Business rules.
- Approved design decisions.

### External

- Implementation plans.
- Pull requests.
- Test results.
- Review reports.
- Decision records.

## Persistence rules

- Persist important decisions in Markdown.
- Persist execution status in task-state records.
- Do not persist PINs or credentials.
- Do not persist unnecessary customer information.
- Use task identifiers to link related artefacts.

## Expiration

- Temporary execution context expires when a task closes.
- Project standards remain until explicitly revised.
- Closed task records are retained according to repository retention policy.

## Context drift

Before resuming work:

1. Read the original requirement.
2. Read the approved plan.
3. Read the latest task state.
4. Inspect the current Git diff.
5. Identify any changed assumptions.
6. Ask for clarification if a decision conflicts.

Never assume previous agent output is still valid.
