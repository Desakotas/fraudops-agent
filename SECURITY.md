# Security Policy

FraudOps Agent is a hackathon demonstration that uses synthetic data only. It is
not a production fraud, AML, or case-management system.

## Supported Version

Only the latest commit on the `main` branch is supported.

## Reporting a Vulnerability

Do not open a public issue containing credentials, customer data, or exploit
details. Contact the repository owner privately through the email or security
contact listed on their GitHub profile.

Include:

- A description of the issue and affected component
- Reproduction steps
- Potential impact
- Suggested mitigation, if known

## Deployment Boundary

- No real customer or transaction data is permitted.
- Vertex AI must use the Cloud Run service identity. MongoDB credentials must
  be stored in environment variables or Google Secret Manager.
- The browser must communicate with the FastAPI service through the Next.js
  server proxy. The shared proxy token must never use a `NEXT_PUBLIC_` variable.
- MongoDB credentials must belong to a dedicated user scoped to the `fraudops`
  database.
- MongoDB MCP exposes only `find` and `update-many` to the application.
- The hosted demo should use billing alerts, Cloud Run instance limits, and
  isolated synthetic collections.
