# AGENTS.md

Guide for coding agents (and humans) working in this repository.

## What this is

An offline evaluation of the Smart Homes tool gate. Scripted proposals go through the gate, which returns **proceed**, **needs confirmation** (hold) or **refused** (decline). The harness scores those decisions against labels that an AI assistant drafted from the written policy and the owner reviewed and writes a Markdown report. No network, model, device or credential is used.

## Layout

| Path | What it holds | May you edit it? |
|---|---|---|
| `backend/smart_home/` | Product modules (gate in `core/tools.py`, audit chain in `core/audit_chain.py`), copied from the private product (code unchanged). See `NOTICE.md`. | No. Propose changes in an issue. |
| `hackathon/gate_eval/` | Harness: `runner.py` (scoring and report), `home.py` (simulated home), `identity.py` (optional signed-identity layer), `audit.py`. | Yes |
| `hackathon/gate_eval/cases.json`, `identity_cases.json` | Labelled cases. | Add cases. Never change a label to match a result. |
| `hackathon/gate_eval/registry.json` | Synthetic public keys only. | Only via `identity.py` helpers |
| `hackathon/gate_eval/own_gate.py`, `examples/` | Runs the cases through another gate (`--gate file.py:function`). | Yes |
| `hackathon/sample_output/` | Expected reports. CI diffs against them. | Regenerate only when a change is meant to alter results |
| `hackathon/tests/` | Pytest suite (74 tests). | Yes |
| `docs/hackathon/` | Policy under test, evidence brief, diagram, disclosure. | Yes |

## Setup

Python 3.14 is pinned in `.python-version` (the suite also passes on 3.12 and 3.13).

```sh
python3.14 -m venv backend/.venv
backend/.venv/bin/python -m pip install -r requirements.txt
```

## Checks to run before you finish

```sh
backend/.venv/bin/python -m pytest hackathon/tests -q
hackathon/run.sh | diff - hackathon/sample_output/report.md
hackathon/run.sh --identity | diff - hackathon/sample_output/report_identity.md
```

All three must pass (the diffs must print nothing). CI (`.github/workflows/evaluate.yml`) runs the same steps.

## Rules

- Keep everything offline and deterministic. Output must be byte-identical across runs.
- Never add real secrets, device IDs, IP addresses, home addresses, names or recordings. Keys are derived from a public synthetic seed on purpose; there is a test (`test_hk13_package_holds_no_secret_shaped_text`) that fails on secret-shaped text.
- Don't edit `backend/smart_home/` in this repo.
- Labels come from the written policy in `docs/hackathon/requirements.md`, not from what the gate returns.
- Case C09 is a known open gap (the gate proceeds where the owner wants a hold). Keep it marked `proposed` and unscored unless the product gate changes.

## Commits

Sign off every commit (`git commit -s`). The project requires a Developer Certificate of Origin sign-off; see CONTRIBUTING.md.

## Contact

Maintainer: KynexWorks, [hello@kynexworks.com.au](mailto:hello@kynexworks.com.au). Full product: [kynexworks.com.au/smart-homes](https://kynexworks.com.au/smart-homes/).
