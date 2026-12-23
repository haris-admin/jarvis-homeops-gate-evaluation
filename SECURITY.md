# Security policy

This repository is a safety gate, so we take reports seriously.

## Reporting a vulnerability

Please **do not** open a public issue. Email **[hello@kynexworks.com.au](mailto:hello@kynexworks.com.au)** with the subject line "Security", and include:

- what you found and which file or case it affects,
- steps or a case that shows it (synthetic data only),
- what you think the impact is.

This project is maintained on a best-effort basis, so there is no promised response time, but security reports are read first and we'll keep you updated until a fix is out. We are happy to credit you once a fix is out, if you'd like.

## Known open issue

Case **C09** is a known, disclosed gap: an unverified connected agent asking to switch an approved device should be held for a person, but the gate proceeds today. See the [sample report](hackathon/sample_output/report.md). You don't need to report it again, but ideas for closing it are welcome.

## Scope

This repository holds the gate, the audit-chain verifier and the evaluation harness. It runs offline with synthetic keys. The full Smart Homes product is private; if you find something that may affect it, use the same email.
