# Official Rules Compliance

Source reviewed: Google Cloud Rapid Agent Hackathon - Google Cloud
Partnerships Official Rules.

Deadline: June 11, 2026 at 2:00 PM PT / 5:00 PM EDT.

## Current Assessment

The repository is implementation-ready for the MongoDB track, but the
submission is not complete until the live integrations, hosted URL, public
repository, video, and Devpost form are finished.

| Requirement | Status | Evidence or remaining action |
| --- | --- | --- |
| Functional agent powered by Gemini | Ready; live verification pending | Google ADK Runner invokes Gemini 3.5 Flash through Vertex AI. Run `make check-integrations` with Google Cloud credentials. |
| Google Cloud Agent Builder / agent tooling | Ready | The live memo step uses Google Agent Development Kit, and `backend/fraudops_adk` exposes an ADK root agent. Describe this as Google ADK on Vertex AI Agent Platform in the submission. |
| Partner MCP integration | Ready; live verification pending | MongoDB track uses the official MongoDB MCP Server for reads and approval-gated writes. Configure Atlas/MCP and show the tool activity in the video. |
| Google Cloud deployment | Configured; not deployed | `cloudbuild.yaml` builds and deploys the API and web services to Cloud Run. A real hosted URL is still required. |
| Supported platform | Pass | The project is a web application. |
| New original project | Entrant confirmation required | Confirm that the project was first created during the May 5-June 11, 2026 contest period and is your original work. |
| Only permitted AI tools | Pass in code | Vertex AI Gemini is the only generative AI service. NetworkX calculations and the deterministic offline fallback are non-AI code. Do not add another AI provider. |
| Human approval | Pass | Database write-back is unavailable until the analyst explicitly saves the memo. |
| Public source repository | Not complete | Publish the repository publicly on GitHub. |
| Open-source license | Pass in repository | Root `LICENSE` is Apache-2.0. Select Apache-2.0 in the GitHub About section so it is visible. |
| Installation and run instructions | Pass | `README.md` contains local, integration, test, and deployment instructions. |
| Hosted project URL | Not complete | Deploy to Cloud Run and place the public web URL in Devpost and GitHub About. |
| English description | Ready | `docs/DEVPOST_SUBMISSION.md` contains an English submission draft. |
| Public demo video | Not complete | Publish a YouTube or Vimeo video no longer than three minutes, in English or with English subtitles. |
| Synthetic/authorized data | Pass | The repository generates synthetic data only. |
| Entrant eligibility | Entrant confirmation required | Confirm age, residence, employer/government restrictions, sanctions status, and team eligibility directly against the official rules. |

## Submission Blockers

1. Configure a Google Cloud project with billing, Vertex AI, and Application
   Default Credentials.
2. Configure MongoDB Atlas and the official MongoDB MCP Server, load the seed
   data, and make `make check-integrations` pass.
3. Deploy the API and web services to Cloud Run and test the complete
   `A-1027` save workflow.
4. Publish this repository to a public GitHub repository with Apache-2.0
   visible in About.
5. Record and publish a public demo video of three minutes or less.
6. Complete and submit the Devpost entry before the deadline.

## Credit and Billing Note

Use Vertex AI rather than the Gemini Developer API for the final project.
Google Cloud's current free-trial documentation states that the $300 Welcome
credit applies to eligible Google Cloud products but cannot be used for Gemini
API costs billed through Google AI Studio. Vertex AI, Cloud Run, Cloud Build,
Artifact Registry, and Secret Manager stay inside the Google Cloud billing
project. Configure a low billing budget alert before deployment; budget alerts
notify you but do not impose a hard spending cap.
