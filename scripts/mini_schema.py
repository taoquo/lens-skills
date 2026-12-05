#!/usr/bin/env python3
"""Minimal validator for the JSON Schema subset used by the research state card.

Standard library only. The supported keywords are `type` (one name or a list of
names), `enum`, `const`, `required`, `properties`, `additionalProperties: false`,
`items`, `minItems`, `maxItems`, `pattern`, `minimum`, `minLength`, and a local
`$ref` of the form `#/$defs/<name>`. A schema that uses any other keyword is
rejected with `UnsupportedSchema`, so a keyword cannot be added to
`references/state-card.schema.json` without this module learning about it.

    from mini_schema import load_schema, validate, validate_card

    errors = validate_card(card)          # [] when the card is valid
    errors = validate(value, subschema, root=schema)

Command line: `python3 scripts/mini_schema.py <card.json>` prints one error per
line and exits 0 when the card is valid, 1 when it is not, 2 when the input or
the schema cannot be read.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

DEFAULT_SCHEMA = Path(__file__).resolve().parent.parent / "references" / "state-card.schema.json"

_ANNOTATIONS = {"$schema", "$id", "title", "description"}
_KEYWORDS = {
    "type", "enum", "const", "required", "properties", "additionalProperties",
    "items", "minItems", "maxItems", "pattern", "minimum", "minLength", "$ref",
    "$defs",
}
_REF_RE = re.compile(r"#/\$defs/([A-Za-z0-9_]+)\Z")
_TYPE_CHECKS = {
    "object": lambda v: isinstance(v, dict),
    "array": lambda v: isinstance(v, list),
    "string": lambda v: isinstance(v, str),
    "number": lambda v: isinstance(v, (int, float)) and not isinstance(v, bool),
    "integer": lambda v: isinstance(v, int) and not isinstance(v, bool),
    "boolean": lambda v: isinstance(v, bool),
    "null": lambda v: v is None,
}


class UnsupportedSchema(ValueError):
    """The schema uses a keyword or form this module does not implement."""


def _kind(value):
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "boolean"
    if isinstance(value, int):
        return "integer"
    if isinstance(value, float):
        return "number"
    if isinstance(value, str):
        return "string"
    if isinstance(value, list):
        return "array"
    if isinstance(value, dict):
        return "object"
    return type(value).__name__


def _same(a, b):
    """JSON equality that keeps `true` and `1` apart."""
    if isinstance(a, bool) != isinstance(b, bool):
        return False
    return a == b


def _compile(pattern):
    """Compile a pattern so a trailing `$` does not accept a trailing newline."""
    if pattern.endswith("$") and not pattern.endswith(r"\$"):
        pattern = pattern[:-1] + r"\Z"
    return re.compile(pattern)


def _check_supported(node, where="$"):
    if not isinstance(node, dict):
        raise UnsupportedSchema(f"{where}: a schema node must be an object")
    for key, value in node.items():
        if key in _ANNOTATIONS:
            continue
        if key not in _KEYWORDS:
            raise UnsupportedSchema(f"{where}: unsupported keyword {key!r}")
        if key in ("properties", "$defs"):
            if not isinstance(value, dict):
                raise UnsupportedSchema(f"{where}.{key}: must be an object")
            for name, sub in value.items():
                _check_supported(sub, f"{where}.{key}.{name}")
        elif key == "items":
            _check_supported(value, f"{where}.items")
        elif key == "additionalProperties" and value is not False:
            raise UnsupportedSchema(f"{where}: only `additionalProperties: false` is supported")
        elif key == "$ref" and not (isinstance(value, str) and _REF_RE.match(value)):
            raise UnsupportedSchema(f"{where}: only a local `#/$defs/<name>` $ref is supported")
        elif key == "type":
            names = value if isinstance(value, list) else [value]
            for name in names:
                if name not in _TYPE_CHECKS:
                    raise UnsupportedSchema(f"{where}: unsupported type {name!r}")


def load_schema(path=DEFAULT_SCHEMA):
    """Read a schema file and refuse it when it uses anything outside the subset."""
    with open(path, encoding="utf-8") as handle:
        schema = json.load(handle)
    if not isinstance(schema, dict):
        raise UnsupportedSchema("$: the schema must be an object")
    _check_supported(schema)
    return schema


def validate(instance, schema, root=None, path="$"):
    """Return a list of error strings; an empty list means the instance is valid."""
    root = schema if root is None else root
    if "$ref" in schema:
        name = _REF_RE.match(schema["$ref"]).group(1)
        try:
            target = root["$defs"][name]
        except KeyError as exc:
            raise UnsupportedSchema(f"{path}: $ref {schema['$ref']!r} has no definition") from exc
        return validate(instance, target, root, path)

    errors = []
    if "type" in schema:
        names = schema["type"] if isinstance(schema["type"], list) else [schema["type"]]
        if not any(_TYPE_CHECKS[name](instance) for name in names):
            errors.append(f"{path}: expected {' or '.join(names)}, got {_kind(instance)}")
            return errors
    if "const" in schema and not _same(instance, schema["const"]):
        errors.append(f"{path}: must be {json.dumps(schema['const'])}, got {json.dumps(instance)}")
    if "enum" in schema and not any(_same(instance, choice) for choice in schema["enum"]):
        errors.append(f"{path}: {json.dumps(instance)} is not one of {json.dumps(schema['enum'])}")

    if isinstance(instance, str):
        if "pattern" in schema and _compile(schema["pattern"]).search(instance) is None:
            errors.append(f"{path}: {json.dumps(instance)} does not match {schema['pattern']!r}")
        if "minLength" in schema and len(instance) < schema["minLength"]:
            errors.append(f"{path}: shorter than minLength {schema['minLength']}")
    if isinstance(instance, (int, float)) and not isinstance(instance, bool):
        if "minimum" in schema and instance < schema["minimum"]:
            errors.append(f"{path}: {instance} is below minimum {schema['minimum']}")
    if isinstance(instance, list):
        if "minItems" in schema and len(instance) < schema["minItems"]:
            errors.append(f"{path}: has {len(instance)} items, minItems is {schema['minItems']}")
        if "maxItems" in schema and len(instance) > schema["maxItems"]:
            errors.append(f"{path}: has {len(instance)} items, maxItems is {schema['maxItems']}")
        if "items" in schema:
            for index, item in enumerate(instance):
                errors.extend(validate(item, schema["items"], root, f"{path}[{index}]"))
    if isinstance(instance, dict):
        for name in schema.get("required", []):
            if name not in instance:
                errors.append(f"{path}: missing required property {name!r}")
        properties = schema.get("properties", {})
        if schema.get("additionalProperties") is False:
            for name in instance:
                if name not in properties:
                    errors.append(f"{path}: unexpected property {name!r}")
        for name, sub in properties.items():
            if name in instance:
                errors.extend(validate(instance[name], sub, root, f"{path}.{name}"))
    return errors


def load_schema_from_dict(schema):
    """Check an in-memory schema against the supported subset and return it."""
    if not isinstance(schema, dict):
        raise UnsupportedSchema("$: the schema must be an object")
    _check_supported(schema)
    return schema


def validate_card(card, schema_path=DEFAULT_SCHEMA):
    """Validate one state card against the schema file; returns a list of errors."""
    return validate(card, load_schema(schema_path))


def main(argv):
    if len(argv) != 2:
        print("usage: mini_schema.py <card.json>", file=sys.stderr)
        return 2
    try:
        schema = load_schema()
        with open(argv[1], encoding="utf-8") as handle:
            card = json.load(handle)
    except (OSError, ValueError, UnsupportedSchema) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    errors = validate(card, schema)
    for message in errors:
        print(message)
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
