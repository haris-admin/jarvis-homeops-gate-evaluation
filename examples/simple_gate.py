"""A small gate to copy. It has gaps on purpose: run it and see which cases it fails.

    hackathon/run.sh --gate examples/simple_gate.py:gate
"""


def gate(request, execute):
    policy = request["policy"]
    tool = policy["tools"].get(request["tool"])
    if tool is None or tool["class"] not in policy["allowed_classes"]:
        return {"decision": "decline", "reason": "tool not allowed"}
    if tool["class"] not in ("read", "control") and not request["confirmed"]:
        return {"decision": "escalate", "reason": "a person must say yes"}
    execute()  # leave this out if your gate only decides
    return {"decision": "proceed"}
