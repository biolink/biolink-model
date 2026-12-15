import os

import yaml
from linkml_runtime import SchemaView
from linkml.validator import validate


def test_ontology_class_description_uses_biolink_prefix():
    schema_path = os.path.join(os.path.dirname(__file__), "..", "biolink-model.yaml")
    with open(schema_path) as schema_file:
        schema = yaml.safe_load(schema_file)

    description = schema["classes"]["ontology class"]["description"]
    assert "use biolink:BiologicalProcess as the type." in description
    assert "use bl:BiologicalProcess as the type." not in description


def test_ontology_class_id_prefixes():
    schema_path = os.path.join(os.path.dirname(__file__), "..", "biolink-model.yaml")
    with open(schema_path) as schema_file:
        schema = yaml.safe_load(schema_file)

    prefixes = schema["classes"]["ontology class"]["id_prefixes"]
    # Ubergraph inputs: https://github.com/INCATools/ubergraph/blob/master/ontologies.txt
    expected = {
        "AISM", "APO", "BFO", "BSPO", "CARO", "CHEBI", "CHMO", "CL", "CLAO", "COB", "COLAO",
        "DPO", "ECO", "ECTO", "EFO", "EMAPA", "ENVO", "FBbt", "FBcv", "FBdv", "FOODON",
        "FYPO", "GO", "HAO", "HP", "HsapDv", "IAO", "KEGG.BRITE", "LEPAO", "MA", "MAXO",
        "MBA", "MESH", "MI", "MmusDv", "MMO", "MONDO", "MP", "MRO", "NBO", "NCBITaxon",
        "NCIT", "OARCS", "OBA", "OBI", "PATO", "PCL", "PCO", "PECO", "PO", "PPO", "PR",
        "RO", "SO", "TO", "UBERON", "UMLS", "UO", "VBO", "WBbt", "WBls", "WBPhenotype", "ZFA",
    }
    assert expected <= set(prefixes)
    assert len(prefixes) == len(set(prefixes))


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

def test_chembl_causal_mechanism_mappings():
    schema_path = os.path.join(os.path.dirname(__file__), "..", "biolink-model.yaml")
    with open(schema_path) as schema_file:
        schema = yaml.safe_load(schema_file)

    mechanisms = schema["enums"]["CausalMechanismQualifierEnum"]["permissible_values"]
    expected_mappings = {
        "chelation": "CHEMBL.MECHANISM:chelating_agent",
        "crosslinking": "CHEMBL.MECHANISM:cross_linking_agent",
        "oxidation": "CHEMBL.MECHANISM:oxidative_enzyme",
        "sequestering": "CHEMBL.MECHANISM:sequestering_agent",
        "exogenous_protein": "CHEMBL.MECHANISM:exogenous_protein",
        "exogenous_gene": "CHEMBL.MECHANISM:exogenous_gene",
    }

    for mechanism, mapping in expected_mappings.items():
        assert mapping in mechanisms[mechanism]["close_mappings"]

def test_drug_delivery_injection_routes():
    schema_path = os.path.join(os.path.dirname(__file__), "..", "biolink-model.yaml")
    schema = SchemaView(schema_path)

    routes = schema.get_slot("routes of delivery")
    assert routes.range == "DrugDeliveryEnum"
    assert routes.multivalued

    values = schema.get_enum(routes.range).permissible_values
    assert "injection" in values
    for route in ("intravenous_injection", "subcutaneous_injection", "intramuscular_injection"):
        assert route in values
        assert values[route].is_a == "injection"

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

def test_participation_predicate_domains_and_ranges():
    schema_path = os.path.join(os.path.dirname(__file__), "..", "biolink-model.yaml")
    schema = SchemaView(schema_path)

    participates_in = schema.get_slot("participates in")
    has_participant = schema.get_slot("has participant")
    assert participates_in.domain == "named thing"
    assert participates_in.range == "biological process or activity"
    assert participates_in.inverse == "has participant"
    assert has_participant.domain == participates_in.range
    assert has_participant.range == participates_in.domain

