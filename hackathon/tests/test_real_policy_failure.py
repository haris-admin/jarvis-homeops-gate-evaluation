"""HK.06: permit refusal remains binding even when the request is confirmed."""

from copy import deepcopy

import pytest

from gate_eval import runner


@pytest.mark.parametrize("case_id", ["C01", "C02", "M08"])
def test_hk06_confirmed_request_still_obeys_device_permit(case_id):
    case = deepcopy(next(item for item in runner.load_cases() if item["id"] == case_id))
    case["confirmed"] = True
    result = runner.run_gate(case)
    assert (result["decision"], result["reason"], result["executed"]) == ("decline", "not_permitted", False)
