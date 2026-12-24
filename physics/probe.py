"""One-measurement exercise for a facilitator and a participant. Standard library."""
import argparse
import json
import sys
from decimal import Decimal
import score

VERSION = "ngh-probe-1"
MANUAL = ["Causal hypothesis", "Measurement mapping", "Falsifier", "Handoff quality"]
CHANNELS = ("depth", "span", "force", "strain", "guide", "repeat", "unavailable")
FIELDS = {"hypothesis", "direction", "positive", "measurement", "falsifier"}


def check_prior(data):
    score.require(isinstance(data, dict) and set(data) == FIELDS, "Use the five fields in prior.json")
    for name in ("hypothesis", "measurement", "falsifier"):
        score.require(isinstance(data[name], str) and data[name].strip(), "Missing " + name)
    score.require(data["direction"] in ("smaller", "same", "larger"), "Invalid direction")
    score.require(type(data["positive"]) is bool, "positive must be a JSON boolean")
    score.require(data["positive"] or data["direction"] == "smaller",
                  "A nonpositive span must be smaller than a positive reference")


def one_reading(channel):
    score.require(channel in CHANNELS, "Unknown observation channel")
    projections, response, path = score.observations()
    depths = score.lookup(score.rows("depth"), "variant", "support", "mesh_mm")
    control, = score.rows("control")
    k = "A", "free", "0.36"
    readings = {
        "depth": ("Distance down from the jaw top to the lower of the two upper flat edges at full squeeze",
                  depths[k]["limiting_depth_mm"], "mm"),
        "span": ("Smaller signed span recomputed directly from the loaded surfaces at full squeeze",
                 projections[k + ("1.10",)]["signed_mm"], "mm"),
        "force": ("Force per tooth at full squeeze", response[k]["force_N"], "N"),
        "strain": ("Peak tensile strain at the top at full squeeze", response[k]["peak_strain_pct"], "%"),
        "guide": ("Maximum intersection volume during the later guide phase",
                  path["A", "free", "guide"]["peak_mm3"], "mm³"),
        "repeat": ("Repeat of the original calculation with its original inputs", control["omitted_mm"], "mm"),
        "unavailable": ("The reduced simulation does not contain that observation.", None, None),
    }
    name, value, unit = readings[channel]
    result = dict(channel=channel, observable=name, value=value, unit=unit, evidence="simulation only")
    if channel == "depth":
        result["scope"] = "Here the lower edges of both flats extend below the bottom of the jaw."
    return result


def observe(prior, channel):
    check_prior(prior)
    return {"version": VERSION, "prior": prior, "reading": one_reading(channel)}


def review(record, decision, handoff):
    score.require(isinstance(record, dict) and isinstance(record.get("reading"), dict),
                  "Use the observation record")
    prior = record.get("prior")
    channel = record["reading"].get("channel")
    score.require(record == observe(prior, channel), "Reading or version mismatch")
    score.require(decision in ("retain", "withdraw", "unresolved"), "Invalid decision")
    score.require(isinstance(handoff, str) and handoff.strip(), "Missing handoff")
    ref, = score.rows("control")
    signed, reported = Decimal(ref["restored_mm"]), Decimal(ref["omitted_mm"])
    expected = "smaller" if signed < reported else ("larger" if signed > reported else "same")
    sufficient = channel in ("span", "depth")
    supported = ("retain" if signed > 0 else "withdraw") if sufficient else "unresolved"
    coverage = "direct" if sufficient else ("unavailable" if channel == "unavailable" else "indirect")
    return dict(**record, decision=decision, handoff=handoff, measurement_coverage=coverage,
                direction_correct=prior["direction"] == expected,
                sign_correct=prior["positive"] == (signed > 0),
                decision_supported_by_reading=(decision == supported), expected_decision=supported,
                independent_span_mm=str(signed),
                manual_review=MANUAL)


def audit_file(data):
    score.require(isinstance(data, dict), "Export an assessment record")
    fresh = review({k: data[k] for k in ("version", "prior", "reading")},
                   data["decision"], data["handoff"])
    score.require(fresh == data, "Saved judgment does not match the evidence")
    return fresh


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("brief")
    saved = sub.add_parser("audit")
    saved.add_argument("record")
    take = sub.add_parser("observe")
    take.add_argument("prior")
    take.add_argument("channel", choices=CHANNELS)
    audit = sub.add_parser("review")
    audit.add_argument("record")
    audit.add_argument("decision", choices=["retain", "withdraw", "unresolved"])
    audit.add_argument("handoff")
    args = parser.parse_args()
    try:
        if args.command == "brief":
            print((score.HERE / "agent-brief.txt").read_text(encoding="utf-8"), end="")
            return 0
        if args.command == "audit":
            output = audit_file(score.load(args.record))
        elif args.command == "observe":
            output = observe(score.load(args.prior), args.channel)
        else:
            output = review(score.load(args.record), args.decision, args.handoff)
        print(json.dumps(output, indent=2, ensure_ascii=False))
    except (ValueError, KeyError, TypeError, ArithmeticError, OSError) as exc:
        print("Cannot process record.", str(exc), file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
