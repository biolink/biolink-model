"""Session-wide cached schema objects for the test suite.

Parsing biolink-model.yaml takes seconds and generating a JSON Schema from it
takes far longer, so tests share one SchemaView, one parsed YAML dict and one
Validator instead of rebuilding them per test. linkml's module-level
``validate()`` reloads the schema and regenerates the JSON Schema on every
call; the shared ``Validator`` below pays that cost once and then hits
linkml's internal per-schema-object cache.

Everything returned from this module is shared state: treat it as read-only.
"""
from functools import lru_cache
from pathlib import Path

import yaml
from linkml.validator import Validator
from linkml.validator.plugins import JsonschemaValidationPlugin
from linkml_runtime import SchemaView

ROOT = Path(__file__).resolve().parent.parent
SCHEMA_PATH = ROOT / "biolink-model.yaml"


@lru_cache(maxsize=None)
def schema_view() -> SchemaView:
    return SchemaView(str(SCHEMA_PATH))


@lru_cache(maxsize=None)
def schema_dict() -> dict:
    with open(SCHEMA_PATH) as schema_file:
        return yaml.safe_load(schema_file)


@lru_cache(maxsize=None)
def _validator() -> Validator:
    # The Validator loads its own copy of the schema rather than reusing
    # schema_view().schema: linkml generators may mutate the SchemaDefinition
    # they are handed, and the SchemaView must stay pristine.
    # closed=True matches the default plugin that linkml.validator.validate
    # uses, which the invalid-example tests rely on to reject extra slots.
    return Validator(
        str(SCHEMA_PATH),
        validation_plugins=[JsonschemaValidationPlugin(closed=True)],
    )


def validate(instance, target_class):
    """Drop-in for ``linkml.validator.validate(instance, SCHEMA_PATH, target_class)``."""
    return _validator().validate(instance, target_class)
