import shutil
import subprocess
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parent.parent


def test_deployment_mirrors_term_pages(tmp_path):
    for name in ("config.env", "project.Makefile"):
        shutil.copy(ROOT / name, tmp_path)
    site = tmp_path / "site"
    for path in ("ChemicalEntity/index.html", "participates_in/index.html", "assets/style.css", ".nojekyll"):
        page = site / path
        page.parent.mkdir(parents=True, exist_ok=True)
        page.write_text(path)

    subprocess.run(
        ["make", "-f", str(ROOT / "Makefile"), "MKDOCS=true", "RUN=true", "mkd-gh-deploy-docs"],
        cwd=tmp_path,
        check=True,
    )

    for path in ("ChemicalEntity/index.html", "participates_in/index.html", "assets/style.css", ".nojekyll"):
        assert (site / path).read_text() == (site / "docs" / path).read_text()
    assert not (site / "docs" / "docs").exists()


def test_release_workflow_uses_mirrored_deployment():
    workflow = yaml.safe_load((ROOT / ".github/workflows/release-deploy-docs.yaml").read_text())
    steps = workflow["jobs"]["build-docs"]["steps"]
    assert any("make mkd-gh-deploy-docs" in step.get("run", "") for step in steps)
