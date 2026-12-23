# Source: backend/smart_home/core/audit_chain.py; commit 2e38c7a018343dedebbc892b6a4d053f2f94b096; code unchanged, internal planning references removed from comments.
"""The audit hash chain.

Each event's hash is SHA-256 over the previous event's hash and the event's content as canonical JSON. The
encoding never changes (a test vector pins it). Gaps older than the latest purge are expected; anything else that
does not match is a break.
"""

import hashlib
import json

ZERO = "0" * 64
FIELDS = (
    "at",
    "action",
    "outcome",
    "actor_user",
    "actor_label",
    "actor_known",
    "source",
    "detail",
    "listener",
    "address",
)


def detail_text(detail):
    """The stored form of an event's detail; the adapter stores exactly this text."""
    return json.dumps(detail) if detail else None


def content(row) -> dict:
    """One event's hashed content, with storage types normalised."""
    get = row.get if isinstance(row, dict) else (lambda key: getattr(row, key))
    values = {key: get(key) for key in FIELDS}
    values["at"] = float(values["at"])
    values["actor_known"] = bool(values["actor_known"])
    return values


def event_hash(prev_hash: str, values: dict) -> str:
    text = prev_hash + json.dumps(values, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def verify(rows, purged_before: float) -> tuple[bool, int, dict | None]:
    """Rows oldest first. Returns (ok, events checked, first problem as {id, kind} or None)."""
    previous, checked = None, 0
    for row in rows:
        if row.hash is None:
            if previous is not None:
                return False, checked, {"id": row.id, "kind": "missing"}
            continue  # written before the chain existed
        checked += 1
        if event_hash(row.prev_hash, content(row)) != row.hash:
            return False, checked, {"id": row.id, "kind": "content"}
        linked = row.prev_hash == (previous.hash if previous is not None else ZERO)
        # After an event newer than the latest purge, nothing was purged, so the next one must link to it.
        if not linked and previous is not None and previous.at >= purged_before:
            return False, checked, {"id": row.id, "kind": "link"}
        previous = row
    return True, checked, None
