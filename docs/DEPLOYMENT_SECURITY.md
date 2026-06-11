# Hosted Demo Security

The Devpost rules require a hosted project URL. The recommended submission
topology keeps the UI public for judges while keeping service credentials out of
the browser.

```text
Public browser
    |
    v
Public Cloud Run: fraudops-web
    |  X-FraudOps-Proxy-Token (server-side secret)
    v
Cloud Run: fraudops-api
    |
    +--> Vertex AI Gemini (Cloud Run service identity)
    |
    +--> authenticated MongoDB MCP service
             |
             v
        Atlas database: fraudops
        synthetic data only
```

## Required Controls

1. Never place `GOOGLE_API_KEY`, `MDB_MCP_CONNECTION_STRING`,
   `MCP_AUTH_TOKEN`, service-account key files, or `API_SHARED_SECRET` in
   GitHub.
2. Set the same random `API_SHARED_SECRET` on the web and API Cloud Run
   services. The Next.js server adds it to proxied API calls.
3. Configure `BACKEND_API_URL` only on the web service. It is a server-side
   variable and is not compiled into browser JavaScript.
4. Use a dedicated Atlas database user with `readWrite` on `fraudops` only.
5. Keep all demo data synthetic and use a separate Atlas project or cluster
   from any personal or production data.
6. Protect the remote MCP endpoint with authentication. Do not expose an
   unauthenticated MongoDB MCP HTTP service.
7. Set Cloud Run maximum instances and Google Cloud billing alerts to limit
   Gemini and infrastructure abuse.
8. Restrict CORS to the deployed web URL.
9. Disable the demo reset endpoint in MCP/hosted mode.
10. Rotate all secrets after judging.
11. Assign a dedicated Cloud Run service account with
    `roles/aiplatform.user`; do not upload a service-account JSON key.

## Judge Access

The hosted web URL can be public. Judges do not need direct access to the API,
MongoDB, MCP endpoint, or secrets. The public workflow is constrained to
synthetic alerts and fixed application operations.

## Recommended Cloud Run Limits

- API minimum instances: 1
- API maximum instances: 1
- Web maximum instances: 2
- API concurrency: 20
- API request timeout: 60 seconds
- Cloud Billing budget alert: a low hackathon-specific threshold

The single API instance is intentional for this hackathon build because pending
approval drafts are held in process memory. A production version should persist
draft state in MongoDB before enabling horizontal scaling.
