"""Golden test for the induced slot model of every class in biolink-model.yaml.

Guards refactors (mixin removal/inlining, is_a reshuffling, slot_usage moves)
against silently changing what classes actually expose: for every class, the
full set of induced slots - range (including any_of/exactly_one_of union
ranges), requiredness, subproperty_of, values_from, examples and description -
must match the committed snapshot exactly.

When a schema change is intentional, regenerate the snapshot and commit it
alongside the change, so the snapshot diff documents the semantic impact:

    uv run python tests/test_induced_slots.py --update
"""

import json
import os

from linkml_runtime import SchemaView

from _schema_cache import schema_view

HERE = os.path.dirname(__file__)
SNAPSHOT_PATH = os.path.join(HERE, "induced_slots_snapshot.json")


def build_snapshot(schema_path=None):
    """One compact line per induced slot, so git diffs pinpoint the change."""
    sv = schema_view() if schema_path is None else SchemaView(schema_path)
    out = {}
    for cname, c in sv.all_classes().items():
        entry = {
            "_class": (
                f"mixin={'Y' if c.mixin else 'N'} "
                f"abstract={'Y' if c.abstract else 'N'} "
                f"is_a={c.is_a or '-'}"
            )
        }
        for s in sv.class_induced_slots(cname):
            desc = " ".join((s.description or "").split()) or "-"
            # Union ranges: a slot's effective range can also be widened via
            # any_of / exactly_one_of expressions, so losing one silently
            # narrows what downstream data may use as a value.
            unions = []
            for label, group in (("any_of", s.any_of), ("exactly_one_of", s.exactly_one_of)):
                ranges = sorted(str(e.range) for e in (group or []) if e.range)
                if ranges:
                    unions.append(f"{label}({'|'.join(ranges)})")
            union = ",".join(unions) or "-"
            values_from = (
                ",".join(sorted(str(v) for v in s.values_from)) if s.values_from else "-"
            )
            examples = ",".join(sorted(e.value or "" for e in (s.examples or []))) or "-"
            entry[s.name] = (
                f"range={s.range} "
                f"union={union} "
                f"required={'Y' if s.required else 'N'} "
                f"multivalued={'Y' if s.multivalued else 'N'} "
                f"subproperty_of={s.subproperty_of or '-'} "
                f"values_from={values_from} "
                f"examples={examples} "
                f"desc={desc}"
            )
        out[cname] = entry
    return out


def encode(full):
    """Compact encoding: per-slot modal line stored once in 'slot_defaults';
    each class lists its slot names and only the lines that deviate."""
    from collections import Counter, defaultdict

    seen = defaultdict(Counter)
    for entry in full.values():
        for slot, line in entry.items():
            if slot != "_class":
                seen[slot][line] += 1
    defaults = {slot: c.most_common(1)[0][0] for slot, c in seen.items()}
    classes = {}
    for cname, entry in full.items():
        slots = sorted(s for s in entry if s != "_class")
        overrides = {s: entry[s] for s in slots if entry[s] != defaults[s]}
        classes[cname] = {"_class": entry["_class"], "slots": slots, "overrides": overrides}
    return {"slot_defaults": defaults, "classes": classes}


def decode(snapshot):
    full = {}
    defaults = snapshot["slot_defaults"]
    for cname, rec in snapshot["classes"].items():
        entry = {"_class": rec["_class"]}
        for s in rec["slots"]:
            entry[s] = rec["overrides"].get(s, defaults.get(s, "?"))
        full[cname] = entry
    return full


def test_induced_slots_match_snapshot():
    assert os.path.exists(SNAPSHOT_PATH), (
        f"missing {SNAPSHOT_PATH}; generate it with: "
        "uv run python tests/test_induced_slots.py --update"
    )
    with open(SNAPSHOT_PATH, encoding="utf-8") as f:
        expected = decode(json.load(f))
    actual = build_snapshot()

    problems = []
    for cname in sorted(set(expected) - set(actual)):
        problems.append(f"class removed: {cname!r}")
    for cname in sorted(set(actual) - set(expected)):
        problems.append(f"class added: {cname!r}")
    for cname in sorted(set(actual) & set(expected)):
        exp, act = expected[cname], actual[cname]
        for slot in sorted(set(exp) - set(act)):
            problems.append(f"{cname!r} lost slot {slot!r}")
        for slot in sorted(set(act) - set(exp)):
            problems.append(f"{cname!r} gained slot {slot!r}")
        for slot in sorted(set(act) & set(exp)):
            if exp[slot] != act[slot]:
                problems.append(
                    f"{cname!r} slot {slot!r} changed:\n"
                    f"      snapshot: {exp[slot]}\n"
                    f"      current:  {act[slot]}"
                )

    assert not problems, (
        "induced slot model differs from tests/induced_slots_snapshot.json "
        f"({len(problems)} difference(s)):\n  "
        + "\n  ".join(problems[:40])
        + ("\n  ..." if len(problems) > 40 else "")
        + "\nIf these changes are intentional, regenerate the snapshot with:\n"
        "  uv run python tests/test_induced_slots.py --update\n"
        "and commit it with your schema change."
    )


if __name__ == "__main__":
    import sys

    if "--update" in sys.argv:
        with open(SNAPSHOT_PATH, "w", encoding="utf-8") as f:
            json.dump(encode(build_snapshot()), f, indent=1, sort_keys=True)
            f.write("\n")
        print(f"wrote {SNAPSHOT_PATH}")
    else:
        print(__doc__)
