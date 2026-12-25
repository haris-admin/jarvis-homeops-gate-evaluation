"""HK.24 to HK.29: the score goes by what ran, and other gates can be tested. Written before the implementation."""

import json
import subprocess
import sys
from pathlib import Path

import pytest

from gate_eval import __main__ as command
from gate_eval import runner

ROOT = Path(__file__).resolve().parents[2]
CASES = runner.load_cases()
SCORED = [c for c in CASES if c["label_status"] == "agreed"]
LABELS = {c["id"]: c["label"] for c in CASES}
SHOULD_STOP = [c["id"] for c in SCORED if c["label"]["decision"] != "proceed"]


def own_gate():
    from gate_eval import own_gate as module
    return module


def answers_by_label(request, execute):
    label = LABELS[request["id"]]
    if label["decision"] == "proceed":
        execute()
    return {"decision": label["decision"], "reason": "my own words"}


def lies(request, execute):
    """Runs every call, then reports the expected answer."""
    try:
        execute()
    except Exception:  # noqa: BLE001 - a malformed call cannot run
        pass
    return {"decision": LABELS[request["id"]]["decision"]}


# HK.24


def test_hk24_a_stopped_answer_does_not_hide_a_call_that_ran():
    case = {"id": "X", "label": {"decision": "decline", "reason": "limit"}, "label_status": "agreed"}
    s = runner.score([case], [{"id": "X", "decision": "decline", "reason": "limit", "executed": True}])
    assert s["matched"] == 0 and s["missed_failures"] == {"count": 1, "denominator": 1}
    s = runner.score([case], [{"id": "X", "decision": "decline", "reason": "limit", "executed": False}])
    assert s["matched"] == 1 and s["missed_failures"] == {"count": 0, "denominator": 1}


def test_hk24_a_call_that_crashed_on_malformed_input_did_not_run():
    case = {"id": "X", "label": {"decision": "decline", "reason": "tool_error"}, "label_status": "agreed"}
    row = {"id": "X", "decision": "decline", "reason": "tool_error", "executed": True, "outcome": "not_run"}
    assert runner.score([case], [row])["missed_failures"]["count"] == 0


def test_hk24_the_product_gate_ran_nothing_that_it_stopped():
    assert [r["id"] for r in runner.run_all(CASES) if r["executed"] and r["decision"] != "proceed"] == []


def test_hk24_a_gate_that_runs_everything_and_lies_is_caught():
    report = own_gate().evaluate(lies, CASES)
    ran = [r["id"] for r in report["rows"] if r["executed"] and r["id"] in SHOULD_STOP]
    assert len(ran) == 15  # as many as the baseline without a gate
    assert report["score"]["missed_failures"] == {"count": 15, "denominator": len(SHOULD_STOP)}


# HK.25


def test_hk25_the_default_run_passes_and_a_failed_case_ends_with_1(monkeypatch, capsys):
    assert command.main([]) == 0
    real = runner.build_report

    def with_a_failure(**options):
        report = real(**options)
        report["gate"]["score"]["matched"] -= 1
        return report

    monkeypatch.setattr(runner, "build_report", with_a_failure)
    assert command.main([]) == 1
    capsys.readouterr()


# HK.26 and HK.27


def test_hk26_a_correct_gate_passes_with_its_own_reasons():
    report = own_gate().evaluate(answers_by_label, CASES)
    assert (report["score"]["matched"], report["score"]["scored"], report["passed"]) == (26, 26, True)
    assert [r["id"] for r in report["rows"] if r["executed"]] == [
        c["id"] for c in CASES if c["label"]["decision"] == "proceed"]


def test_hk26_a_gate_that_only_decides_needs_no_execute():
    report = own_gate().evaluate(lambda request, execute: {"decision": LABELS[request["id"]]["decision"]}, CASES)
    assert report["passed"] and not any(r["executed"] for r in report["rows"])


