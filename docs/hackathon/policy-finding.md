# Gate policy finding: confirmed request bypasses device permit

Status: **fixed in 0.72.0.** Retained as evidence of the investigation and of the Track 3 requirement that a real failure is named and closed.

The stated policy in `docs/hackathon/requirements.md` says a refusing tool permit must decline a request. Before 0.72.0, `backend/smart_home/core/tools.py` called the permit only when `confirmed` was false. Synthetic variants of C01, C02 and M08 set `confirmed` true while retaining their original device and policy settings. All three reached the simulated tool, although the mirrored device permit would refuse each.

The requirement-backed test `hackathon/tests/test_real_policy_failure.py` expects decline, reason `not_permitted`, and no execution. Those three cases failed for the intended assertion until the gate was corrected. The variations were investigated before their tests were added, so they are not independent pre-labelled cases and are not included in the sample's 26 scored cases.

**Fix (0.72.0):** a tool permit is always checked for non-read actions. A yes never overrides a refusing permit or a disabled action class. An allowing permit still stands in for a separate yes (device control).

Connected-agent control without a yes (C09) remains an open policy question and is reported separately, not scored.
