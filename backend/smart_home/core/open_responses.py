# Source: backend/smart_home/core/open_responses.py; commit 2e38c7a018343dedebbc892b6a4d053f2f94b096; unchanged copy follows.
"""Open Responses items as the conversation port's own format (release 0.32.0, R32.C1 to R32.C4).

Specification version 2026-04-24 (openresponses.org); decisions "Standards decisions for the store and the harness"
question 1 and "Closeout decisions" question 6. A conversation is a list of items:

- `message`: user content is `input_text`, assistant content is `output_text`;
- `function_call`: `call_id`, `name`, `arguments` as a JSON string;
- `function_call_output`: `call_id`, `output`;
- provider-specific items carry a prefixed type. The sealed adapter note, which only the adapter that wrote it
  reads (decision "Provider reasoning data on the conversation port"), is `smart_homes:adapter_note`. Items of
  other vendors (for example `openai:web_search_call`) are kept as received and skipped when an adapter reads.

The adapters read items through `read`, which gives the small views below (one per speaker turn); they are not
the port's types, only a convenient reading of the items. Nothing here imports an adapter.
"""

import json
from dataclasses import dataclass, field
from typing import Any

NOTE = "smart_homes:adapter_note"


class InvalidItem(ValueError):
    """An item that is not valid Open Responses (or a prefixed vendor item). The message names the item."""


class NoteItem(dict):
    """The adapter note item. Its repr hides the data, so the note never reaches a log line by accident."""

    def __repr__(self) -> str:
        return f"<adapter note of {self.get('adapter')}>"


def user_message(text) -> dict:
    return {"type": "message", "role": "user", "content": [{"type": "input_text", "text": text}]}


def assistant_message(text) -> dict:
    return {"type": "message", "role": "assistant", "content": [{"type": "output_text", "text": text}]}


def function_call(call_id, name, arguments) -> dict:
    return {"type": "function_call", "call_id": call_id, "name": name, "arguments": json.dumps(arguments)}


def function_call_output(call_id, output) -> dict:
    return {"type": "function_call_output", "call_id": call_id, "output": output}


def adapter_note(adapter, data) -> dict:
    return NoteItem(type=NOTE, adapter=adapter, data=data)


def reply_items(text, calls, note) -> tuple:
    """R32.C3: an adapter's reply as items: the assistant message (if any), each call, then the note (if any)."""
    items = [assistant_message(text)] if text else []
    items += [function_call(call_id, name, arguments) for call_id, name, arguments in calls]
    if note is not None:
        items.append(note)
    return tuple(items)


def _check(item) -> None:
    if not isinstance(item, dict):
        raise InvalidItem("an item must be an object")
    kind = item.get("type")
    if not isinstance(kind, str) or not kind:
        raise InvalidItem("an item needs a type")
    if kind == "message":
        role, content = item.get("role"), item.get("content")
        if role not in ("user", "assistant"):
            raise InvalidItem("a message role must be user or assistant")
        if not isinstance(content, list):
            raise InvalidItem("a message needs a list of content parts")
        want = "input_text" if role == "user" else "output_text"
        for part in content:
            if not isinstance(part, dict) or part.get("type") != want:
                raise InvalidItem(f"{'an' if role == 'assistant' else 'a'} {role} message holds {want} parts")
            if not isinstance(part.get("text"), str):
                raise InvalidItem("a text part needs text")
    elif kind == "function_call":
        if not all(isinstance(item.get(k), str) and item.get(k) for k in ("call_id", "name")):
            raise InvalidItem("function_call needs call_id and name")
        try:
            ok = isinstance(item.get("arguments"), str) and isinstance(json.loads(item["arguments"]), dict)
        except ValueError:
            ok = False
        if not ok:
            raise InvalidItem("function_call arguments must be a JSON string")
    elif kind == "function_call_output":
        if not (isinstance(item.get("call_id"), str) and item.get("call_id") and isinstance(item.get("output"), str)):
            raise InvalidItem("function_call_output needs call_id and output")
    elif kind == NOTE:
        if not (isinstance(item.get("adapter"), str) and item.get("adapter") and "data" in item):
            raise InvalidItem("an adapter note needs the adapter's name and data")
    elif ":" not in kind:
        raise InvalidItem(f"unknown item type {kind}: other vendors' items must have a prefixed type")


def validate(items) -> None:
    """R32.C1: every item must be valid before any call is made; the message says which one (counted from 1)."""
    for number, item in enumerate(items, start=1):
        try:
            _check(item)
        except InvalidItem as error:
            raise InvalidItem(f"item {number}: {error}") from None


# Views for the adapters: one entry per speaker turn, in order.


@dataclass(frozen=True)
class ToolCall:
    call_id: str
    name: str
    arguments: dict


@dataclass(frozen=True)
class AdapterNote:
    adapter: str
    data: Any = field(repr=False)


@dataclass(frozen=True)
class UserMessage:
    text: str


@dataclass(frozen=True)
class AssistantMessage:
    text: str = ""
    tool_calls: tuple[ToolCall, ...] = ()
    note: AdapterNote | None = None


@dataclass(frozen=True)
class ToolResult:
    call_id: str
    name: str
    content: str


def _text(item, kind) -> str:
    return "".join(part.get("text", "") for part in item.get("content") or [] if part.get("type") == kind)


def read(items) -> tuple:
    """Consecutive assistant-side items form one AssistantMessage; items of other vendors are skipped."""
    views, group = [], None
    names = {}  # call_id to tool name, so a tool result keeps its name

    def close():
        nonlocal group
        if group is not None:
            views.append(AssistantMessage(group["text"], tuple(group["calls"]), group["note"]))
            group = None

    def assistant():
        nonlocal group
        if group is None:
            group = {"text": "", "calls": [], "note": None}
        return group

    for item in items:
        kind = item.get("type")
        if kind == "message" and item.get("role") == "user":
            close()
            views.append(UserMessage(_text(item, "input_text")))
        elif kind == "message" and item.get("role") == "assistant":
            if group is not None and (group["calls"] or group["note"] is not None):
                close()
            assistant()["text"] += _text(item, "output_text")
        elif kind == "function_call":
            if group is not None and group["note"] is not None:
                close()
            names[item["call_id"]] = item["name"]
            assistant()["calls"].append(ToolCall(item["call_id"], item["name"], json.loads(item["arguments"])))
        elif kind == NOTE:
            assistant()["note"] = AdapterNote(item["adapter"], item["data"])
        elif kind == "function_call_output":
            close()
            views.append(ToolResult(item["call_id"], names.get(item["call_id"], ""), item["output"]))
    close()
    return tuple(views)
