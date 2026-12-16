
---
name: loan-validation
description: Validates loan origination calculations, income limits, customer employment information and loan application test cases. Use when reviewing loan business rules, validating loan amounts or creating loan calculation tests.
---

# Loan Validation Skill

## Purpose

Validate the financial business rules implemented in LoanFlow AI.

Use this skill when asked to:
- Review loan calculations.
- Validate requested loan amounts.
- Inspect employment information.
- Identify missing loan validation scenarios.
- Create loan calculation tests.
- Investigate loan calculation failures.

## Business rules

### Suggested loan

Suggested loan amount:

Net income / 3, rounded to the nearest whole number.

### Maximum loan

Maximum permitted requested amount:

Net income / 2.

### Loan validation

A loan request must be rejected when:

- Net income is zero or negative.
- Requested amount is zero or negative.
- Requested amount exceeds the maximum.
- The customer does not exist.
- The employment record does not belong to the customer.
- Required employment information is missing.

## Validation procedure

When using this skill:

1. Inspect the loan calculation implementation.
2. Identify the source of net income.
3. Verify suggested loan calculation.
4. Verify maximum loan calculation.
5. Inspect the requested amount validation.
6. Inspect customer and employment relationships.
7. Identify missing error handling.
8. Compare implementation with the business rules.
9. Identify positive test cases.
10. Identify negative test cases.

## Required test scenarios

| Net income | Requested amount | Expected result |
|---:|---:|---|
| 90000 | 30000 | Accept |
| 90000 | 40000 | Accept |
| 90000 | 45000 | Accept |
| 90000 | 50000 | Reject |
| 60000 | 30000 | Accept |
| 60000 | 35000 | Reject |
| 90000 | -1000 | Reject |
| 90000 | 0 | Reject |

## Output format

Produce the following report:

### 1. Business rule verification

Explain whether each rule is correctly implemented.

### 2. Calculation verification

Show the expected and actual calculation.

### 3. Validation findings

Identify missing or incorrect validation.

### 4. Security findings

Check customer ownership and employment record relationships.

### 5. Test recommendations

List missing positive and negative test cases.

### 6. Final assessment

Classify findings as:

- PASS
- WARNING
- FAIL

## Restrictions

- Do not modify loan calculation rules.
- Do not approve loan applications.
- Do not use real customer information.
- Do not assume an implementation is correct without inspecting the source.
- Do not modify application files unless explicitly requested.
- Do not claim tests passed unless they were executed.
