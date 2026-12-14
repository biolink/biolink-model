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

def test_organism_taxon_has_habitat():
    schema_path = os.path.join(os.path.dirname(__file__), "..", "biolink-model.yaml")
    schema = SchemaView(schema_path)

    habitat = schema.get_slot("has habitat")
    assert "related to" in schema.slot_ancestors("has habitat")
    assert habitat.domain == "organism taxon"
    assert habitat.range == "named thing"
    assert habitat.annotations["canonical_predicate"].value

    association = schema.get_class("organism taxon to environment association")
    assert not association.abstract
    assert set(association.defining_slots) == {"subject", "predicate", "object"}
    assert schema.induced_slot("subject", association.name).range == habitat.domain
    assert schema.induced_slot("object", association.name).range == habitat.range
    assert schema.induced_slot("predicate", association.name).subproperty_of == habitat.name
    for environment in ("environmental feature", "geographic location"):
        assert habitat.range in schema.class_ancestors(environment)
        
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
