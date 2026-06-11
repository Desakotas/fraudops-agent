# Devpost Submission Checklist

Deadline: June 11, 2026 at 5:00 PM EDT.

## Required

- [ ] Hosted project URL
- [ ] Public GitHub repository URL
- [x] Complete open-source license in repository root
- [ ] License selected in the GitHub repository About section
- [ ] Approximately 3-minute demo video URL
- [ ] MongoDB partner track selected
- [ ] Devpost form completed

## Hosted Demo

- [ ] Gemini result label shows `adk:vertex:gemini:gemini-3.5-flash`
- [ ] Cloud Run API uses a dedicated service account with
  `roles/aiplatform.user`
- [ ] Alert queue loads from MongoDB MCP
- [ ] A-1027 graph features include `pass_through` and `fan_out`
- [ ] Tool activity is visible
- [ ] Save writes memo and tasks
- [ ] Case and alert status change to `REVIEWED`
- [ ] Browser console contains no errors
- [ ] No credentials appear in browser source or repository

## Repository

- [ ] Repository is public
- [ ] Description and topics are configured
- [ ] Hosted demo URL is placed in the repository About section
- [ ] README includes architecture, local setup, evaluation, safety, and demo
- [ ] GitHub Actions CI passes

## Demo Video

- [ ] Show alert queue and select A-1027
- [ ] Show MongoDB MCP retrieval tool calls
- [ ] Show deterministic graph features and transaction graph
- [ ] Show RuleDNA lineage
- [ ] Show Gemini memo and safety language
- [ ] Approve the memo
- [ ] Show `OPEN -> REVIEWED`
- [ ] End with the FraudOps Agent tagline
