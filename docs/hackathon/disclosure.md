# Disclosure

## Pre-existing work

The Smart Homes product, including `backend/smart_home/core/tools.py`, `backend/smart_home/core/audit_chain.py` and `backend/smart_home/adapters/schema_jsonschema.py`, predates the event. The product remains private. See the accompanying provenance notice for copied product modules. Their code is unchanged; internal planning references were removed from their comments. When a licensed export is produced, this evaluation package uses Apache-2.0 with copyright holder Haris Habib; that does not set the private product repository's licence.

## Built during the event

The evaluation harness, simulated cases, optional identity demonstration, reports, tests and submission documents were developed during the event. The local commit history records their creation. The pre-existing product gate was not created for this event.

## AI assistance

An AI coding assistant drafted the harness, cases and labels. The owner reviewed the case labels; a second independent labeller has not run. Do not treat the labels as independently human-labelled by a second person.

## Third-party software

The evaluation uses the Python libraries `cryptography` and `jsonschema`; its tests use `pytest`. Their own licences and transitive dependencies must be reviewed before distribution. No code from other projects was copied.

## Models and datasets

No model is called at run time. Inputs and keys are synthetic. No external dataset is used.

## Credentials

No credentials or personal recordings are needed. A secret-pattern check is part of the harness tests; a clean scan is not proof that every secret has been found.
