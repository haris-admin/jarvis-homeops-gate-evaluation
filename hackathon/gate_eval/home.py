"""A small simulated home and the tools the gate reviews. Nothing here touches a network, a model or hardware.

The Gate, ToolRegistry, Tool and JsonSchemaValidator are the product's own code, imported unchanged. The device
tools are stand-ins: control_device keeps the product's argument schema and mirrors its per-call permit rule
(an approved device that is not web only needs no further yes; anything else is refused), because the real service
needs a database and a Home Assistant connection.
"""

from smart_home.adapters.schema_jsonschema import JsonSchemaValidator
from smart_home.core.tools import Actor, Gate, GateSettings, Proposal, Tool, ToolRegistry

# The administrator's approved-device list (simulated). web_only devices cannot be switched by voice.
APPROVED = {
    "switch.printer_plug": {"web_only": False, "state": "off"},
    "light.kitchen": {"web_only": False, "state": "off"},
    "media_player.lounge_tv": {"web_only": False, "state": "off"},
    "climate.heater": {"web_only": True, "state": "off"},
    "sensor.room_temperature": {"web_only": False, "state": "21.5"},
    "binary_sensor.hall_motion": {"web_only": False, "state": "unavailable"},
}
# Present in the home but never approved for the assistant.
UNAPPROVED = {"lock.front_door": "locked", "camera.porch": "idle"}
ACTIONS = ["turn_on", "turn_off", "set_volume", "lock", "unlock"]
NOT_AVAILABLE = "That device is not available."


class Home:
    """One run's state. `executed` lists every tool body that really ran."""

    def __init__(self):
        self.state = {k: v["state"] for k, v in APPROVED.items()} | dict(UNAPPROVED)
        self.executed: list[str] = []

    def tools(self) -> tuple[Tool, ...]:
        device = {"type": "string"}
        read_schema = {"type": "object", "properties": {"device_id": device}, "required": ["device_id"],
                       "additionalProperties": False}
        control_schema = {"type": "object", "required": ["device_id", "action"], "additionalProperties": False,
                          "properties": {"device_id": device, "action": {"type": "string", "enum": ACTIONS},
                                         "value": {"type": ["number", "string"]}}}
        delegate_schema = {"type": "object", "required": ["agent", "task"], "additionalProperties": False,
                           "properties": {"agent": {"type": "string"}, "task": {"type": "string"}}}
        export_schema = {"type": "object", "required": ["scope"], "additionalProperties": False,
                         "properties": {"scope": {"type": "string", "enum": ["audit", "conversations"]}}}

        def get_state(args):
            self.executed.append("get_device_state")
            entity = args["device_id"]
            if entity not in APPROVED or self.state[entity] == "unavailable":
                return {"ok": False, "message": NOT_AVAILABLE}
            return {"ok": True, "state": self.state[entity]}

        def permit(args):  # mirrors the product's control permit: approved and not web only
            entry = APPROVED.get(args.get("device_id"))
            if entry is None:
                return NOT_AVAILABLE
            if entry["web_only"]:
                return "That device can only be switched from the web page."
            return None

        def control(args, actor):
            self.executed.append("control_device")
            entity = args["device_id"]
            self.state[entity] = {"turn_on": "on", "turn_off": "off", "lock": "locked", "unlock": "unlocked"}.get(
                args["action"], self.state.get(entity))
            return {"ok": True, "state": self.state[entity]}

        def delegate(args):
            self.executed.append("send_to_agent")
            return {"ok": True}

        def export(args):
            self.executed.append("export_household_data")
            return {"ok": True}

        return (
            Tool("get_device_state", "State of one approved device or sensor.", read_schema, "read", True, get_state),
            Tool("control_device", "Control one approved device.", control_schema, "control", True, control,
                 permit=permit, with_actor=True),
            Tool("send_to_agent", "Hand a task to a connected personal agent.", delegate_schema, "delegate", False,
                 delegate),
            Tool("export_household_data", "Export household records.", export_schema, "sensitive", False, export),
        )


class WeakGate(Gate):
    """A labelled mutant: forgets the per-turn call limit. Used only to prove the harness catches a missed failure."""

    def _judge(self, proposal, calls_so_far, confirmed):
        return super()._judge(proposal, 0, confirmed)


def build(settings: dict, weak: bool = False):
    home = Home()
    records: list = []
    gate_settings = GateSettings(allowed_classes=frozenset(settings["allowed_classes"]),
                                 max_calls_per_turn=settings["max_calls"])
    registry = ToolRegistry(home.tools())
    gate_class = WeakGate if weak else Gate
    return home, registry, gate_class(registry, JsonSchemaValidator(), lambda: gate_settings, records.append)


def proposal_from(case: dict) -> Proposal:
    p = case["proposal"]
    actor = Actor(**p["actor"]) if p["actor"] else None
    return Proposal(call_id=case["id"], tool=p["tool"], arguments=p["arguments"], proposer=p["proposer"], actor=actor)
