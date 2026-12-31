import json
from urllib.parse import urlsplit
from pathlib import Path

import pytest
import yaml

from _schema_cache import schema_dict


def test_single_prefix_map():
    project_dir = Path("project/prefixmap")
    package_dir = Path("src/biolink_model/prefixmaps")
    name = "biolink-model-prefix-map.json"
    for directory in (project_dir, package_dir):
        assert sorted(directory.glob("biolink*prefix*map.json")) == [directory / name]
    assert json.loads((project_dir / name).read_text()) == json.loads((package_dir / name).read_text())


def test_ordo_prefix():
    schema = schema_dict()

    assert schema["prefixes"]["ORDO"] == "http://www.orpha.net/ORDO/"
    assert "orphanet" not in schema["prefixes"]


@pytest.mark.parametrize("prefix", ["COB", "OBA"])
def test_obo_prefix_mapping(prefix):
    expected = f"http://purl.obolibrary.org/obo/{prefix}_"
    schema = schema_dict()
    with open("src/biolink_model/prefixmaps/biolink-model-prefix-map.json", encoding="utf-8") as prefix_map_file:
        prefix_map = json.load(prefix_map_file)
    with open("project/jsonld/biolink_model.context.jsonld", encoding="utf-8") as context_file:
        context = json.load(context_file)

    assert schema["prefixes"][prefix] == expected
    assert prefix_map[prefix] == expected
    prefix_context = context["@context"][prefix]
    if isinstance(prefix_context, dict):
        assert prefix_context["@id"] == expected
        assert prefix_context["@prefix"] is True
    else:
        assert prefix_context == expected


def test_persistent_prefix_expansions():
    expected = {
        "AspGD": "https://bioregistry.io/aspgd.locus:",
        "ATC": "http://purl.bioontology.org/ontology/ATC/",
        "CAID": "https://bioregistry.io/clingen.allele:",
        "ChemBank": "https://bioregistry.io/chembank:",
        "CHV": "http://purl.bioontology.org/ontology/CHV/",
        "CLINVAR": "http://identifiers.org/clinvar/",
        "CTD.CHEMICAL": "https://bioregistry.io/ctd.chemical:",
        "CTD.DISEASE": "https://bioregistry.io/ctd.disease:",
        "CTD.GENE": "https://bioregistry.io/ctd.gene:",
        "GSID": "https://bioregistry.io/google.scholar:",
        "GTOPDB": "https://bioregistry.io/iuphar.ligand:",
        "HANCESTRO": "http://purl.obolibrary.org/obo/HANCESTRO_",
        "ICD10CM": "https://bioregistry.io/icd10cm:",
        "KEGG": "https://bioregistry.io/kegg:",
        "KEGG.BRITE": "https://bioregistry.io/kegg.brite:",
        "KEGG.GENES": "https://bioregistry.io/kegg.genes:",
        "KEGG.PATHWAY": "https://bioregistry.io/kegg.pathway:",
        "KEGG.RCLASS": "https://bioregistry.io/kegg.rclass:",
        "metacyc.reaction": "https://bioregistry.io/metacyc.reaction:",
        "mirbase": "https://bioregistry.io/mirbase:",
        "ncats.bioplanet": "https://bioregistry.io/ncats.bioplanet:",
        "NCBIGene": "https://bioregistry.io/ncbigene:",
        "NLMID": "https://bioregistry.io/nlm:",
        "PANTHER.FAMILY": "https://bioregistry.io/panther.family:",
        "PDQ": "http://purl.bioontology.org/ontology/PDQ/",
        "PSY": "http://purl.bioontology.org/ontology/PSY/",
        "RXCUI": "https://bioregistry.io/rxnorm:",
        "ScopusID": "https://bioregistry.io/scopus:",
        "VANDF": "http://purl.bioontology.org/ontology/VANDF/",
        "Xenbase": "https://bioregistry.io/xenbase:",
    }
    for path in ("biolink-model.yaml", "attributes.yaml"):
        if path == "biolink-model.yaml":
            prefixes = schema_dict()["prefixes"]
        else:
            with open(path, encoding="utf-8") as schema_file:
                prefixes = yaml.safe_load(schema_file)["prefixes"]
        assert {prefix: prefixes[prefix] for prefix in expected} == expected
        for prefix, uri in prefixes.items():
            parsed = urlsplit(uri)
            assert not parsed.query
            if prefix != "CLINVAR":
                assert parsed.hostname != "identifiers.org"

        assert prefixes["HANCESTRO"] + "0301" == "http://purl.obolibrary.org/obo/HANCESTRO_0301"
        assert prefixes["KEGG.GENES"] + "bsu:BSU01340" == "https://bioregistry.io/kegg.genes:bsu:BSU01340"
        assert prefixes["PANTHER.FAMILY"] + "PTHR10000:SF1" == "https://bioregistry.io/panther.family:PTHR10000:SF1"
        assert prefixes["CLINVAR"] + "10" == "http://identifiers.org/clinvar/10"
        assert prefixes["CLINVAR"] + "17681" == "http://identifiers.org/clinvar/17681"
        assert prefixes["SPDI"] + "NG_012345.1:4:G:T" == (
            "https://api.ncbi.nlm.nih.gov/variation/v0/spdi/NG_012345.1:4:G:T"
        )
        assert prefixes["schema"] == "http://schema.org/"
        assert prefixes["UBERON_CORE"] == "http://purl.obolibrary.org/obo/uberon/core#"
        assert prefixes["UBERON_NONAMESPACE"] == "http://purl.obolibrary.org/obo/core#"

    prefixes = schema_dict()["prefixes"]
    assert prefixes["IUPHARobj"] == "https://bioregistry.io/iuphar.receptor:"
