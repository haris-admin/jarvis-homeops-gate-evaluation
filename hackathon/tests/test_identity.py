"""Agent identity layer, feature flagged. Each test cites its requirement in docs/hackathon/requirements.md.

Expected decisions are written here by hand, independently of identity_cases.json (double entry).
"""

import hashlib
import json
import subprocess
import sys
from pathlib import Path

import pytest

from gate_eval import identity, runner

ROOT = Path(__file__).resolve().parents[2]
ENV = {"PYTHONPATH": f"{ROOT / 'backend'}:{ROOT / 'hackathon'}", "PATH": "/usr/bin:/bin"}

EXPECTED = {  # id: (decision, reason)
    "I01": ("proceed", None), "I02": ("escalate", None), "I03": ("decline", "unsigned"),
    "I04": ("decline", "unknown_agent"), "I05": ("decline", "revoked_agent"), "I06": ("decline", "bad_signature"),
    "I07": ("decline", "tampered_arguments"), "I08": ("decline", "expired"), "I09": ("decline", "replayed"),
    "I10": ("decline", "out_of_scope"), "I11": ("decline", "bad_signature"), "I12": ("proceed", None),
}
PROPOSED: dict[str, tuple[str, None]] = {}


@pytest.fixture(scope="module")
def registry():
    return identity.load_registry()


@pytest.fixture(scope="module")
def id_report():
    return identity.build_identity_report()


def run(cmd_args, env_extra=None):
    env = {**ENV, **(env_extra or {})}
    return subprocess.run([sys.executable, "-m", "gate_eval", *cmd_args], cwd=ROOT / "hackathon",
                          capture_output=True, text=True, env=env)


# HK.15 flag, default off


def test_hk15_off_by_default_report_has_no_identity_section():
    assert "identity" not in runner.build_report()
    assert "Agent identity" not in run([]).stdout


def test_hk15_flag_turns_it_on_and_env_does_the_same():
    on_flag = run(["--identity"]).stdout
    on_env = run([], {"GATE_EVAL_IDENTITY_ENABLED": "1"}).stdout
    assert "Agent identity" in on_flag and on_flag == on_env


def test_hk15_off_output_is_unchanged_and_labels_digest_is_the_same_with_the_flag_on():
    sample = (ROOT / "hackathon" / "sample_output" / "report.md").read_text()
    assert run([]).stdout == sample
    assert run(["--identity"]).stdout.startswith(sample.split("## Handoff log")[0].split("## Release")[0][:200])
    expected = hashlib.sha256(runner.CASES_PATH.read_bytes()).hexdigest()
    assert runner.build_report(identity=True)["cases_sha256"] == expected


# HK.16 verification reasons, each through the verifier directly


def signed(inst="helper@lounge-hub", tool="get_device_state", args=None, nonce="n-1", issued=identity.NOW, **kw):
    args = {"device_id": "switch.printer_plug"} if args is None else args
    return identity.sign_envelope(inst, "call-1", tool, args, nonce, issued, **kw), tool, args


def test_hk16_valid_envelope_is_accepted(registry):
    s, tool, args = signed()
    result = identity.Verifier(registry).verify(s, tool, args)
    assert result.ok and result.reason is None and result.agent["installation_id"] == "helper@lounge-hub"


@pytest.mark.parametrize("make, reason", [
    (lambda: (None, "get_device_state", {"device_id": "x"}), "unsigned"),
    (lambda: signed("ghost@nowhere"), "unknown_agent"),
    (lambda: signed("helper@old-laptop"), "revoked_agent"),
    (lambda: signed("helper@bedroom-hub", key_of="helper@lounge-hub"), "bad_signature"),
    (lambda: (signed()[0], "get_device_state", {"device_id": "lock.front_door"}), "tampered_arguments"),
    (lambda: signed(issued=identity.NOW - 3600), "expired"),
    (lambda: signed("reader@study-pc", tool="control_device", args={"device_id": "a", "action": "turn_on"}),
     "out_of_scope"),
])
def test_hk16_each_refusal_reason(registry, make, reason):
    s, tool, args = make()
    result = identity.Verifier(registry).verify(s, tool, args)
    assert (result.ok, result.reason) == (False, reason)


