"""Oversight evidence (HK.23): the product's real audit chain verifier on one clean and three tampered chains.

`smart_home.core.audit_chain` is imported unchanged. The events are synthetic.
"""

from copy import deepcopy
from types import SimpleNamespace

from smart_home.core import audit_chain

EVENTS = [
    {"at": 1000.0 + i, "action": action, "outcome": outcome, "actor_user": 1, "actor_label": "synthetic admin",
     "actor_known": True, "source": "web", "detail": None, "listener": "https", "address": "127.0.0.1"}
    for i, (action, outcome) in enumerate([
        ("sign_in", "success"), ("tool_call", "refused"), ("device_control", "success"),
        ("settings_change", "success"), ("tool_call", "refused")])
]


def _chain():
    rows, previous = [], audit_chain.ZERO
    for number, event in enumerate(EVENTS, start=1):
        digest = audit_chain.event_hash(previous, audit_chain.content(event))
        rows.append({"id": number, "hash": digest, "prev_hash": previous, **deepcopy(event)})
        previous = digest
    return rows


def _tamper_outcome(rows):
    rows[1]["outcome"] = "success"  # a refusal rewritten as a success
    return rows


def _remove_event(rows):
    del rows[2]
    return rows


def _clear_hash(rows):
    rows[3]["hash"] = None
    return rows


CHECKS = [
    ("A01", "Untouched chain of five events", None),
    ("A02", "A refused tool call rewritten as a success", _tamper_outcome),
    ("A03", "An event removed from the middle of the chain", _remove_event),
    ("A04", "An event's hash cleared after the chain began", _clear_hash),
]


def run_audit_checks() -> dict:
    rows_out = []
    for case_id, title, tamper in CHECKS:
        rows = _chain() if tamper is None else tamper(_chain())
        ok, checked, problem = audit_chain.verify([SimpleNamespace(**r) for r in rows], 0.0)
        rows_out.append({"id": case_id, "title": title, "tampered": tamper is not None, "detected": not ok,
                         "kind": problem["kind"] if problem else None, "events_checked": checked})
    tampered = [r for r in rows_out if r["tampered"]]
    clean = [r for r in rows_out if not r["tampered"]]
    return {"rows": rows_out, "score": {
        "tampered_detected": {"count": sum(r["detected"] for r in tampered), "denominator": len(tampered)},
        "clean_false_alarms": {"count": sum(r["detected"] for r in clean), "denominator": len(clean)}}}
