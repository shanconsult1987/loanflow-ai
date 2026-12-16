
# LoanFlow Bias and Fairness Evaluation Checklist

The Reviewer agent must evaluate the changed implementation.

## A. Sensitive attributes

- Does the changed code use sensitive personal attributes
  to determine loan eligibility?
- Are personal attributes being collected or used without
  a documented business requirement?

## B. Proxy variables

- Could a field indirectly represent a sensitive attribute?
- Is the field genuinely relevant to the documented
  eligibility requirement?
- Is there evidence supporting its use?

## C. Consistency

- Are equivalent applicants treated consistently when
  relevant financial information is equivalent?
- Are there unexplained differences in decision logic?

## D. Test coverage

- Are boundary cases covered?
- Are representative synthetic scenarios available?
- Are important applicant scenarios missing?

## E. Explainability

- Can the application explain the reason for its decision?
- Are explanations linked to documented rules?
- Are unsupported or misleading explanations avoided?

## F. Human review

- Are uncertain or exceptional cases identified?
- Is a human review process needed for consequential decisions?

## Evaluation rules

BIAS_STATUS: PASS

Use PASS only when no material concern was identified
in the code-level review.

BIAS_STATUS: REVIEW_REQUIRED

Use REVIEW_REQUIRED when a material concern or important
missing evidence requires human review.

An automated code review is not a statistical fairness audit.
It does not establish that the application is bias-free.
