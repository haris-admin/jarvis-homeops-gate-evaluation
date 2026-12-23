# Source: backend/smart_home/core/tools.py; commit 2e38c7a018343dedebbc892b6a4d053f2f94b096; code unchanged, internal planning references removed from comments.
"""The tool registry and the tool gate. Provider-neutral and product-owned.

Tools are defined in the MCP shape (name, description, inputSchema, annotations); the registry, not an annotation,
sets the activity class. Nothing here names a vendor.
"""

import datetime
import re
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from typing import Literal
from zoneinfo import ZoneInfo

from .conversation import ToolSpec
from .ports import SchemaValidator

ActivityClass = Literal["read", "control", "sensitive", "delegate"]
Proposer = Literal["model", "skill", "routine", "agent"]
Outcome = Literal["allowed", "refused", "needs_confirmation", "failed"]

CLASSES: tuple[str, ...] = ("read", "control", "sensitive", "delegate")
PROPOSERS: tuple[str, ...] = ("model", "skill", "routine", "agent")
DEFAULT_MAX_CALLS = 5
MAX_CALLS_RANGE = (1, 20)
TURN_SECONDS_RANGE = (5, 120)
IDLE_MINUTES_RANGE = (1, 120)


class RegistryError(ValueError):
    """The registry cannot start."""


@dataclass(frozen=True)
class Tool:
    name: str
    description: str
    input_schema: dict
    activity_class: str
    undoable: bool
    handler: Callable[..., dict]
    annotations: dict = field(default_factory=dict)
    # A tool may carry its own per-call yes (None permits, a message refuses). Only the device control tool does:
    # every other action still needs a confirmation.
    permit: Callable[[dict], str | None] | None = None
    with_actor: bool = False  # the handler is also told who asked
    # The result is for the person, not the AI. The turn ends with it and nothing else runs.
    final: bool = False


_NAME = re.compile(r"[A-Za-z0-9_-]{1,64}")


class ToolRegistry:
    def __init__(self, tools: Sequence[Tool]) -> None:
        by_name: dict[str, Tool] = {}
        for item in tools:
            if not isinstance(item.name, str) or not _NAME.fullmatch(item.name):
                raise RegistryError(f"tool name {item.name!r} must be 1 to 64 letters, digits, underscores or hyphens")
            if item.name in by_name:
                raise RegistryError(f"tool {item.name} is registered twice")
            if not isinstance(item.input_schema, dict) or item.input_schema.get("type") != "object":
                raise RegistryError(f"tool {item.name} needs an object schema")
            if item.activity_class not in CLASSES:
                raise RegistryError(f"tool {item.name} has an unknown activity class")
            by_name[item.name] = item
        self._tools = by_name

    def get(self, name: str) -> Tool | None:
        return self._tools.get(name)

    def specs(self) -> tuple[ToolSpec, ...]:
        return tuple(ToolSpec(t.name, t.description, t.input_schema) for t in self._tools.values())

    def definitions(self) -> list[dict]:
        """The tools as MCP tool definitions. The class sets the hints; a tool's own annotation cannot."""
        out = []
        for t in self._tools.values():
            read = t.activity_class == "read"
            hints = {**t.annotations, "readOnlyHint": read, "destructiveHint": not read and not t.undoable}
            out.append(
                {"name": t.name, "description": t.description, "inputSchema": t.input_schema, "annotations": hints}
            )
        return out


@dataclass(frozen=True)
class Actor:
    person_id: int | None = None
    device_id: str | None = None
    session_id: str | None = None  # the conversation the call came from
    satellite_id: str | None = None  # the voice satellite that sent the turn


@dataclass(frozen=True)
class Proposal:
    call_id: str
    tool: str
    arguments: dict
    proposer: str | None
    actor: Actor | None


@dataclass(frozen=True)
class GateSettings:
    allowed_classes: frozenset[str] = frozenset({"read"})
    max_calls_per_turn: int = DEFAULT_MAX_CALLS

    def __post_init__(self) -> None:
        if not self.allowed_classes <= set(CLASSES):
            raise ValueError("allowed_classes holds an unknown activity class")
        low, high = MAX_CALLS_RANGE
        if not low <= self.max_calls_per_turn <= high:
            raise ValueError(f"max_calls_per_turn must be {low} to {high} calls")


@dataclass(frozen=True)
class Decision:
    outcome: str
    reason: str | None = None  # a reason class, never a value
    message: str = ""  # for the model; names fields, never echoes values
    fields: tuple[str, ...] = ()


@dataclass(frozen=True)
class AuditRecord:
    """Who proposed what and what the gate decided. No argument values, no results."""

    call_id: str
    tool: str
    proposer: str | None
    person_id: int | None
    outcome: str
    reason: str | None


@dataclass(frozen=True)
class ToolOutcome:
    decision: Decision
    result: dict | None = None


