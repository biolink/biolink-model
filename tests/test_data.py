"""Validate the example data files under src/data/examples.

Files follow the convention ``ClassName-{SOMENAME}.yaml``, where ``ClassName`` is
the CamelCase form of the schema class the document is an instance of. Files in
``valid/`` must validate cleanly; files in ``invalid/`` must produce at least one
validation error.

Validation goes through ``linkml.validator``, which evaluates class ``rules:``
and so covers constraints such as the ``association`` rule requiring an effect
size whenever 'effect type' is asserted.

When writing a fixture, omit ``category`` unless the target class relaxes it to
``required: false`` in ``slot_usage``. As of linkml 1.11.1 gen-json-schema emits
the type designator's ``enum`` at the array level rather than inside ``items``,
producing a constraint no array value can satisfy.
"""
import glob
import os

import pytest
import yaml
from linkml_runtime.utils.formatutils import camelcase

from _schema_cache import schema_view, validate

ROOT = os.path.join(os.path.dirname(__file__), "..")
DATA_DIR = os.path.join(ROOT, "src", "data", "examples")

# Map CamelCase class name -> the schema's own class name (lowercase with spaces).
# Built once at import, from the session-shared SchemaView.
_CLASS_BY_CAMEL = {camelcase(c): c for c in schema_view().all_classes()}


def _load(path):
    with open(path) as fh:
        return yaml.safe_load(fh)


def _target_class(path):
    """Resolve the schema class from the ``ClassName-{SOMENAME}.yaml`` filename."""
    prefix = os.path.basename(path).split("-")[0]
    if prefix not in _CLASS_BY_CAMEL:
        raise AssertionError(
            f"{os.path.basename(path)}: filename prefix {prefix!r} does not name a "
            f"class in the schema. Examples must be named ClassName-{{SOMENAME}}.yaml."
        )
    return _CLASS_BY_CAMEL[prefix]


def _examples(subdir):
    paths = sorted(glob.glob(os.path.join(DATA_DIR, subdir, "*.yaml")))
    return [pytest.param(p, id=os.path.basename(p)) for p in paths]


@pytest.mark.parametrize("path", _examples("valid"))
def test_valid_example(path):
    """Every file in valid/ must validate without errors."""
    report = validate(_load(path), _target_class(path))
    assert not report.results, "\n".join(r.message for r in report.results)


@pytest.mark.parametrize("path", _examples("invalid"))
def test_invalid_example(path):
    """Every file in invalid/ must be rejected, otherwise it is not a negative test."""
    report = validate(_load(path), _target_class(path))
    assert report.results, (
        f"{os.path.basename(path)} is in invalid/ but validated cleanly -- the "
        f"constraint it is meant to exercise is not being enforced."
    )


def test_examples_present():
    """Both fixture directories must be non-empty, so the globs cannot pass vacuously."""
    assert _examples("valid"), "no fixtures found in src/data/examples/valid"
    assert _examples("invalid"), "no fixtures found in src/data/examples/invalid"


@pytest.mark.parametrize(
    "adjustment_type",
    [
        "fwer", "bonferroni", "holm", "hochberg", "sidak", "fdr",
        "benjamini_hochberg", "benjamini_yekutieli", "storey_qvalue",
    ],
)
def test_p_value_adjustment_types(adjustment_type):
    association = {
        "id": "test:adjustment-type",
        "subject": "NCBIGene:1401",
        "predicate": "biolink:associated_with",
        "object": "MONDO:0005148",
        "knowledge_level": "statistical_association",
        "agent_type": "computational_model",
        "adjusted_p_value": 0.0,
        "p_value_adjustment_type": adjustment_type,
    }
    report = validate(association, "association")
    assert not report.results, "\n".join(r.message for r in report.results)


@pytest.mark.parametrize(
    "values,error",
    [
        ({"adjusted_p_value": 0.03}, None),
        ({"p_value_adjustment_type": "bonferroni"}, "'adjusted_p_value' is a required property"),
        (
            {"p_value_adjustment_type": "bonferroni", "p_value": 0.03},
            "'adjusted_p_value' is a required property",
        ),
        ({"p_value_adjustment_type": "unknown", "adjusted_p_value": 0.03}, "'unknown' is not one of"),
    ],
)
def test_p_value_adjustment_rule(values, error):
    association = {
        "id": "test:adjustment-rule",
        "subject": "NCBIGene:1401",
        "predicate": "biolink:associated_with",
        "object": "MONDO:0005148",
        "knowledge_level": "statistical_association",
        "agent_type": "computational_model",
        **values,
    }
    report = validate(association, "association")
    messages = [r.message for r in report.results]
    if error:
        assert any(error in message for message in messages), messages
    else:
        assert not messages, messages


def test_p_value_adjustment_type_hierarchy():
    values = schema_view().get_enum("PValueAdjustmentTypeEnum").permissible_values
    for name in ("bonferroni", "holm", "hochberg", "sidak"):
        assert values[name].is_a == "fwer"
    for name in ("benjamini_hochberg", "benjamini_yekutieli", "storey_qvalue"):
        assert values[name].is_a == "fdr"


@pytest.mark.parametrize("target,condition", [
    ("variant to disease association", "MONDO:0016419"),
    ("variant to phenotypic feature association", "HP:0001250"),
])
@pytest.mark.parametrize("classification,negated", [
    ("pathogenic", False),
    ("likely_pathogenic", False),
    ("likely_benign", True),
    ("benign", True),
])
def test_variant_pathogenicity_classification(target, condition, classification, negated):
    association = {
        "id": "test:variant-pathogenicity",
        "subject": "CAID:CA115937",
        "predicate": "biolink:is_pathogenic_for",
        "object": condition,
        "variant_pathogenicity_classification": classification,
        "has_confidence_level": "moderate",
        "negated": negated,
        "knowledge_level": "knowledge_assertion",
        "agent_type": "manual_agent",
    }
    report = validate(association, target)
    assert not report.results, "\n".join(r.message for r in report.results)


@pytest.mark.parametrize("classification,error", [
    ("uncertain_significance", False),
    ("unknown_classification", True),
])
def test_uncertain_variant_classification(classification, error):
    # The non-causal relationship is independently supported, not inferred from the classification.
    association = {
        "id": "test:variant-classification",
        "subject": "CAID:CA115937",
        "predicate": "biolink:related_condition",
        "object": "MONDO:0016419",
        "variant_pathogenicity_classification": classification,
        "knowledge_level": "knowledge_assertion",
        "agent_type": "manual_agent",
    }
    report = validate(association, "variant to disease association")
    assert bool(report.results) == error