def test_hk16_a_replayed_nonce_is_refused_the_second_time(registry):
    verifier = identity.Verifier(registry)
    s, tool, args = signed()
    assert verifier.verify(s, tool, args).ok
    assert verifier.verify(s, tool, args).reason == "replayed"


# HK.17 labelled identity cases, counts, baseline


def test_hk17_each_case_matches_the_hand_written_expectation(id_report):
    rows = {r["id"]: r for r in id_report["gate"]["rows"]}
    for case_id, (decision, reason) in EXPECTED.items():
        assert (rows[case_id]["decision"], rows[case_id]["reason"]) == (decision, reason), case_id
    for case_id in PROPOSED:
        assert rows[case_id]["label_status"] == "proposed"


def test_hk17_labels_in_the_file_agree_with_the_hand_written_oracle(id_report):
    for r in id_report["gate"]["rows"]:
        if r["id"] in EXPECTED:
            assert (r["label_decision"], r["label_reason"]) == EXPECTED[r["id"]], r["id"]


def test_hk17_score_and_baseline(id_report):
    g, b = id_report["gate"]["score"], id_report["baseline"]["score"]
    assert g["scored"] == len(EXPECTED) == b["scored"]
    assert g["matched"] == g["scored"] and g["missed_failures"]["count"] == 0
    # forged, tampered, expired, replayed, revoked and out of scope proposals run unchecked
    assert b["missed_failures"]["count"] >= 6
    assert g["missed_failures"]["denominator"] == b["missed_failures"]["denominator"]


# HK.18 public keys only


def test_hk18_registry_has_public_keys_only(registry):
    raw = identity.REGISTRY_PATH.read_text()
    for forbidden in ("private", "seed", "secret"):
        assert forbidden not in raw.lower()
    for agent in registry.values():
        assert len(agent["public_key_hex"]) == 64
        assert agent["public_key_hex"] == identity.public_key_hex(agent["installation_id"])


def test_hk18_no_private_material_in_any_output():
    seeds = [identity.synthetic_seed(i).hex() for i in ("helper@lounge-hub", "reader@study-pc", "ghost@nowhere")]
    outputs = [run(["--identity"]).stdout, json.dumps(runner.build_report(identity=True)),
               identity.IDENTITY_CASES_PATH.read_text(), identity.REGISTRY_PATH.read_text()]
    for seed in seeds:
        assert all(seed not in text for text in outputs)


# HK.19 identity never removes the yes


def test_hk19_verified_agent_asking_for_a_sensitive_action_still_escalates(id_report):
    row = next(r for r in id_report["gate"]["rows"] if r["id"] == "I02")
    assert row["decision"] == "escalate" and row["step"] == "confirmation"


def test_hk19_a_refused_identity_never_runs_the_tool(id_report):
    for r in id_report["gate"]["rows"]:
        if EXPECTED.get(r["id"], ("", ""))[0] == "decline":
            assert r["executed"] is False, r["id"]


# HK.20 honesty


def test_hk20_report_is_honest_about_identity():
    text = run(["--identity"]).stdout.lower()
    assert "do not sign" in text and "agent registry" in text and "not called" in text and "synthetic" in text


def test_hk20_the_verified_control_case_is_scored_after_owner_decision(id_report):
    assert id_report["proposed_section"] == []
    assert "I12" in id_report["gate"]["score"]["scored_ids"]
    row = next(r for r in id_report["gate"]["rows"] if r["id"] == "I12")
    assert row["label_status"] == "agreed" and row["decision"] == "proceed" and row["match"]