class Gate:
    """Every proposed call, whoever proposed it, passes the same steps in the same order."""

    def __init__(
        self,
        registry: ToolRegistry,
        validator: SchemaValidator,
        settings: Callable[[], GateSettings],
        emit: Callable[[AuditRecord], None],
    ) -> None:
        self._registry = registry
        self._validator = validator
        self._settings = settings
        self._emit = emit  # named emit, not audit, to keep it apart from the audit log calls

    def _judge(self, proposal: Proposal, calls_so_far: int, confirmed: bool) -> tuple[Decision, Tool | None]:
        tool = self._registry.get(proposal.tool)
        if tool is None:  # step 1: the tool exists and the arguments fit its schema
            return Decision("refused", "unknown_tool", "There is no tool with that name."), None
        bad = self._validator.problems(tool.input_schema, proposal.arguments)
        if bad:
            return Decision(
                "refused", "bad_arguments", "These arguments were not accepted: " + ", ".join(bad) + ".", tuple(bad)
            ), None
        actor = proposal.actor  # step 2: who is asking, and on whose behalf
        if actor is None or (actor.person_id is None and actor.device_id is None):
            return Decision("refused", "no_actor", "No person or device is attached to this call."), None
        if proposal.proposer not in PROPOSERS:
            return Decision("refused", "no_proposer", "The call does not say who proposed it."), None
        settings = self._settings()  # step 3: the admin's setting, read now, never the prompt
        if tool.activity_class not in settings.allowed_classes:
            return Decision("refused", "not_permitted", "This kind of action is not allowed."), None
        if calls_so_far >= settings.max_calls_per_turn:  # step 6: the per-turn limit
            return Decision(
                "refused", "limit_reached", f"At most {settings.max_calls_per_turn} tool calls are allowed in one turn."
            ), None
        if tool.activity_class != "read":  # step 4: a yes never overrides a refusal
            if tool.permit is not None:
                refusal = tool.permit(proposal.arguments)
                if refusal is not None:
                    return Decision("refused", "not_permitted", refusal), None
                # An allowing permit stands in for a separate yes (device control).
            elif not confirmed:
                return Decision("needs_confirmation", None, "A yes is needed before this runs."), tool
        return Decision("allowed"), tool

    def _record(self, proposal: Proposal, decision: Decision) -> None:
        person = proposal.actor.person_id if proposal.actor else None
        self._emit(
            AuditRecord(
                call_id=proposal.call_id,
                tool=proposal.tool[:64],
                proposer=proposal.proposer,
                person_id=person,
                outcome=decision.outcome,
                reason=decision.reason,
            )
        )

    def decide(self, proposal: Proposal, calls_so_far: int, confirmed: bool = False) -> Decision:
        decision, _ = self._judge(proposal, calls_so_far, confirmed)
        self._record(proposal, decision)  # step 5
        return decision

    def run(
        self,
        proposal: Proposal,
        calls_so_far: int,
        confirmed: bool = False,
        deadline_check: Callable[[], bool] | None = None,
    ) -> ToolOutcome:
        decision, tool = self._judge(proposal, calls_so_far, confirmed)
        result = None
        if decision.outcome == "allowed" and tool is not None:
            if deadline_check is not None and not deadline_check():
                decision = Decision("refused", "deadline_expired", "The turn time limit was reached.")
            else:
                try:
                    result = (
                        tool.handler(proposal.arguments, proposal.actor)
                        if tool.with_actor
                        else tool.handler(proposal.arguments)
                    )
                except Exception:  # noqa: BLE001 - nothing of the failure may reach the model or the audit
                    decision, result = Decision("failed", "tool_error", "The tool could not complete."), None
        self._record(proposal, decision)
        return ToolOutcome(decision, result)


_NO_ARGUMENTS = {"type": "object", "properties": {}, "additionalProperties": False}


def read_tools(clock, time_zone: Callable[[], str], devices: Callable[[], list[dict]]) -> tuple[Tool, ...]:
    """get_current_time and list_approved_devices, both class read, no arguments."""

    def current_time(_: dict) -> dict:
        reading = clock.read()
        zone = time_zone()
        moment = datetime.datetime.fromtimestamp(reading.time, ZoneInfo(zone))  # a bad zone raises: it fails visibly
        return {"iso": moment.isoformat(), "time_zone": zone, "clock_reliable": reading.reliable}

    def approved(_: dict) -> dict:
        return {"devices": list(devices())}

    return (
        Tool(
            "get_current_time",
            "The home's current date and time and the time zone it is in.",
            _NO_ARGUMENTS,
            "read",
            True,
            current_time,
        ),
        Tool(
            "list_approved_devices",
            "The devices the administrator has approved for the assistant.",
            _NO_ARGUMENTS,
            "read",
            True,
            approved,
        ),
    )
