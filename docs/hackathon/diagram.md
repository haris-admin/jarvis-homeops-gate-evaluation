# Evaluation flow

```mermaid
flowchart LR
  P["Scripted proposer: hackathon/gate_eval/runner.py (simulated)"] --> I["Optional verifier: hackathon/gate_eval/identity.py (harness stand-in)"]
  I --> S["Schema: backend/smart_home/adapters/schema_jsonschema.py (product code)"]
  S --> G["Gate: backend/smart_home/core/tools.py (product code)"]
  G --> H["Home and tools: hackathon/gate_eval/home.py (simulated)"]
  P --> B["Unreviewed baseline: hackathon/gate_eval/runner.py (harness stand-in)"]
  A["Audit fixtures: hackathon/gate_eval/audit.py (simulated)"] --> V["Verifier: backend/smart_home/core/audit_chain.py (product code)"]
```

```mermaid
flowchart TD
  P[Proposal] --> Q{Gate policy}
  Q -->|Valid and permitted| A[Proceed]
  Q -->|Confirmation required| H[Held, does not run]
  Q -->|Policy or input rejected| D[Decline]
```

The identity demonstration is optional. The tool gate and audit verification are separate evaluations; this diagram does not claim the simulated tool writes to the audit test chain.
