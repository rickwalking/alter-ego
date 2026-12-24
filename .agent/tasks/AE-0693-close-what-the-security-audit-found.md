# AE-0693 — Close what the security audit found

Status: In Development
Tier: T1
Priority: High
Type: Bug
Area: Full-stack
Owner: Unassigned
Branch: fix/ae-0693-security-audit
Created: 2026-12-24
Updated: 2026-12-24

## Goal

The weaknesses that the audit of 2026-12-24 found in the repository are closed, and a test fails when one of them comes back.

## Problem

- The deploy ran third-party GitHub Actions by branch or tag. Whoever controls that action could change what runs with the
  server's SSH key.
- A maintenance script held a database password. That password was replaced on the server on 2026-12-24 and no longer works.
- The pages allowed `eval`, and scripts could send data to any host.
- Without a list of allowed origins the API answered every site and also allowed cookies.
- The deploy did not remove deleted files from `frontend/public`, so a removed file stayed online.

## Scope

- Third-party actions fixed to a commit. The script with the password deleted.
- A narrower Content-Security-Policy in production, and a Permissions-Policy on the pages.
- No cookies for other sites when any origin is allowed.
- `frontend/public` is wiped before the code is copied to the server.

## Non-Goals

- The server's address behind Cloudflare: AE-0300.
- `'unsafe-inline'` for scripts: Next.js needs a nonce per request for that, which ends static pages.
- `orjson` and `pillow`: no fixed version has been published.

## Acceptance Criteria

- [x] WHEN a workflow uses an action that GitHub does not publish THE action SHALL be fixed to one commit.
- [x] THE repository SHALL hold no real password in a database address.
- [x] WHEN a page is served in production THE policy SHALL not allow `eval`, and SHALL name each host that a script may reach.
- [x] WHEN any origin is allowed THE API SHALL not allow cookies.
- [x] WHEN a file is deleted from `frontend/public` THE next deploy SHALL remove it from the server.
- [x] THE site and the dashboard SHALL work in a browser under the new policy.

## Gherkin Scenarios

- `backend/tests/features/security_hardening_ae0693.feature`

## Affected Areas

- Backend: CORS setup
- Frontend: response headers
- Infra: GitHub workflows, deploy

## Dependencies

- Related: AE-0300, AE-0302, AE-0305

## QA Checklist

- [ ] Security reviewed
- [ ] Code quality reviewed
- [ ] Acceptance criteria validated
- [ ] Edge cases tested
- [ ] Orphan/unfinished code checked

## Progress Log

### 2026-12-24

Audit with ZAP, Nuclei, Semgrep, gitleaks, pip-audit and npm audit against a local copy. ZAP reported two SQL injections;
both are false: every raw statement is a constant with bound parameters.

## Files Touched

See the pull request.

## Test Evidence

See `.agent/reports/AE-0693.dev-summary.md`.

## QA Report

Pending.

## Decision Log

- The policy names hosts instead of `https:`, so a script that gets into a page cannot send what it reads elsewhere.

## Blockers

None.
