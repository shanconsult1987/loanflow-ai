
---
applyTo: "static/**/*.js,static/**/*.css,templates/**/*.html"
---

# LoanFlow Frontend Instructions

These instructions apply to frontend files.

## Technology

- Use vanilla JavaScript.
- Use HTML and CSS.
- Do not introduce frontend frameworks.
- Keep the interface simple and accessible.

## Localization

Support:
- English
- Spanish
- French

All visible UI labels must support localization.

Do not hardcode new user-facing messages
without adding their translations.

## UI conventions

- Use clear field labels.
- Validate forms before submission.
- Display meaningful errors.
- Disable submission buttons when required fields are invalid.
- Never expose sensitive customer information unnecessarily.

## API integration

- Use the existing Flask API.
- Use JSON for API requests.
- Clear cached data after successful updates.
- Handle API errors explicitly.
