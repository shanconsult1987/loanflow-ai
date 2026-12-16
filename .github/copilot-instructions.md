
# LoanFlow Repository Instructions

You are working in an existing Python application.

## General rules

- Inspect the existing repository before making changes.
- Do not create a new application or replace the existing application.
- Keep changes small and focused on the GitHub Issue.
- Follow the existing project structure and coding style.
- Do not invent business rules.
- Do not introduce unnecessary packages or frameworks.
- Do not add API keys, passwords, tokens, or secrets to files.
- Do not modify GitHub workflow, agent, or evaluation configuration
  unless the Issue explicitly requests it.

## Python rules

- Use the Python version configured in GitHub Actions.
- Add or update unit tests for changed functionality.
- Preserve existing functionality.
- Use clear variable and function names.
- Handle invalid inputs appropriately.

## Responsible AI rules

- Do not introduce decisions based on sensitive personal attributes.
- Do not assume a proxy variable is fair simply because it is
  not explicitly a sensitive attribute.
- Do not invent loan eligibility rules.
- Explain decision logic using documented business requirements.
- Flag missing fairness evidence for human review.

## Validation

Run the available Python unit tests:

python -m unittest discover -v

Report any tests that cannot be executed.