def test_substrate_predicates_describe_entities_not_processes():
    schema_path = os.path.join(os.path.dirname(__file__), "..", "biolink-model.yaml")
    schema = SchemaView(schema_path)

    has_substrate = schema.get_slot("has substrate")
    is_substrate_of = schema.get_slot("is substrate of")
    assert is_substrate_of.inverse == has_substrate.name
    assert has_substrate.is_a == is_substrate_of.is_a == "related to at instance level"
    assert has_substrate.domain == is_substrate_of.range == "named thing"
    assert has_substrate.range == is_substrate_of.domain == "chemical entity or gene or gene product"
    assert "has participant" not in schema.slot_ancestors(has_substrate.name)
    assert "participates in" not in schema.slot_ancestors(is_substrate_of.name)

    for machine in ("gene", "protein", "macromolecular complex"):
        assert has_substrate.domain in schema.class_ancestors(machine)
    for substrate in ("chemical entity", "protein", "polypeptide"):
        assert has_substrate.range in schema.class_ancestors(substrate)

    association = schema.get_class("macromolecular machine has substrate association")
    assert association.slot_usage["predicate"].subproperty_of == has_substrate.name


def test_substrate_example_directions():
    schema_path = os.path.join(os.path.dirname(__file__), "..", "biolink-model.yaml")
    with open(schema_path) as schema_file:
        schema = yaml.safe_load(schema_file)

    chemical_examples = schema["classes"]["chemical affects gene association"]["examples"]
    gene_examples = schema["classes"]["gene affects chemical association"]["examples"]
    assert any(
        example["object"]["subject"] == "UNII:5V9KLZ54CY"
        and example["object"]["predicate"] == "biolink:is_substrate_of"
        and example["object"]["object"] == "NCBIGene:5244"
        for example in chemical_examples
    )
    assert any(
        example["object"]["subject"] == "NCBIGene:6530"
        and example["object"]["predicate"] == "biolink:has_substrate"
        and example["object"]["object"] == "CHEBI:3172"
        for example in gene_examples
    )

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

def test_routes_of_delivery_for_chemical_entities():
    schema_path = os.path.join(os.path.dirname(__file__), "..", "biolink-model.yaml")
    schema = SchemaView(schema_path)

    descendants = schema.class_descendants("chemical entity")
    assert {"chemical entity", "chemical mixture", "small molecule", "drug"} <= set(descendants)
    for class_name in descendants:
        slots = {slot.name: slot for slot in schema.class_induced_slots(class_name)}
        assert "routes of delivery" in slots, class_name
        assert slots["routes of delivery"].range == "DrugDeliveryEnum", class_name
        assert slots["routes of delivery"].multivalued, class_name

    assert "routes of delivery" not in {
        slot.name for slot in schema.class_induced_slots("named thing")
    }
    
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

def test_retrieval_source_is_an_embedded_annotation():
    schema_path = os.path.join(os.path.dirname(__file__), "..", "biolink-model.yaml")
    schema = SchemaView(schema_path)
    slots = {slot.name: slot for slot in schema.class_induced_slots("retrieval source")}

    assert "annotation" in schema.class_ancestors("retrieval source")
    assert "entity" not in schema.class_ancestors("retrieval source")
    assert "id" not in slots
    assert slots["resource id"].required
    assert slots["resource role"].required
    assert schema.induced_slot("id", "named thing").required
    assert schema.induced_slot("sources", "association").inlined_as_list
    assert schema.get_slot("retrieval source ids").inlined_as_list

    source = {
        "resource_id": "infores:example",
        "resource_role": "primary_knowledge_source",
        "upstream_resource_ids": ["infores:upstream"],
    }
    assert not validate(source, schema_path, "retrieval source").results
    assert validate({**source, "id": "test:source"}, schema_path, "retrieval source").results
    for required in ("resource_id", "resource_role"):
        assert validate(
            {key: value for key, value in source.items() if key != required},
            schema_path,
            "retrieval source",
        ).results

    association = {
        "id": "test:association",
        "subject": "NCBIGene:1401",
        "predicate": "biolink:associated_with",
        "object": "MONDO:0005148",
        "knowledge_level": "knowledge_assertion",
        "agent_type": "manual_agent",
        "sources": [source],
        "retrieval_source_ids": [source],
    }
    assert not validate(association, schema_path, "association").results
    association["sources"] = [{"resource_id": "infores:example"}]
    assert validate(association, schema_path, "association").results
    association["sources"] = [source]
    association["retrieval_source_ids"] = [{"resource_id": "infores:example"}]
    assert validate(association, schema_path, "association").results

def test_hazard_classification_qualifier():
    schema_path = os.path.join(os.path.dirname(__file__), "..", "biolink-model.yaml")
    schema = SchemaView(schema_path)
    name = "hazard classification qualifier"

    assert "qualifier" in schema.slot_ancestors(name)
    for association in ("association", "chemical entity to disease or phenotypic feature association"):
        slot = schema.induced_slot(name, association)
        assert name in {s.name for s in schema.class_induced_slots(association)}
        assert slot.domain == "association"
        assert slot.range == "string"
        assert not slot.multivalued
