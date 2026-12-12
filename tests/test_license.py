import hashlib
import json
import tomllib
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parent.parent
LICENSE_URL = "https://www.apache.org/licenses/LICENSE-2.0"


def test_license_metadata():
    with (ROOT / "pyproject.toml").open("rb") as project_file:
        assert tomllib.load(project_file)["project"]["license"] == "Apache-2.0"

    with (ROOT / ".cruft.json").open() as cruft_file:
        assert json.load(cruft_file)["context"]["cookiecutter"]["license"] == "Apache Software License 2.0"

    for name in ("biolink-model.yaml", "attributes.yaml", "class_prefixes.yaml", "semmed-exclude-list-model.yaml"):
        with (ROOT / name).open() as schema_file:
            assert yaml.safe_load(schema_file)["license"] == LICENSE_URL

    for name in ("semmed_exclude_list.py", "src/biolink_model/scripts/classprefixes.py"):
        assert f"# license: {LICENSE_URL}" in (ROOT / name).read_text().splitlines()


def test_apache_license_text():
    assert hashlib.sha256((ROOT / "LICENSE").read_bytes()).hexdigest() == (
        "cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30"
    )
