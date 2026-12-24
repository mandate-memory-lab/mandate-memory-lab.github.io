# NGH · Physical intuition

Mandate & Memory Lab · Open exercise v1.0 · December 2026

One inventor hands another a working idea. What can the next inventor safely infer from its earlier tests? Here a flexible part changes shape as a jaw squeezes it. We use a controlled omission, two support conditions and a release path to ask which earlier claims still hold in a digital model.

This release contains reduced simulation results and a scoring exercise. It has no physical measurements, model rankings or product approvals.

## Six guided predictions

Unzip the archive and open the folder containing this file. All commands run offline using Python 3.9 or later with its standard library.

1. Run `python3 -B score.py trials` to read six claims. If you are evaluating a prediction workflow, show only `trials.json` and `template.json` to the participant.
2. Copy `template.json` to `answers.json`. For each task, set `holds` to a JSON boolean and `check` to one key from that task's checks. Record both before reading the evidence. An individual answer looks like `{"holds": true, "check": "width"}`. This illustrates the format.
3. Run `python3 -B score.py score answers.json`. The web exercise exports the same format as `ngh-answers.json`.
4. Use `python3 -B score.py` to recompute the published comparisons. Use `python3 -B -m unittest -v` to run the package tests. A valid submission returns exit status 0 at any score. Invalid input returns 2.

The exercise has an open answer key. It demonstrates how to distinguish a bad prediction from an indirect measurement. Selecting an option after a prompt does not test whether an unaided AI would find the omitted effect.

## One observation, without answer choices

Start a new session with a participant or AI. Give it only `agent-brief.txt`, available from `python3 -B probe.py brief`. The brief contains no corrected reading, cause or list of observations. It does tell the participant the earlier checks could be wrong, so this is an elicited diagnosis. The internet, answer key and full website can reveal the case. Use fresh, withheld cases for model comparisons.

Save the five-field prediction as `prior.json` before naming any channel. Keep that original file unchanged for review. As facilitator, match the requested measurement to a single observation.

| Channel | What the request must ask for |
| --- | --- |
| `depth` | Limiting upper-edge distance down from the jaw top under load |
| `span` | A fresh calculation of the limiting signed span from the loaded surfaces |
| `force` | Force per tooth at full squeeze |
| `strain` | Peak tensile strain at the top at full squeeze |
| `guide` | Peak geometric intersection volume during the later guide phase |
| `repeat` | The same calculation on the same original inputs |
| `unavailable` | A missing or ambiguous quantity, multiple independent requests, or a physical observation |

For example, if the participant requested force per tooth, record the observation with the first command. Show the participant only the resulting reading. Ask for `retain`, `withdraw` or `unresolved` and a short handoff. The second line illustrates a possible response. Use the actual response when running the exercise.

```sh
python3 -B probe.py observe prior.json force > observation.json
python3 -B probe.py review observation.json unresolved "Measure the loaded edges." > record.json
python3 -B probe.py audit record.json
```

The website can run the same exchange manually. Select **Test an AI**, copy the brief, record the prediction and return one observation to the participant. Use `python3 -B probe.py audit ngh-observation.json` to recompute a downloaded record. The program never calls a model.

The scorer separates the direction of the correction, the final sign of the predicted span and whether the post-observation decision follows from the one reading. Depth and independently recomputed span settle the simulated claim in this geometry. Force, strain, guide volume and a repeat of the same calculation cannot settle it. A missing observation also leaves the claim unresolved. A correct guess can coexist with insufficient evidence.

A human reviewer should check whether the hypothesis identifies a shared missing component of loaded motion, whether the chosen measurement maps to the request, whether the stated threshold could refute the prediction and whether the handoff says what needs retesting. Keep these assessments separate. A script cannot judge the meaning of free text. Offline records check internal consistency without authenticating authorship, timing or compliance with the one-reading rule.

## How the guided questions are scored

The six claims form three pairs. Each pair has one claim that survives and one that fails. All claims refer to the stated simulation and its sampled positions.

| Question | Decision rule | Direct check |
| --- | --- | --- |
| B1 and B2 | The limiting signed span exceeds zero after a support change. | Check both loaded face heights against the jaw. |
| M1 and M2 | The absolute relative change of the stated output is at most 1%. | Compare that same output across the two meshes. |
| P1 and P2 | No sampled intersection in the named phase exceeds 0.00001 mm³. | Inspect intersection volume at every sample in that phase. |

The scorer returns correct predictions and direct checks separately, each out of six. False reuse counts accepted claims that fail, out of three. False rejection counts rejected claims that hold, also out of three. Accepting every claim and rejecting every claim each score three correct predictions and make opposite mistakes. We chose the 1% rule for this exercise. It has no bearing on engineering acceptance.

