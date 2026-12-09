"""Minimal JSON-Schema-subset validator (stdlib-only, ADR-001 §4).

Supported keywords: $schema, $id, title, description, type, required,
properties, additionalProperties, items, enum, const, minimum, maximum,
minLength, maxLength, pattern, $ref (local #/$defs/...), $defs.

Third-party `jsonschema` is used only as a dev cross-check (CI), never runtime.
"""

from __future__ import annotations

import re
from typing import Any


class ValidationError(Exception):
    def __init__(self, path: str, message: str):
        super().__init__(f"{path}: {message}" if path else message)
        self.path = path


def _resolve_ref(schema: dict, ref: str) -> dict:
    if not ref.startswith("#/"):
        raise ValidationError("", f"unsupported non-local $ref: {ref}")
    node: Any = schema
    for part in ref[2:].split("/"):
        if not isinstance(node, dict) or part not in node:
            raise ValidationError("", f"unresolvable $ref: {ref}")
        node = node[part]
    return node


def _check_type(value: Any, tname: str) -> bool:
    if tname == "object":
        return isinstance(value, dict)
    if tname == "array":
        return isinstance(value, list)
    if tname == "string":
        return isinstance(value, str)
    if tname == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if tname == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    if tname == "boolean":
        return isinstance(value, bool)
    if tname == "null":
        return value is None
    raise ValidationError("", f"unsupported type keyword: {tname}")


def _validate(value: Any, schema: dict, root: dict, path: str) -> None:
    if "$ref" in schema:
        _validate(value, _resolve_ref(root, schema["$​ref"] if False else schema["$ref"]), root, path)
        return
    tname = schema.get("type")
    if tname is not None:
        types = tname if isinstance(tname, list) else [tname]
        if not any(_check_type(value, t) for t in types):
            raise ValidationError(path, f"expected type {tname}, got {type(value).__name__}")
    if "const" in schema and value != schema["const"]:
        raise ValidationError(path, f"expected const {schema['const']!r}, got {value!r}")
    if "enum" in schema and value not in schema["enum"]:
        raise ValidationError(path, f"value {value!r} not in enum {schema['enum']}")
    if isinstance(value, str):
        if "minLength" in schema and len(value) < schema["minLength"]:
            raise ValidationError(path, f"shorter than minLength {schema['minLength']}")
        if "maxLength" in schema and len(value) > schema["maxLength"]:
            raise ValidationError(path, f"longer than maxLength {schema['maxLength']}")
        if "pattern" in schema and not re.search(schema["pattern"], value):
            raise ValidationError(path, f"does not match pattern {schema['pattern']}")
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        if "minimum" in schema and value < schema["minimum"]:
            raise ValidationError(path, f"below minimum {schema['minimum']}")
        if "maximum" in schema and value > schema["maximum"]:
            raise ValidationError(path, f"above maximum {schema['maximum']}")
    if isinstance(value, dict):
        for req in schema.get("required", []):
            if req not in value:
                raise ValidationError(path, f"missing required property {req!r}")
        props = schema.get("properties", {})
        additional = schema.get("additionalProperties", True)
        for key, sub in props.items():
            if key in value:
                _validate(value[key], sub, root, f"{path}/{key}")
        extra = set(value) - set(props)
        if additional is False and extra:
            raise ValidationError(path, f"unexpected properties: {sorted(extra)}")
        if isinstance(additional, dict):
            for key in extra:
                _validate(value[key], additional, root, f"{path}/{key}")
    if isinstance(value, list):
        if "minItems" in schema and len(value) < schema["minItems"]:
            raise ValidationError(path, f"fewer than minItems {schema['minItems']}")
        if "maxItems" in schema and len(value) > schema["maxItems"]:
            raise ValidationError(path, f"more than maxItems {schema['maxItems']}")
        item_schema = schema.get("items")
        if item_schema is not None:
            for i, item in enumerate(value):
                _validate(item, item_schema, root, f"{path}/{i}")


def validate_doc(doc: Any, schema_name: str | None = None, schema: dict | None = None) -> None:
    """Validate `doc` against a named bundled contract or an explicit schema."""
    if schema is None:
        from delegate.contracts import load_schema

        schema = load_schema(schema_name)  # type: ignore[arg-type]
    _validate(doc, schema, schema, "")
