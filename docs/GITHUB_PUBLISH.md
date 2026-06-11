# Publish the Public GitHub Repository

The local repository is prepared for publication. The GitHub CLI is not
installed in the current environment, so create the remote repository through
the GitHub website.

1. Open `https://github.com/new`.
2. Repository name: `fraudops-agent`.
3. Description:

   `Human-approved financial alert investigation agent built with Gemini, Google ADK, MongoDB MCP, and Cloud Run.`

4. Choose **Public**.
5. Do not add another README, `.gitignore`, or license.
6. Create the repository.
7. Run:

```bash
git remote add origin https://github.com/YOUR_USERNAME/fraudops-agent.git
git push -u origin main
```

8. On the repository page, open the About settings and add:

- Website: the deployed Cloud Run web URL
- Topics: `gemini`, `google-adk`, `mongodb`, `mcp`, `cloud-run`, `fastapi`,
  `nextjs`, `fraud-detection`, `hackathon`

GitHub should detect `Apache-2.0` from the root `LICENSE` file. Confirm the
license appears near the top of the repository page before submitting Devpost.