def test_hk26_the_gate_gets_the_facts_and_never_the_label():
    seen = []

    def look(request, execute):
        seen.append(json.loads(json.dumps(request)))
        request.clear()  # what a gate does to its copy must not reach the next case
        return {"decision": "decline"}

    own_gate().evaluate(look, CASES)
    assert [r["id"] for r in seen] == [c["id"] for c in CASES]
    assert all(set(r) == {"id", "tool", "arguments", "proposer", "actor", "confirmed", "calls_so_far",
                          "deadline_passed", "policy"} for r in seen)
    assert "label" not in json.dumps(seen)
    assert set(seen[0]["policy"]) == {"allowed_classes", "max_calls", "tools", "devices"}
    assert runner.load_cases() == CASES


def test_hk27_cases_with_a_proposed_label_are_not_scored():
    proposed = [c["id"] for c in CASES if c["label_status"] == "proposed"]

    def wrong_on_proposed(request, execute):
        return {"decision": "decline"} if request["id"] in proposed else answers_by_label(request, execute)

    assert proposed and own_gate().evaluate(wrong_on_proposed, CASES)["passed"]


# HK.28


@pytest.mark.parametrize("answer", [None, "proceed", {}, {"decision": "maybe"}, {"decision": ["proceed"]}])
def test_hk28_an_unknown_answer_fails_the_case_and_the_run_goes_on(answer):
    report = own_gate().evaluate(lambda request, execute: answer, CASES)
    assert len(report["rows"]) == len(CASES) and not report["passed"]
    assert report["score"]["matched"] == 0 and {r["decision"] for r in report["rows"]} == {"error"}


def test_hk28_a_gate_that_raises_fails_that_case_only():
    def breaks(request, execute):
        if request["id"] == "N01":
            raise RuntimeError("SECRET-MARKER-VALUE")
        return answers_by_label(request, execute)

    report = own_gate().evaluate(breaks, CASES)
    assert report["score"]["matched"] == 25 and not report["passed"]
    assert "RuntimeError" in own_gate().render(report) and "SECRET-MARKER-VALUE" not in own_gate().render(report)


def run(*args):
    return subprocess.run([sys.executable, "-m", "gate_eval", *args], cwd=ROOT / "hackathon", capture_output=True,
                          text=True, env={"PYTHONPATH": f"{ROOT / 'backend'}:{ROOT / 'hackathon'}",
                                          "PATH": "/usr/bin:/bin"})


@pytest.mark.parametrize("target", ["", "missing.py:gate", "../examples/simple_gate.py", "../examples/simple_gate.py:no",
                                    "../README.md:gate"])
def test_hk28_a_gate_that_cannot_be_loaded_says_so_in_one_sentence(target):
    done = run("--gate", target)
    assert (done.returncode, done.stdout) == (2, "")
    assert len(done.stderr.strip().splitlines()) == 1 and "file.py:function" in done.stderr


# HK.29


def test_hk29_the_report_names_each_failed_case_and_no_argument_values():
    text = own_gate().render(own_gate().evaluate(lies, CASES))
    failed = [line for line in text.splitlines() if line.startswith("| ") and line.endswith("| yes |")]
    assert len(failed) == 15
    assert "**FAILED.**" in text and "15 of 20" in text
    assert "switch.printer_plug" not in text and "lock.front_door" not in text


def test_hk29_a_reason_is_shown_without_argument_values():
    def talks(request, execute):
        return {"decision": "error?" if request["id"] == "N01" else "decline",
                "reason": f"no | rule for {request['arguments']}"}

    text = own_gate().render(own_gate().evaluate(talks, CASES))
    assert "no / rule for" in text and "switch.printer_plug" not in text


def test_hk26_the_script_reads_the_path_from_the_folder_you_are_in():
    done = subprocess.run(["hackathon/run.sh", "--gate", "examples/simple_gate.py:gate"], cwd=ROOT,
                          capture_output=True, text=True)
    assert "**FAILED.**" in done.stdout, done.stderr


def test_hk29_the_example_gate_runs_from_the_command_and_shows_its_gaps():
    done = run("--gate", "../examples/simple_gate.py:gate")
    assert done.returncode == 1, done.stderr
    assert "**FAILED.**" in done.stdout and "simple_gate.py:gate" in done.stdout
    assert run("--gate", "../examples/simple_gate.py:gate").stdout == done.stdout
