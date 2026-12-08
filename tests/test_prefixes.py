import json
from pathlib import Path

import yaml


def test_single_prefix_map():
    project_dir = Path("project/prefixmap")
    package_dir = Path("src/biolink_model/prefixmaps")
    name = "biolink-model-prefix-map.json"
    for directory in (project_dir, package_dir):
        assert sorted(directory.glob("biolink*prefix*map.json")) == [directory / name]
    assert json.loads((project_dir / name).read_text()) == json.loads((package_dir / name).read_text())


def test_ordo_prefix():
    with open("biolink-model.yaml") as schema_file:
        schema = yaml.safe_load(schema_file)

    assert schema["prefixes"]["ORDO"] == "http://www.orpha.net/ORDO/"
    assert "orphanet" not in schema["prefixes"]


def test_cob_prefix_mapping():
    expected = "http://purl.obolibrary.org/obo/COB_"
    with open("biolink-model.yaml") as schema_file:
        schema = yaml.safe_load(schema_file)
    with open("src/biolink_model/prefixmaps/biolink-model-prefix-map.json") as prefix_map_file:
        prefix_map = json.load(prefix_map_file)
    with open("project/jsonld/biolink_model.context.jsonld") as context_file:
        context = json.load(context_file)

    assert schema["prefixes"]["COB"] == expected
    assert prefix_map["COB"] == expected
    cob_context = context["@context"]["COB"]
    if isinstance(cob_context, dict):
        assert cob_context["@id"] == expected
        assert cob_context["@prefix"] is True
    else:
        assert cob_context == expected
