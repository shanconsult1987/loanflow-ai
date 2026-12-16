
# LoanFlow Multi-Agent Orchestration Policy

## Orchestration model

Hierarchical coordination with sequential approval gates.

## Lead orchestrator

Responsibilities:

- Receive the business requirement.
- Delegate planning.
- Validate the plan.
- Request human approval.
- Delegate implementation.
- Request independent review.
- Collect evidence.
- Escalate unresolved conflicts.

## Planner agent

Can:
- Read project files.
- Inspect requirements.
- Create plans.

Cannot:
- Modify application code.
- Approve changes.

## Developer agent

Can:
- Read source files.
- Modify approved source files.

Cannot:
- Approve financial loans.
- Modify governance policies.
- Bypass review.

## Reviewer agent

Can:
- Inspect source files.
- Inspect test evidence.
- Produce review reports.

Cannot:
- Modify implementation.
- Approve its own findings.

## Isolation

Each independent task must have:

- A unique task identifier.
- A defined set of files.
- A named owner.
- An expected output.
- An explicit completion status.

## Conflict resolution

If two agents modify the same file:

1. Stop conflicting work.
2. Inspect both changes.
3. Identify the approved source of truth.
4. Reconcile changes.
5. Run tests again.
6. Request human review.

## Failure recovery

- Failed agent: reassign or retry.
- Stalled agent: escalate.
- Invalid implementation: rollback.
- Conflicting implementation: isolate and reconcile.
- Incomplete implementation: resume from the last approved checkpoint.

## Audit

Record:
- Task ID.
- Agent.
- Input requirement.
- Output artefact.
- Files modified.
- Test evidence.
- Review result.
- Human approval.
