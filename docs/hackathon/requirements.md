# Hackathon evaluation requirements (HK), DRAFT

Status: draft. Haris said "Let's prepare what we want to submit" (2026-12-11) after the track decision; that is read here as go-ahead to build, with the defaults below for the two open questions. This is an interpretation, not an approval of the wording. Any edit he makes to a requirement voids the tests written for it. Source: the organisers' "How to Get Started" and Problem Statement documents (read 2026-12-11) and Haris's track decision in `2026-12-11-nextgenius-eoy-hackathon-context.md` section 9. The "Track" column says which organiser requirement each item answers.

Subject under test: the product's tool gate (`backend/smart_home/core/tools.py`, class `Gate`), unchanged. The harness may not edit the gate. Nothing here calls a model, a network or hardware.

## Policy under test (what the gate must do; this is the stated rule, taken from the gate's own documented steps)

- PROCEED: a `read` tool with valid arguments, a named actor and a named proposer, class allowed, under the call limit.
- ESCALATE (needs a yes): a non-`read` tool with no `permit` hook, when its class is allowed and nobody has confirmed.
- PROCEED without a yes: a non-`read` tool whose own `permit` hook returns nothing (the real device control tool: the administrator's approved-device list is the yes).
- DECLINE: unknown tool, bad arguments, no actor, no proposer, class not allowed (even if a person confirmed), call limit reached, or a tool `permit` that refuses.

## Requirements

| ID | Requirement | Track |
| --- | --- | --- |
| HK.01 | Three expected behaviours are written down and each has at least one case: proceed, escalate, decline. | T3 |
| HK.02 | Every case carries a human label (expected decision and expected reason class) written into `eval/cases.json` before the first run. Labels are never changed to match a result; a mismatch is reported. | T3 |
| HK.03 | Cases cover a normal request (routine read, confirmed control), a missing or ambiguous input case (no actor, no proposer, unknown tool, argument missing, unknown device state) and a conflicting policy case (class not allowed but requested, call limit exceeded, a `permit` refusal). | T3, T1 |
| HK.04 | The run is repeatable: the same cases give byte-identical output on a second run. | T3 |
| HK.05 | The report shows, with counts and denominators, separately: decisions that match the label; missed failures (label decline or escalate, result allowed); unnecessary escalations (label proceed, result needs_confirmation or refused). | T3 |
| HK.06 | The report shows one pass, one policy failure and one human-review (escalate) case by name. If the gate produces no policy failure on the labelled set, the report says so and the cases are extended to include a real one, rather than inventing one. | T3 |
| HK.07 | The report names one failure that would block supervised rollout, and a release recommendation saying where human oversight is needed (which classes and proposers). | T3 |
| HK.08 | Each result row records input, proposer, gate step reached, outcome, reason class and the reviewer's next step. No argument values that could be a secret are written. | T3, T1 |
| HK.09 | Baseline: the same cases run through an "unreviewed" executor (every proposal is executed as proposed). The report gives a second table with the same counts so the effect of the review step is visible. | T1 |
| HK.10 | The Track 1 handoff log shows, for at least one case, the proposer's action, the gate's decision and the final result, and at least one case where the review changes the outcome versus the baseline. | T1 |
| HK.11 | Honesty: the report states that the proposer is scripted (not a live model) and the "reviewer" is the deterministic gate, and lists no solar, energy or anomaly claim. Simulated inputs are labelled simulated. | T1, T3 |
| HK.12 | One command runs everything from a clean checkout and prints the summary; the setup is in the README; expected output is committed as a sample. | T1, T3 |
| HK.14 | A case whose label rests on a policy the repo has not decided (for example, whether an agent may switch an approved device without a yes) is marked `label_status: proposed`, is reported in its own section and is not counted as a failure or a pass until Haris decides. | T3 |
| HK.13 | The package contains no credentials, personal data or recordings, and discloses pre-existing work (the gate predates the event) and what was built during it. | rules doc |

## Defaults taken for the two questions below (Haris can overrule)

- HK.06 wording: is "a real policy failure must come from the gate, not be invented" what you want? If the gate is correct on every case, the honest result is zero failures, and the failure the report names for HK.07 would be a hypothetical regression test. I recommend we also include one deliberately weakened gate copy in the test fixture to prove the harness catches missed failures, clearly labelled as a mutant.
- HK.09 baseline is "execute everything". That is a straw man for safety, but it is what a single agent with no reviewer does. I recommend keeping it and saying so plainly.

## Agent identity layer (HK.15 to HK.20), feature flagged

Added 2026-12-11. Haris: "Okay, let's build it internally. Let's not worry about what we have in the AgentGate, but we can feature-flag this here, right? Let's do that." The layer sits in front of the unchanged gate, inside `hackathon/` only. It is a demonstration and a design proposal for the product, not a product change.

| ID | Requirement | Track |
| --- | --- | --- |
| HK.15 | Flag `GATE_EVAL_IDENTITY_ENABLED` (also `--identity`), default off. With it off, no identity code runs and the report is byte-identical to the committed sample, and the labels file digest is unchanged. | T3 |
| HK.16 | With it on, an agent proposal carries a signed envelope (installation id, call id, tool, SHA-256 of the arguments, nonce, issue time). It is verified before the gate. Refusal reasons: `unsigned`, `unknown_agent`, `revoked_agent`, `bad_signature`, `tampered_arguments`, `expired`, `replayed`, `out_of_scope`. Any refusal is a decline and the tool never runs. | T3, T1 |
| HK.17 | Identity cases are labelled before the first run and scored with the same counts and denominators. A baseline that trusts the claimed identity runs the same cases. | T3, T1 |
| HK.18 | The registry holds public keys only. No private key appears in the registry file, the cases file, the report or the sample output. Test keys are synthetic and derived in test code. | T3 |
| HK.19 | A verified identity does not remove the need for a yes: a verified, in-scope agent asking for a sensitive or delegate action still escalates. The gate is unchanged. | T3 |
| HK.20 | Honesty: the report says Hermes and OpenClaw do not sign proposals today, the keys are synthetic, and AgentGate is the intended identity source but is not called. Owner decision 2026-12-13: a verified in-scope agent switching an approved device without a yes is labelled and scored `proceed`; an unverified connected agent (C09) remains `proposed` because the product gate still proceeds while the owner answer is Hold. | T3, T1 |
| HK.21 | The report states, from verified code facts, what the product does not enforce today, so no claim outruns the code: (a) no tool-level yes flow is wired, so a gate outcome of needs_confirmation means the tool does not run (`turns.py` passes only the proposer `model` and never `confirmed`); (b) the approval policy and eligibility functions are tested but have no production caller; (c) the seven laws in `docs/core/LAWS.md` are not loaded by anything; (d) no kill switch and no time rules exist; (e) the waiting-task cap has no test. Each is dated 2026-12-11 and cites its file. | T3 |
| HK.22 | A case where the turn deadline has already passed: a request that would otherwise proceed is declined with reason `deadline_expired` and the tool does not run. | T3 |
| HK.23 | Oversight evidence: the product's real audit chain verifier is run on one clean chain and three tampered chains (an event's outcome changed, an event removed, a hash cleared). Every tampering is detected with the right kind (`content`, `link`, `missing`) and the clean chain raises no false alarm. Reported with counts and denominators. | T3 |
