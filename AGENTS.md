# AGENTS.md for biolink-model

A LinkML schema repository: the Biolink data model (entities, associations, predicates) plus all derived artifacts (Python, JSON-Schema, OWL, SHACL, ShEx, Protobuf, JSON-LD, prefix map).

## Toolchain

- Uses `uv` (never `pip`). `uv sync` installs; `uv run <cmd>` runs things. `Makefile` targets wrap `uv run` for you.
- `linkml` is pinned to **`==1.12.1`** in `pyproject.toml` (the `scripts` extra and the `dev` dependency-group); `uv.lock` fixes the `linkml-runtime` used for generation. Do not bump casually, and **never downgrade** — generation output depends on the exact version, and `push-main-regenerate-artifacts` auto-commits whatever the locked versions produce. A mismatch silently rewrites every artifact under `project/` and `src/biolink_model/datamodel/` (including semantic changes such as `predicate` enums collapsing to `Literal[...]`) while `make test` still passes.
- `linkml-runtime` in `dependencies` is deliberately a **range** (`>=1.12.1,<2`), not a pin — it is published metadata, and an exact pin there blocks downstream projects from upgrading. The floor is the version that generated the shipped `model.py`; raise it when artifacts are regenerated with a newer linkml. Watch dependabot here: its linkml bump for 1.12.1 (#1844) silently replaced this range with `linkml==1.12.1` in core `dependencies`, which had to be reverted.
- The two `linkml` pins (`scripts` extra and `dev` group) must move together. The dev-group pin is not redundant — `linkml` is not a core dependency, so without it `uv sync` resolves `linkml` by backtracking, which is nondeterministic.
- Python `>=3.11.5` (CI tests the min/max bounds, 3.11 and 3.14; the `.5` floor is what lets uv.lock drop the vulnerable old-Python soupsieve/dnspython forks and the audit ignores). Default branch is `master`.

## Source of truth vs. derived files (critical)

- **Edit the root files:** `biolink-model.yaml` (hyphenated) and `attributes.yaml`. The schema does `imports: [linkml:types, attributes]`, so `attributes.yaml` must sit next to it.
- **Never edit** the copies at `src/biolink_model/schema/biolink_model.yaml` + `src/biolink_model/schema/attributes.yaml`. The build regenerates them by copying the root files in (note the hyphen→underscore rename).
- **Never edit** anything under `project/`, `docs/`, or `src/biolink_model/datamodel/` (e.g. `model.py`) — all derived. The `push-main-regenerate-artifacts` workflow re-derives `project/*` and `src/*` on push to `master`.

The build copies the root schema because `about.yaml` → `source_schema_path` is `src/biolink_model/schema/biolink_model.yaml` (read via `utils/get-value.sh`), so every generate/test/lint target first does that `cp`.

## Common commands

```
make help            # list targets
make test            # full local check = gen-project + pytest + linkml-lint + codespell
make gen-project     # regenerate all project/ artifacts + Python datamodel
make lint            # linkml-lint only (auto-copies schema first)
make test-python     # pytest only (auto-copies schema first)
make testdoc         # build docs + local mkdocs server
```

- Running `pytest` directly will test a **stale** schema unless you first copy the root yaml in. Prefer `make test-python` / `make lint` / `make test` — they copy automatically.
- `make tests` (plural) and `tox.ini` are stale/broken (typo `biolink_model.yamlO`; tox targets py38/39). Ignore them; use `make test`.
- yamllint is **not** part of `make test`. CI runs it separately:
  `uv run yamllint -c .yamllint-config biolink-model.yaml` (line-length max 200, enforced on PRs).
- A single test: `uv run pytest tests/test_data.py` (after `cp biolink-model.yaml src/biolink_model/schema/biolink_model.yaml`). Main schema class for examples is `Entity`.

## CI verification (mirrors these locally)

PRs run four workflows, split so nothing runs twice:

- `pr-verify-pull-request` ("Run tests"): `make test-schema test-python lint` on Python 3.11, `make test-python lint` on 3.14 (gen-project output doesn't vary by interpreter, so it runs once). Required checks on master: `build (3.11)` and `build (3.14)`.
- `pr-codespell`: the only CI codespell run (locally it's still part of `make test`).
- `pr-validate-biolink-yaml`: the only CI yamllint run (required check `validate-yaml`).
- `pr-check-dependencies`: only when `pyproject.toml`/`uv.lock` change — rebuilds `uv.lock` from scratch and smoke-imports the datamodel, so keep version ranges sane in `pyproject.toml`. It no longer re-runs the test suite.

Running the full `make test` locally is still the superset of all of these except yamllint.

## Schema-editing conventions

- Add meaningful `description:` to every class/slot/enum/type.
- For polymorphic classes, mark the discriminator slot `type_designator: true`.
- Map to existing standards where appropriate (e.g. `dcterms`, OBO ontologies).
- **Never guess OBO/ontology term IDs.** Look them up via the OLS API first.
- linkml-lint runs with `.linkmllint.yaml` which disables `standard_naming`, `canonical_prefixes`, and `recommended` — so those won't block, but don't rely on them catching issues.

## Note

This file is the single source of truth. `CLAUDE.md` and `.github/copilot-instructions.md` are symlinks to it, so edit only `AGENTS.md`.

There is no `justfile` in this repo — earlier copies of these instructions said "justfile" where they meant `Makefile`.
