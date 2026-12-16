# Source: backend/smart_home/adapters/schema_jsonschema.py; commit 2e38c7a018343dedebbc892b6a4d053f2f94b096; unchanged copy follows.
"""HD.A2: the SchemaValidator port on the jsonschema library (decision "Slice 2: schema validation behind a port").

Returns the names of the fields that do not fit, as dotted paths; never a value, so the answer is safe to show to a
model and to log.
"""

from jsonschema import Draft202012Validator


class JsonSchemaValidator:
    def problems(self, schema: dict, instance: object) -> list[str]:
        if not isinstance(instance, dict):
            return ["(arguments)"]
        found: set[str] = set()
        for error in Draft202012Validator(schema).iter_errors(instance):
            base = ".".join(str(part) for part in error.absolute_path)
            here = error.instance if isinstance(error.instance, dict) else {}
            if error.validator == "required":
                names = [n for n in error.validator_value if n not in here]
            elif error.validator == "additionalProperties":
                allowed = error.schema.get("properties", {})
                names = [k for k in here if k not in allowed]
            else:
                names = [""]
            for name in names:
                found.add(".".join(part for part in (base, name) if part) or "(arguments)")
        return sorted(found)
