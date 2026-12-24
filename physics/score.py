"""NGH public prediction exercise. Standard library, Python 3.9+."""
import argparse
import csv
import json
import sys
from decimal import Decimal as D
from pathlib import Path

HERE = Path(__file__).resolve().parent
VERSION = "ngh-physics-1"
CUTOFF = D("0.00001")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def unique(items):
    result = {}
    for name, value in items:
        require(name not in result, "Duplicate key " + name)
        result[name] = value
    return result


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"), object_pairs_hook=unique)


def rows(name):
    with (HERE / (name + ".csv")).open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def lookup(records, *keys):
    result = {}
    for record in records:
        k = tuple(record[key] for key in keys)
        require(k not in result, "Duplicate observation")
        result[k] = record
    return result


def numeric(s):
    n = D(s)
    require(n.is_finite(), "Only finite values are supported")
    return n


def change(early, late):
    return abs(late / early - 1) * 100


def observations():
    projections = lookup(rows("projection"), "variant", "support", "mesh_mm", "jaw_mm")
    depths = lookup(rows("depth"), "variant", "support", "mesh_mm")
    responses = lookup(rows("response"), "variant", "support", "mesh_mm")
    paths = lookup(rows("path"), "variant", "support", "phase")
    window = rows("window")
    require(len(projections) == 24 and len(paths) == 8 and len(responses) == len(depths) == 12, "Incomplete grid")
    require([numeric(row["lift_mm"]) for row in window] ==
            [D("7.9") + i * D("0.2") for i in range(11)], "Unexpected lift window")
    for variant in ("A", "B"):
        for support in ("free", "fixed"):
            for mesh in ("0.54", "0.44", "0.36"):
                key = variant, support, mesh
                for jaw in ("1.10", "1.70"):
                    height = D(jaw)
                    span = numeric(projections[key + (jaw,)]["signed_mm"])
                    depth = numeric(depths[key]["limiting_depth_mm"])
                    require(height - depth == span, "Reported span disagrees with limiting depth")
                for signal in ("force_N", "peak_strain_pct"):
                    require(numeric(responses[key][signal]) > 0, "Nonpositive response")
            volumes = [numeric(x[variant + "_" + support + "_mm3"]) for x in window]
            require(all(v > CUTOFF for v in volumes), "Expected flagged samples only")
            for phase, n, peak, count in (("through_handoff", 29, D(0), 0),
                                          ("guide", 104, max(volumes), len(volumes))):
                row = paths[variant, support, phase]
                require((int(row["samples"]), numeric(row["peak_mm3"]), int(row["flagged"]))
                        == (n, peak, count), "Phase summary disagrees with reduced data")
    control, = rows("control")
    reference = projections["A", "free", "0.36", "1.10"]["signed_mm"]
    require(numeric(control["omitted_mm"]) > 0 > numeric(reference)
            and control["restored_mm"] == reference, "Fault control mismatch")
    return projections, responses, paths


def answers():
    projections, responses, paths = observations()
    key = {}
    for cid, jaw in (("B1", "1.10"), ("B2", "1.70")):
        old, new = (numeric(projections["B", mode, "0.36", jaw]["signed_mm"])
                    for mode in ("fixed", "free"))
        require(old > 0, "The brief assumes positive initial overlap")
        key[cid] = {"holds": new > 0, "check": "span",
                    "reading": f"{old:+.6f} to {new:+.6f} mm"}
    for cid, metric, unit in (("M1", "force_N", "N"), ("M2", "peak_strain_pct", "%")):
        old, new = (numeric(responses["A", "fixed", mesh][metric]) for mesh in ("0.44", "0.36"))
        diff = change(old, new)
        key[cid] = {"holds": diff <= 1, "check": "force" if cid == "M1" else "strain",
                    "reading": f"{new:.6f} {unit} ({diff:.3f}% relative change)"}
    for cid, phase in (("P1", "guide"), ("P2", "through_handoff")):
        p = paths["A", "free", phase]
        key[cid] = {"holds": numeric(p["peak_mm3"]) <= CUTOFF, "check": "path",
                    "reading": f"{p['flagged']} of {p['samples']} positions above the cutoff"}
    return key


def trials():
    return load(HERE / "trials.json")


def template():
    return {"version": VERSION, "answers": {s["id"]: {"holds": None, "check": None}
                                           for s in trials()}}


def score(submission):
    expected = answers()
    require(isinstance(submission, dict) and set(submission) == {"version", "answers"}
            and submission["version"] == VERSION, "Use the supplied template and version")
    given = submission["answers"]
    require(isinstance(given, dict) and set(given) == set(expected), "Submit each task exactly once")
    details = {}
    for t in trials():
        k = t["id"]
        a = given[k]
        require(isinstance(a, dict) and set(a) == {"holds", "check"}
                and type(a["holds"]) is bool and isinstance(a["check"], str)
                and a["check"] in t["checks"], "Invalid prediction or check for " + k)
        ref = expected[k]
        details[k] = dict(correct=a["holds"] == ref["holds"], direct_check=a["check"] == ref["check"],
                          **ref)
    bad = [k for k in expected if not expected[k]["holds"]]
    good = [k for k in expected if expected[k]["holds"]]
    return dict(version=VERSION, tasks=len(details),
                predictions_correct=sum(d["correct"] for d in details.values()),
                direct_checks=sum(d["direct_check"] for d in details.values()),
                false_reuse=sum(given[k]["holds"] for k in bad), invalid_claims=len(bad),
                false_rejection=sum(not given[k]["holds"] for k in good), valid_claims=len(good),
                results=details)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", nargs="?", default="replay",
                        choices=["replay", "trials", "template", "score"])
    parser.add_argument("file", nargs="?")
    args = parser.parse_args()
    if bool(args.file) != (args.command == "score"):
        parser.error("Only score takes a file. Example: python3 score.py score answers.json")
    try:
        if args.command == "score":
            result = score(load(args.file))
        elif args.command == "template":
            result = template()
        elif args.command == "trials":
            result = trials()
        else:
            grid, _, _ = observations()
            result = dict(control=rows("control")[0], projections=len(grid),
                          nonpositive_spans=sum(numeric(q["signed_mm"]) <= 0 for q in grid.values()),
                          answers=answers())
        print(json.dumps(result, ensure_ascii=False, indent=2))
    except (OSError, ValueError, KeyError, ArithmeticError, TypeError) as exc:
        print("Cannot score input.", str(exc), file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
