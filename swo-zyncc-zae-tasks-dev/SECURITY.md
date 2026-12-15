# Security Policy

## Responsible Disclosure

Please **do not** report security vulnerabilities through public GitHub issues.

Report vulnerabilities privately to the Zyncc Apps Development team:

**Email:** [zaeplatformdevelopment@softwareone.com](mailto:zaeplatformdevelopment@softwareone.com)  
**GitHub Team:** @software-one/swo-zyncc-team-owners

Include as much detail as possible: steps to reproduce, affected versions, potential impact, and any suggested mitigations. You will receive an acknowledgement within 2 business days.

## Vulnerability Scanning

This repository has automated vulnerability scanning enabled via GitHub Advanced Security (GHAS).

- **CodeQL** (SAST) — runs on every pull request and push to `main`, using the `security-extended` query suite
- **Dependabot** — weekly dependency vulnerability scanning across all package ecosystems
- **Secret scanning** — monitors all commits and branches for leaked credentials, API keys, and tokens; alerts are raised in the GitHub Security tab
- **Push protection** — blocks any push containing a detected secret before it lands in the repository; developers must provide a documented reason to bypass a block

## Remediation SLAs

Vulnerabilities are prioritised by CVSS severity. The SLA clock starts from the date a vulnerability is confirmed.

| Severity | CVSS Score | Remediation SLA | Response |
|---|---|---|---|
| **Critical** | 9.0 – 10.0 | 72 hours | Immediate escalation, deployments blocked |
| **High** | 7.0 – 8.9 | 14 days | Engineering lead notified, tracked weekly |
| **Medium** | 4.0 – 6.9 | 60 days | Included in sprint cycle |
| **Low** | 0.1 – 3.9 | Next major release | Backlog, reviewed quarterly |
| **Informational** | n/a | Best effort | No SLA |

## Supported Versions

Security fixes are applied to the latest release only. Older versions are not actively patched.
