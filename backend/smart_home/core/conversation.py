# Source: backend/smart_home/core/conversation.py; commit 2e38c7a018343dedebbc892b6a4d053f2f94b096; unchanged copy follows.
"""The conversation port's types (harness slice 1a, HA.01; items since 0.32.0, R32.C1). Provider-neutral.

What goes in and comes back is Open Responses items (core/open_responses.py). Harness design 2.1, amended
2026-12-06 (decision "Provider reasoning data on the conversation port"): the reply may include an adapter note
item that only the adapter named in it reads.
"""

from dataclasses import dataclass, field
from typing import Literal

from . import open_responses

FailureKind = Literal[
    "usage_limit", "unsupported_capability", "sign_in_required", "unavailable", "refused", "bad_response"
]
StopReason = Literal["end", "tool_calls", "length"]


@dataclass(frozen=True)
class ToolSpec:
    name: str
    description: str
    parameters: dict  # JSON schema


@dataclass(frozen=True)
class Limits:
    max_output_tokens: int
    reasoning_effort: str | None = None  # 005d DR.09: sent only where the provider takes it


@dataclass(frozen=True)
class Turn:
    instructions: str
    input: tuple[dict, ...]  # Open Responses items (R32.C1); an invalid item is refused here, before any call
    limits: Limits
    tools: tuple[ToolSpec, ...] = ()
    recorder: object | None = field(default=None, compare=False, repr=False)  # 013a: bound to one conversation

    def __post_init__(self):
        open_responses.validate(self.input)


@dataclass(frozen=True)
class Capabilities:
    tool_calls: bool
    streaming: bool
    system_instructions: bool
    image_input: bool
    audio_input: bool


@dataclass(frozen=True)
class Usage:
    input_tokens: int | None = None
    output_tokens: int | None = None


@dataclass(frozen=True)
class TextDelta:
    text: str


@dataclass(frozen=True)
class ToolCallProposed:
    call_id: str
    name: str
    arguments: dict


@dataclass(frozen=True)
class Completed:
    stop: StopReason
    usage: Usage
    items: tuple[dict, ...] = ()  # the reply as items, passed back unchanged next turn (R32.C3)


@dataclass(frozen=True)
class Failed:
    kind: FailureKind
    provider_code: str | None
    retryable: bool


Event = TextDelta | ToolCallProposed | Completed | Failed
