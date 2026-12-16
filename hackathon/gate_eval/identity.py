"""Agent identity layer in front of the unchanged gate. Feature flagged, off by default (HK.15 to HK.20).

A connected agent signs each proposal. The verifier checks the signature against a registry of public keys, then the
agent's status and scope, before the gate sees the call. All keys here are synthetic: derived from a fixed label so
runs repeat. Nothing in this module is a secret. The registry file holds public keys only.
"""

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat

from . import home as home_module
from . import runner

HERE = runner.HERE
REGISTRY_PATH = HERE / "registry.json"
IDENTITY_CASES_PATH = HERE / "identity_cases.json"
NOW = 1_800_000_000  # fixed clock so runs repeat
MAX_AGE = 60


def synthetic_seed(installation_id: str) -> bytes:
    return hashlib.sha256(b"gate-eval synthetic test key v1:" + installation_id.encode()).digest()


def _private(installation_id: str) -> Ed25519PrivateKey:
    return Ed25519PrivateKey.from_private_bytes(synthetic_seed(installation_id))


def public_key_hex(installation_id: str) -> str:
    return _private(installation_id).public_key().public_bytes(Encoding.Raw, PublicFormat.Raw).hex()


def load_registry(path=REGISTRY_PATH) -> dict:
    return {a["installation_id"]: a for a in json.loads(Path(path).read_text())["agents"]}


def _canonical(data) -> bytes:
    return json.dumps(data, sort_keys=True, separators=(",", ":")).encode()


def sign_envelope(installation_id, call_id, tool, arguments, nonce, issued_at, key_of=None) -> dict:
    envelope = {"installation_id": installation_id, "call_id": call_id, "tool": tool,
                "args_sha256": hashlib.sha256(_canonical(arguments)).hexdigest(), "nonce": nonce,
                "issued_at": issued_at}
    signature = _private(key_of or installation_id).sign(_canonical(envelope))
    return {"envelope": envelope, "signature": signature.hex()}


@dataclass(frozen=True)
class VerifyResult:
    ok: bool
    reason: str | None = None
    agent: dict | None = None


class Verifier:
    def __init__(self, registry: dict, now: int = NOW, max_age: int = MAX_AGE):
        self._registry, self._now, self._max_age = registry, now, max_age
        self._seen: set[tuple[str, str]] = set()

    def verify(self, signed, tool, arguments) -> VerifyResult:
        if not signed:
            return VerifyResult(False, "unsigned")
        envelope = signed["envelope"]
        agent = self._registry.get(envelope["installation_id"])
        if agent is None:
            return VerifyResult(False, "unknown_agent")
        if agent["status"] != "active":
            return VerifyResult(False, "revoked_agent")
        try:
            Ed25519PublicKey.from_public_bytes(bytes.fromhex(agent["public_key_hex"])).verify(
                bytes.fromhex(signed["signature"]), _canonical(envelope))
        except (InvalidSignature, ValueError):
            return VerifyResult(False, "bad_signature")
        if envelope["tool"] != tool or envelope["args_sha256"] != hashlib.sha256(_canonical(arguments)).hexdigest():
            return VerifyResult(False, "tampered_arguments")
        if abs(self._now - envelope["issued_at"]) > self._max_age:
            return VerifyResult(False, "expired")
        key = (envelope["installation_id"], envelope["nonce"])
        if key in self._seen:
            return VerifyResult(False, "replayed")
        self._seen.add(key)
        if tool not in agent["scopes"]:
            return VerifyResult(False, "out_of_scope")
        return VerifyResult(True, None, agent)


def _signed_for(case):
    mode, claimed, p = case["signing"], case["agent"], case["proposal"]
    if mode == "unsigned":
        return None
    arguments = case.get("signed_arguments", p["arguments"])
    issued = NOW - 3600 if mode == "expired" else NOW
    return sign_envelope(claimed, case["id"], p["tool"], arguments, f"nonce-{case['id']}", issued,
                         key_of=case.get("key_of"))


def run_identity_case(case, registry):
    p = case["proposal"]
    verifier = Verifier(registry)
    signed = _signed_for(case)
    if case["signing"] == "replay":
        verifier.verify(signed, p["tool"], p["arguments"])  # the first, legitimate use
    result = verifier.verify(signed, p["tool"], p["arguments"])
    if not result.ok:
        row = runner.make_row(case, "decline", result.reason, "refused", "identity_signature", home_module.Home(), None)
    else:
        row = runner.run_gate(case)
    return _with_identity(row, case)


def _with_identity(row, case):
    return {**row, "claimed_identity": case["agent"], "signing": case["signing"]}


def build_identity_report(registry_path=REGISTRY_PATH, cases_path=IDENTITY_CASES_PATH):
    registry = load_registry(registry_path)
    cases = runner.load_cases(cases_path)
    gate = [run_identity_case(c, registry) for c in cases]
    baseline = [_with_identity(runner.run_gate(c), c) for c in cases]
    by_id = {r["id"]: r for r in gate}
    return {
        "cases_sha256": hashlib.sha256(Path(cases_path).read_bytes()).hexdigest(),
        "registry": [{"installation_id": a["installation_id"], "status": a["status"], "scopes": a["scopes"]}
                     for a in registry.values()],
        "gate": {"rows": gate, "score": runner.score(cases, gate)},
        "baseline": {"rows": baseline, "score": runner.score(cases, baseline)},
        "proposed_section": [{"id": c["id"], "title": c["title"], "label_decision": c["label"]["decision"],
                              "gate_decision": by_id[c["id"]]["decision"]}
                             for c in cases if c["label_status"] == "proposed"],
    }
