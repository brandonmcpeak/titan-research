# AGENTS: titan-research

## What this is

A Claude Code plugin for multi-phase deep research, installed with `/plugin marketplace add brandonmcpeak/titan-research`. This repository is the public distribution. The skill is developed in a private source repository and copied here for release; changes flow source to this repo, not the reverse.

## Lifecycle

```yaml
lifecycle: {stage: live, deploy_boundary: commit, push_hold: true}
```

This repository is public. Every push publishes. No automated job pushes it: a push happens only after the owner says yes to the exact change.

## Rules for agents and contributors

- Public content only. No local file paths, client names, personal names other than the owner's, email addresses, pay figures or secrets.
- Follow `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md` and semantic versioning per `STABILITY.md`.
- Commit by explicit path. Never force-push.
