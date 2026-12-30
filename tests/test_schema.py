from _schema_cache import schema_dict, schema_view, validate

def test_genetic_code_attribute_and_predicate():
    schema = schema_view()
    genetic_code = schema.get_class("genetic code")
    predicate = schema.get_slot("has genetic code")

    assert "attribute" in schema.class_ancestors(genetic_code.name)
    assert "GC" in genetic_code.id_prefixes
    assert schema.schema.prefixes["GC"].prefix_reference + "11" == "https://bioregistry.io/ncbi.gc:11"
    assert "related to" in schema.slot_ancestors(predicate.name)
    assert predicate.domain == "organism taxon"
    assert predicate.range == genetic_code.name
    assert predicate.multivalued
    assert predicate.annotations["canonical_predicate"].value is True
    assert any(example.value == "GC:11" for example in genetic_code.examples)

def test_study_abstract():
    schema = schema_view()

    for class_name in ("study", "clinical trial"):
        slots = {slot.name: slot for slot in schema.class_induced_slots(class_name)}
        abstract = slots["abstract"]
        assert abstract.range == "string"
        assert not abstract.required
        assert not abstract.multivalued

def test_combined_research_phases():
    schema = schema_view()

    for class_name, slot_name in (
        ("entity to disease association", "max research phase"),
        ("clinical trial", "clinical trial phase"),
    ):
        slots = {slot.name: slot for slot in schema.class_induced_slots(class_name)}
        assert slots[slot_name].range == "ResearchPhaseEnum"

    values = schema.get_enum("ResearchPhaseEnum").permissible_values
    for phase in ("clinical_trial_phase_1_to_2", "clinical_trial_phase_2_to_3"):
        assert values[phase].is_a == "clinical_trial_phase"
        assert values[phase].description

def test_ontology_class_description_uses_biolink_prefix():
    schema = schema_dict()

    description = schema["classes"]["ontology class"]["description"]
    assert "use biolink:BiologicalProcess as the type." in description
    assert "use bl:BiologicalProcess as the type." not in description


def test_ontology_class_id_prefixes():
    schema = schema_dict()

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
    schema = schema_dict()

    exact_mappings = schema["classes"]["processed material"]["exact_mappings"]
    assert "COB:0000026" in exact_mappings
    assert "OBI:0000047" not in exact_mappings


def test_umls_semantic_type_mappings():
    # UMLS semantic types mapped to Biolink classes (see #1598, #1599, #1600, #1601, #1602)
    schema = schema_dict()

    chemical_entity = schema["classes"]["chemical entity"]
    assert "STY:T120" in chemical_entity["exact_mappings"]  # Chemical Viewed Functionally
    assert "STY:T122" in chemical_entity["narrow_mappings"]  # Biomedical or Dental Material

    biological_process = schema["classes"]["biological process"]
    assert "STY:T045" in biological_process["narrow_mappings"]  # Genetic Function

    food = schema["classes"]["food"]
    assert "STY:T168" in food["exact_mappings"]  # Food

    gross_anatomical_structure = schema["classes"]["gross anatomical structure"]
    assert "STY:T021" in gross_anatomical_structure["narrow_mappings"]  # Fully Formed Anatomical Structure


def test_cell_or_molecular_dysfunction_mapping():
    schema = schema_dict()

    disease = schema["classes"]["disease"]
    phenotypic_feature = schema["classes"]["phenotypic feature"]
    assert "STY:T049" not in disease.get("narrow_mappings", [])
    assert "STY:T049" in phenotypic_feature["narrow_mappings"]


def test_genome_build_range_and_mappings():
    # genome build had StrandEnum range and gff3:strand mapping copied from strand (see #1837)
    schema = schema_dict()

    genome_build = schema["slots"]["genome build"]
    assert genome_build["range"] == "string"
    assert "gff3:strand" not in genome_build.get("exact_mappings", [])

def test_chembl_causal_mechanism_mappings():
    schema = schema_dict()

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


