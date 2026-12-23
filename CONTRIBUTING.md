# Contributing

Thanks for helping make home agents safer. This repository is the open gate and evaluation harness from [Smart Homes by KynexWorks](https://kynexworks.com.au/smart-homes/).

## Good first contributions

- **New labelled cases.** Add a case to `hackathon/gate_eval/cases.json` (or `identity_cases.json`) with its expected decision and reason. Write the label from the policy in [docs/hackathon/requirements.md](docs/hackathon/requirements.md) *before* you run it, and never change a label to match a result.
- **Bug reports.** A case where the gate proceeds when it should hold or decline is the most valuable thing you can send us.
- **Docs and examples.** Clearer setup steps, diagrams, or a write-up of how you used the gate.

## Ground rules

- The product modules in `backend/smart_home/` are copied from the private Smart Homes source (see [NOTICE.md](NOTICE.md)). Propose changes to them in an issue first, so they can be made upstream.
- No real credentials, device IDs, home addresses, IP addresses or voice recordings in code, cases, issues or pull requests. Use synthetic values.
- Keep runs offline and deterministic. The sample reports must stay byte-identical.

## Sign your commits (Developer Certificate of Origin)

Every commit must carry a `Signed-off-by` line. It certifies that you wrote the change or otherwise have the right to submit it under this project's licence, as set out in the [Developer Certificate of Origin](https://developercertificate.org/). Add it with:

```sh
git commit -s -m "Your message"
```

Pull requests with unsigned commits can't be merged. If you forget, `git commit --amend -s` fixes the last commit.

## How to submit a change

1. Fork the repository and create a branch.
2. Set up and run the checks (see [AGENTS.md](AGENTS.md) for the exact commands):
   ```sh
   python3.14 -m venv backend/.venv
   backend/.venv/bin/python -m pip install -r requirements.txt
   backend/.venv/bin/python -m pytest hackathon/tests -q
   hackathon/run.sh | diff - hackathon/sample_output/report.md
   hackathon/run.sh --identity | diff - hackathon/sample_output/report_identity.md
   ```
3. If your change is meant to alter the reports, regenerate the samples in the same pull request and explain why in its description.
4. Sign off every commit (`git commit -s`), then open a pull request using the template.

By contributing, you agree that your contribution is licensed under the [Apache License 2.0](LICENSE).

## Questions, support and the full product

Email [hello@kynexworks.com.au](mailto:hello@kynexworks.com.au), or see [SUPPORT.md](SUPPORT.md).