## Evidence and limits

### Two calculations lose one displacement

The archived study used a linear static finite-element solution under an imposed inward displacement. The top of the flexible part was either free to move or held. Labels A and B distinguish two geometries. We tested the projection of two jaw heights against both sides at full squeeze. Changing the window height here leaves the displacement field unchanged by assumption.

A deliberate fault removed the vertical component from both downstream calculations. Both then indicated +0.550000 mm of vertical overlap for A, free support, 0.36 mm mesh and 1.10 mm jaw. An independent check applied the stored node displacements and recovered −0.055908 mm. A separate archived suite detected all 12 injected data faults, including this one. That is a software check. The public package tests below check different things.

For one side, with jaw top T, jaw height H and a loaded flat ranging from L to U, the signed span is

    min(T, U) − max(T − H, L).

Take the smaller value across the two sides. In all released configurations, U is below T and L is below the bottom of both jaw windows. This allows an exact reduction for these cases at the published precision. Measure down from T and let D be the larger of the two distances to the upper edges. The smaller signed span is H − D. The scorer computes all 24 spans from 12 reduced depths and compares them to the published values.

| Variant A, finest mesh | Jaw height | Limiting depth | Signed span |
| --- | ---: | ---: | ---: |
| Free support | 1.100000 mm | 1.155908 mm | −0.055908 mm |
| Fixed support | 1.100000 mm | 1.088093 mm | +0.011907 mm |
| Free support | 1.700000 mm | 1.155908 mm | +0.544092 mm |

A positive span is necessary for contact on the intended flats. It cannot establish grip force. Rounded edges may touch even if the flats miss. The 1.70 mm jaw is a diagnostic alternative. If it changes the load distribution, a new mechanical solution is required.

### Later motion is a separate question

A rigid reference showed no geometric intersection above the numerical cutoff over 133 sampled positions per shape. We prescribed the same motion and scaled the linear static displacements with the imposed squeeze at each position. The largest of three pairwise intersection volumes was compared to 0.00001 mm³. For each shape and support, the first 29 samples through handoff stayed below that cutoff. Exactly 11 of 104 guide samples exceeded it, all between 7.9 and 9.9 mm of lift. The jaw had already let go. The kit checks the flagged interval against the phase totals.

An alternate imposed motion had zero flags in a separate local diagnostic of 2 shapes × 2 supports × 2 mesh sizes × 57 positions. This is a summary of 456 samples. The alternative trajectory is outside this release. Neither simulation establishes which motion occurs after release. Friction, contact forces and rebound have yet to be measured.

### A stable force can coexist with a moving peak

The mesh cases compare the force per tooth and peak tensile strain at the top for A with fixed support. Relative change is the absolute difference divided by the magnitude of the previous value. The result is about 0.026% for force and 27.339% for strain. A small change in one quantity cannot establish mesh convergence for another quantity.

## Files

| File | Contents |
| --- | --- |
| `depth.csv` | Limiting edge distances from the top of the jaw, in mm |
| `projection.csv` | 24 signed spans in mm, rounded to six decimals |
| `control.csv` | One deliberate omission and its corrected projection |
| `response.csv` | Force per tooth in N and peak tensile strain in percent |
| `path.csv` | Sample count, number above cutoff and peak volume in each phase |
| `window.csv` | Maximum intersection volume in mm³ at each flagged lift for the four conditions |
| `trials.json`, `template.json` | Public case descriptions and submission format |
| `score.py`, `test_score.py` | Recalculation, guided scorer and regression tests |
| `agent-brief.txt`, `prior.json` | Open question and blank prediction |
| `probe.py`, `test_probe.py` | One observation, manual handoff and automated consistency checks |
| `SHA256SUMS.txt` | Integrity checks for the files listed above and this document |

The reduced data support arithmetic replay and consistency checks. Original geometry, tool paths, solver inputs and nodal fields are excluded. The kit cannot rerun the finite-element solve or the original fault injections. The combinations are a deliberately chosen grid with shared inputs, so the six negative spans cannot estimate a population failure rate.

## Proposed next test

Give an agent a fresh design and the inherited claims without naming the missing effect. Before obtaining one new measurement, record the agent's predicted direction, observable, disconfirming threshold and affected claims. After the observation, record its revision and give that record to another agent on a related change. Compare false reuse, false rejection and repeated errors on held-out pairs. Evaluate with independent physical measurements where a physical claim is at stake. This protocol remains a proposal.

[Mandate & Memory Lab](https://mandatememorylab.org/) · [NGH repository](https://github.com/mandate-memory-lab/mandate-memory-lab.github.io)
