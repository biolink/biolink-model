import pytest

from _schema_cache import schema_view


def test_predicates_have_canonical_or_inverse():
    """Ensure each predicate has either 'canonical_predicate: true' or 'inverse' annotation."""
    model = schema_view()

    for slot in model.all_slots():
        slot_details = model.get_slot(slot)
        if "related to" in model.slot_ancestors(slot):
            if "annotations" in slot_details:
                slot_annotations = slot_details.annotations
                if slot_annotations and slot_annotations.get("canonical_predicate") is not None:
                    if slot_details.inverse:
                        raise AssertionError(f"Slot '{slot_details}' has both 'canonical_predicate: true' "
                                            f"and 'inverse' annotations")
            elif not slot_details.inverse:
                raise AssertionError(f"Slot '{slot_details}' has neither 'canonical_predicate: true' "
                                    f"nor 'inverse' annotations")


def test_protein_accepts_ncit_prefix():
    """Ensure NCIT is a valid identifier prefix for Protein."""
    model = schema_view()
    protein = model.get_class("protein")
    assert protein is not None
    assert "NCIT" in protein.id_prefixes


def test_microrna_prefixes():
    model = schema_view()
    prefixes = model.get_class("microRNA").id_prefixes

    assert {"HGNC", "WormBase", "mirbase"} <= set(prefixes)
    assert "MIR" not in prefixes
    assert len(prefixes) == len(set(prefixes))
    assert model.schema.prefixes["mirbase"].prefix_reference == "https://bioregistry.io/mirbase:"


def test_disease_accepts_distinct_icd10_and_icd10cm_prefixes():
    model = schema_view()
    prefixes = model.get_class("disease").id_prefixes

    assert prefixes.index("ICD10CM") == prefixes.index("ICD10") + 1
    assert model.schema.prefixes["ICD10"].prefix_reference == "https://icd.who.int/browse10/2016/en#/"
    assert model.schema.prefixes["ICD10CM"].prefix_reference == "https://bioregistry.io/icd10cm:"


def test_active_in_is_a_located_in():
    """Ensure active in is modeled as a specialization of located in."""
    model = schema_view()

    assert model.get_slot("active in").is_a == "located in"
    assert model.get_slot("has active component").is_a == "location of"

def test_macromolecular_complex_accepts_iuphar_target_prefix():
    """Ensure GtoPdb target identifiers are valid for macromolecular complexes."""
    model = schema_view()
    complex_class = model.get_class("macromolecular complex")

    assert complex_class is not None
    assert "IUPHARobj" in complex_class.id_prefixes
    assert (
        model.schema.prefixes["IUPHARobj"].prefix_reference
        == "https://bioregistry.io/iuphar.receptor:"
    )

# Every identifier type the PathBank RIG emits per node category (issue #1713):
# https://github.com/NCATSTranslator/translator-ingests/blob/main/src/translator_ingest/ingests/pathbank/pathbank_rig.yaml
PATHBANK_RIG_PREFIXES = {
    "pathway": ["SMPDB", "PathBank"],
    "small molecule": ["CHEBI", "DRUGBANK", "KEGG.COMPOUND", "PathBank"],
    "protein": ["UniProtKB", "PathBank"],
    "macromolecular complex": ["PathBank"],
    "nucleic acid entity": ["CHEBI", "PathBank"],
    "molecular activity": ["EC", "PathBank"],
    "chemical entity": ["CHEBI", "UniProtKB", "KEGG.COMPOUND", "PathBank"],
    "cellular component": ["GO"],
    "anatomical entity": ["BTO"],
}


@pytest.mark.parametrize("class_name", sorted(PATHBANK_RIG_PREFIXES))
def test_pathbank_prefix_for_ingest_classes(class_name):
    model = schema_view()
    prefixes = model.get_class(class_name).id_prefixes

    for required in PATHBANK_RIG_PREFIXES[class_name]:
        assert required in prefixes, f"{class_name} is missing id_prefix {required}"
    # PathBank is a source-local fallback, so it must never outrank the external vocabularies.
    if "PathBank" in PATHBANK_RIG_PREFIXES[class_name]:
        assert prefixes[-1] == "PathBank"
    assert model.schema.prefixes["PathBank"].prefix_reference == "https://pathbank.org/view/"

def test_chemical_classes_accept_comptox_after_chemical_prefixes():
    """Ensure EPA DSSTox substance IDs (COMPTOX:DTXSID...) are valid for every chemical class, ranked below the
    curated and structure-based chemical vocabularies so they are never preferred over them."""
    model = schema_view()
    outranking = ["CHEBI", "UNII", "PUBCHEM.COMPOUND", "CHEMBL.COMPOUND", "DRUGBANK", "INCHIKEY"]

    checked = []
    for class_name in model.class_descendants("chemical entity"):
        id_prefixes = model.get_class(class_name).id_prefixes
        if not id_prefixes:
            continue
        checked.append(class_name)
        assert "COMPTOX" in id_prefixes, class_name
        comptox_rank = id_prefixes.index("COMPTOX")
        for prefix in outranking:
            if prefix in id_prefixes:
                assert id_prefixes.index(prefix) < comptox_rank, (class_name, prefix)

    assert "chemical entity" in checked
    assert "drug" in checked