def test_variant_pathogenicity_model():
    schema = schema_view()
    predicate = schema.get_slot("is pathogenic for")
    assert predicate.domain == "sequence variant"
    assert predicate.range == "disease or phenotypic feature"
    assert not predicate.symmetric
    assert {"causes", "related condition"} <= set(schema.slot_ancestors(predicate.name))

    classification = schema.get_slot("variant pathogenicity classification")
    assert set(schema.get_enum(classification.range).permissible_values) == {
        "pathogenic", "likely_pathogenic", "uncertain_significance", "likely_benign", "benign"
    }
    for association in ("variant to disease association", "variant to phenotypic feature association"):
        slots = {slot.name for slot in schema.class_induced_slots(association)}
        assert {"variant pathogenicity classification", "has confidence level", "negated"} <= slots
    assert schema.get_class("variant to disease association").slot_usage["predicate"].subproperty_of == "related condition"

def test_drug_delivery_injection_routes():
    schema = schema_view()

    routes = schema.get_slot("routes of delivery")
    assert routes.range == "DrugDeliveryEnum"
    assert routes.multivalued

    values = schema.get_enum(routes.range).permissible_values
    assert "injection" in values
    for route in ("intravenous_injection", "subcutaneous_injection", "intramuscular_injection"):
        assert route in values
        assert values[route].is_a == "injection"

def test_proteins_in_predicate_domains():
    schema = schema_view()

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
    schema = schema_view()

    participates_in = schema.get_slot("participates in")
    has_participant = schema.get_slot("has participant")
    assert participates_in.domain == "named thing"
    assert participates_in.range == "biological process or activity"
    assert participates_in.inverse == "has participant"
    assert has_participant.domain == participates_in.range
    assert has_participant.range == participates_in.domain


def test_predisposition_predicates_allow_varied_risk_factors():
    schema = schema_view()

    for forward, inverse in (
        ("promotes condition", "condition promoted by"),
        ("predisposes to condition", "condition predisposed by"),
    ):
        predicate = schema.induced_slot(forward)
        inverse_predicate = schema.induced_slot(inverse)
        assert predicate.domain == inverse_predicate.range == "named thing"
        assert predicate.range == inverse_predicate.domain == "disease or phenotypic feature"
        assert inverse_predicate.inverse == forward
        for factor in ("sequence variant", "disease", "chemical entity", "procedure", "exposure event"):
            assert predicate.domain in schema.class_ancestors(factor)

    assert "promotes condition" in schema.slot_ancestors("predisposes to condition")
    assert schema.induced_slot("exacerbates condition").domain == "chemical or drug or treatment"


