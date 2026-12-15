import os

import yaml
from linkml_runtime import SchemaView


def test_ontology_class_description_uses_biolink_prefix():
    schema_path = os.path.join(os.path.dirname(__file__), "..", "biolink-model.yaml")
    with open(schema_path) as schema_file:
        schema = yaml.safe_load(schema_file)

    description = schema["classes"]["ontology class"]["description"]
    assert "use biolink:BiologicalProcess as the type." in description
    assert "use bl:BiologicalProcess as the type." not in description


def test_processed_material_mapping_not_obsolete():
    # OBI:0000047 was obsoleted by OBI and replaced with COB:0000026 (see #1739)
    schema_path = os.path.join(os.path.dirname(__file__), "..", "biolink-model.yaml")
    with open(schema_path) as schema_file:
        schema = yaml.safe_load(schema_file)

    exact_mappings = schema["classes"]["processed material"]["exact_mappings"]
    assert "COB:0000026" in exact_mappings
    assert "OBI:0000047" not in exact_mappings


def test_genome_build_range_and_mappings():
    # genome build had StrandEnum range and gff3:strand mapping copied from strand (see #1837)
    schema_path = os.path.join(os.path.dirname(__file__), "..", "biolink-model.yaml")
    with open(schema_path) as schema_file:
        schema = yaml.safe_load(schema_file)

    genome_build = schema["slots"]["genome build"]
    assert genome_build["range"] == "string"
    assert "gff3:strand" not in genome_build.get("exact_mappings", [])


def test_proteins_in_predicate_domains():
    schema_path = os.path.join(os.path.dirname(__file__), "..", "biolink-model.yaml")
    schema = SchemaView(schema_path)

    regulates = schema.get_slot("regulates")
    enables = schema.get_slot("enables")
    enabled_by = schema.get_slot("enabled by")
    assert regulates.domain == "physical essence or occurrent"
    assert enables.domain == "physical essence"
    assert enabled_by.range == enables.domain
    assert enabled_by.domain == enables.range

    for subject in ("polypeptide", "protein", "protein isoform", "gene", "chemical entity", "material sample"):
        ancestors = schema.class_ancestors(subject)
        assert enables.domain in ancestors
        assert regulates.domain in ancestors

    for activity in ("biological process", "molecular activity"):
        assert enables.range in schema.class_ancestors(activity)
        assert regulates.range in schema.class_ancestors(activity)
def test_publication_authors_reference_named_agents():
    schema_path = os.path.join(os.path.dirname(__file__), "..", "biolink-model.yaml")
    schema = SchemaView(schema_path)

    authors = schema.induced_slot("authors", "publication")
    assert authors.range == "agent"
    assert authors.multivalued
    assert "agent identifier" in authors.description
    assert "agent's name property" in authors.description

    agent_slots = {slot.name: slot for slot in schema.class_induced_slots("agent")}
    assert agent_slots["id"].identifier
    assert agent_slots["id"].required
    assert agent_slots["name"].range == "label type"


def test_chemical_entity_association_context_qualifiers():
    # ChEMBL drug metabolism edges need species and enzyme context (see #1631):
    # species via species_context_qualifier, enzyme via the existing
    # catalyst_qualifier on the derivation subclass, not the abstract context_qualifier
    schema_path = os.path.join(os.path.dirname(__file__), "..", "biolink-model.yaml")
    schema = SchemaView(schema_path)

    parent_slots = {slot.name: slot for slot in schema.class_induced_slots("chemical entity to chemical entity association")}
    assert "species context qualifier" in parent_slots
    assert parent_slots["species context qualifier"].range == "organism taxon"

    derivation_slots = {slot.name: slot for slot in schema.class_induced_slots("chemical entity to chemical derivation association")}
    assert "catalyst qualifier" in derivation_slots
    assert derivation_slots["catalyst qualifier"].multivalued
    # biological entity (identifier-bearing) rather than macromolecular machine mixin,
    # so values can be CURIEs like UniProtKB:P23141 (see #1631)
    assert derivation_slots["catalyst qualifier"].range == "biological entity"