def test_substrate_predicates_describe_entities_not_processes():
    schema = schema_view()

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
    schema = schema_dict()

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
    schema = schema_view()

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
    schema = schema_view()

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
    schema = schema_view()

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
    schema = schema_view()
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
    assert not validate(source, "retrieval source").results
    assert validate({**source, "id": "test:source"}, "retrieval source").results
    for required in ("resource_id", "resource_role"):
        assert validate(
            {key: value for key, value in source.items() if key != required},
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
    assert not validate(association, "association").results
    association["sources"] = [{"resource_id": "infores:example"}]
    assert validate(association, "association").results
    association["sources"] = [source]
    association["retrieval_source_ids"] = [{"resource_id": "infores:example"}]
    assert validate(association, "association").results


def test_organism_taxon_has_habitat():
    schema = schema_view()

    habitat = schema.get_slot("has habitat")
    assert "related to at instance level" in schema.slot_ancestors("has habitat")
    assert habitat.domain == "organism taxon"
    assert habitat.range == "named thing"
    assert habitat.annotations["canonical_predicate"].value
    # grounded in RO; RO:0008509 'has roost' is a subproperty of RO:0002303
    assert "RO:0002303" in habitat.exact_mappings
    assert "RO:0008509" in habitat.narrow_mappings
    # RO:0002303 moved here from located_in's narrow_mappings
    assert "RO:0002303" not in schema.get_slot("located in").narrow_mappings

    inverse = schema.get_slot("habitat of")
    assert "related to at instance level" in schema.slot_ancestors("habitat of")
    assert inverse.inverse == "has habitat"
    assert inverse.domain == habitat.range
    assert inverse.range == habitat.domain
    assert "canonical_predicate" not in inverse.annotations

    association = schema.get_class("organism taxon to environment association")
    assert not association.abstract
    assert set(association.defining_slots) == {"subject", "predicate", "object"}
    assert schema.induced_slot("subject", association.name).range == habitat.domain
    assert schema.induced_slot("object", association.name).range == habitat.range
    assert schema.induced_slot("predicate", association.name).subproperty_of == habitat.name
    for environment in ("environmental feature", "geographic location"):
        assert habitat.range in schema.class_ancestors(environment)


def test_hazard_classification_qualifier():
    schema = schema_view()
    name = "hazard classification qualifier"

    assert "qualifier" in schema.slot_ancestors(name)
    for association in ("association", "chemical entity to disease or phenotypic feature association"):
        slot = schema.induced_slot(name, association)
        assert name in {s.name for s in schema.class_induced_slots(association)}
        assert slot.domain == "association"
        assert slot.range == "string"
        assert not slot.multivalued


def test_qualifier_placement_annotations():
    schema = schema_view()
    slots = schema_dict()["slots"]
    qualifier_types = (
        "aspect", "specialization", "form or variant", "part", "derivative",
        "activity", "process", "context", "direction",
    )
    expected = {
        f"{side} {kind} qualifier": side
        for side in ("subject", "object")
        for kind in qualifier_types
    }
    expected.update({
        "qualified predicate": "predicate",
        "statement qualifier": "statement",
        "causal mechanism qualifier": "statement",
        "anatomical context qualifier": "statement",
        "species context qualifier": "statement",
        "disease context qualifier": "statement",
        "association basis qualifier": "statement",
        "statistical significance qualifier": "statement",
        "response context qualifier": "statement",
        "response target context qualifier": "statement",
        "population context qualifier": "statement",
        "temporal context qualifier": "statement",
        "temporal interval qualifier": "statement",
        "frequency qualifier": "statement",
        "sex qualifier": "statement",
        "stage qualifier": "statement",
        "catalyst qualifier": "statement",
        "onset qualifier": "statement",
        "hazard classification qualifier": "statement",
        "severity qualifier": "statement",
    })
    for name, placement in expected.items():
        assert slots[name]["annotations"]["applies_to"] == placement
        assert schema.get_slot(name).annotations["applies_to"].value == placement

    for name in ("qualifier", "context qualifier", "aspect qualifier", "quantifier qualifier"):
        assert "applies_to" not in slots[name].get("annotations", {})

    for name, association in (
        ("subject context qualifier", "gene to gene association"),
        ("object direction qualifier", "gene to gene association"),
        ("species context qualifier", "association"),
        ("qualified predicate", "gene to gene association"),
    ):
        assert schema.induced_slot(name, association).annotations["applies_to"].value == expected[name]


def test_care_site_is_a_geographic_location():
    # Care sites are facilities/sites of care delivery, not organizations:
    # OPMI places 'care site' under BFO site, NCIT puts 'Site of Care
    # Delivery' under Geographic Area, and ENVO/OMRSE model healthcare
    # facilities as material facilities (see #1605).
    schema = schema_view()

    care_site = schema.get_class("care site")
    assert care_site.is_a == "geographic location"
    assert "planetary entity" in schema.class_ancestors("care site")
    assert "administrative entity" not in schema.class_ancestors("care site")
    assert "OPMI:0000479" in care_site.exact_mappings
    assert "NCIT:C19696" in care_site.exact_mappings
    assert "SNOMEDCT:43741000" in care_site.exact_mappings
    for facility in ("NCIT:C21541", "ENVO:03501134", "OMRSE:00000102", "SNOMEDCT:257622000"):
        assert facility in care_site.narrow_mappings

    # The issue's requested care_site_id / care_site_name attributes are the
    # inherited id and name slots.
    slots = {slot.name: slot for slot in schema.class_induced_slots("care site")}
    assert slots["id"].identifier and slots["id"].required
    assert slots["name"].range == "label type"
    
def test_binding_site_is_not_limited_to_regulatory_regions():
    schema = schema_view()

    binding_site = schema.get_class("binding site")
    transcription_factor_site = schema.get_class("transcription factor binding site")
    assert binding_site.is_a == "biological entity"
    assert "regulatory region" not in schema.class_ancestors("binding site")
    assert transcription_factor_site.is_a == "regulatory region"
    assert "binding site" not in transcription_factor_site.aliases
    assert "SO:0000235" in transcription_factor_site.exact_mappings
    assert "SO:0000409" in binding_site.exact_mappings
    # Both descend from biological entity. SO relates them more closely
    # (SO:0000235 is a descendant of SO:0000409); Biolink deliberately does
    # not yet -- the discrepancy is tracked in issue #1913.
    for name in ("binding site", "transcription factor binding site"):
        assert "biological entity" in schema.class_ancestors(name)

