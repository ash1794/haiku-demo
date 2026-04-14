# RPI Framework Experiment: Contest Scoreboard

A live classroom demo comparing two AI-generated implementations of the same
project — built with the **same cheap model (Claude Haiku)**, but with and
without a structured Research → Plan → Implement pipeline.

---

## What's in this repo

```
haiku-demo/
├── README.md               ← you are here (analysis report)
├── trap.csv                ← shared demo input for the Penalty Trap test
├── raw-haiku/              ← Condition A: direct strong prompt → Haiku
│   ├── scoreboard.py       main entry point
│   ├── contest_utils.py    scoring logic
│   ├── test_scoreboard.py  17 tests
│   └── sample_submissions.csv
└── rpi-haiku/              ← Condition B: Sonnet (R+P) → Haiku (I)
    ├── main.py             CLI entry point
    ├── scoring.py          data models + scoring logic
    ├── requirements.txt
    ├── sample_data.csv
    ├── tests/
    │   └── test_scoring.py  27 tests
    └── docs/superpowers/
        ├── specs/           design specification (Sonnet output)
        └── plans/           step-by-step implementation plan (Sonnet output)
```

---

## How to run each version

**RAW Haiku**
```bash
cd raw-haiku
python scoreboard.py sample_submissions.csv
python test_scoreboard.py   # run tests
```

**RPI Haiku**
```bash
cd rpi-haiku
pip install -r requirements.txt
python main.py sample_data.csv
pytest tests/                # run tests
```

---

## The Demo Test Cases

### Penalty Trap (the critical one)

`trap.csv` is included at the repo root. Run both versions against it:

```bash
cd raw-haiku  && python scoreboard.py ../trap.csv
cd ../rpi-haiku && python main.py ../trap.csv
```

**Correct penalty:** `30 + (2 × 20) = 70` (WAs before AC only; post-AC WA ignored)

- RAW Haiku: `90` — wrong
- RPI Haiku: `70` — correct

### Zero-Solve Display

```csv
username,problem_id,timestamp,verdict
alice,A,10,AC
bob,A,20,WA
```

Both versions show bob on the leaderboard (no crash, no exclusion), but their
handling differs — see the full analysis below.

---

## Full Analysis Report

---

# RPI Framework Experiment: Contest Scoreboard
## RAW Haiku vs. RPI Haiku — Comprehensive Comparison Report

**Hypothesis:** Same cheapest implementation model (Claude Haiku), better planning
phase → materially better code quality and edge-case handling.

**Result: Confirmed.**

---

## The Setup

Both projects implement an identical task: a Python CLI that reads contest
submission CSVs and outputs an ICPC-style ranked leaderboard.

| | RAW Haiku | RPI Haiku |
|---|---|---|
| Implementation model | Claude Haiku | Claude Haiku |
| Planning | Direct strong prompt | Research (Sonnet) → Plan (Sonnet) → Implement (Haiku) |
| Files produced | `scoreboard.py`, `contest_utils.py`, `test_scoreboard.py`, `sample_submissions.csv` | `main.py`, `scoring.py`, `tests/test_scoring.py`, `sample_data.csv`, `requirements.txt`, design spec + implementation plan |

---

## Test Results

Both test suites pass 100%.

| | RAW Haiku | RPI Haiku |
|---|---|---|
| Test count | **17** | **27** |
| Test framework | Custom runner (manual `assert`) | `pytest` with fixtures (`tmp_path`, `capsys`) |

---

## Edge Case Handling: Side-by-Side

| Edge Case | RAW Haiku | RPI Haiku |
|---|---|---|
| **WA submitted after first AC** | **Counts it — incorrect penalty** | Explicitly excluded; dedicated test |
| Invalid timestamp in CSV row | Raises `ValueError`, aborts entire run | Skips row, prints warning, continues |
| Invalid verdict in CSV row | Raises `ValueError`, aborts entire run | Skips row, prints warning, continues |
| Extra columns in CSV | **Rejects file** (exact column match) | Silently ignored (subset check) |
| Out-of-order timestamps | Not handled — relies on insertion order | **Sorts by timestamp** before processing; tested |
| WA after first AC not counted | Not tested | `test_compute_wa_after_ac_not_counted` |
| Multiple ACs on same problem | First AC wins (correct) | First AC wins; timestamp-sort guarantees it |
| Negative timestamp | Validates, raises | Not validated (not needed when row-skip is the policy) |
| All-WA participant | Handled, appears with rank | Handled, dedicated test |
| Empty CSV | Handled | Handled |

### The Critical Bug in RAW Haiku

`raw-haiku/contest_utils.py`, line 133:

```python
elif verdict == 'WA':
    scores[username]['problems'][problem]['wa_count'] += 1
```

There is no guard checking whether the problem was already solved. If a
contestant re-submits a WA after their AC (e.g., accidental re-submission),
this code counts it as a penalty. The correct ICPC rule is: ignore everything
after the first AC.

RPI Haiku handles this correctly (`scoring.py`, lines 93–95):

```python
if sub.verdict == "WA" and ac_time is None:
    wa_count += 1
elif sub.verdict == "AC" and ac_time is None:
    ac_time = sub.timestamp
# Ignore anything after first AC
```

**Demo test case** (the "Penalty Trap"):

```csv
username,problem_id,timestamp,verdict
alice,A,10,WA
alice,A,20,WA
alice,A,30,AC
alice,A,40,WA
```

- Correct penalty: `30 + (2 × 20) = 70` (two WAs before AC, ignore post-AC WA)
- RAW Haiku result: `30 + (3 × 20) = 90` — wrong
- RPI Haiku result: `70` — correct

---

## Architecture and Code Quality

| Dimension | RAW Haiku | RPI Haiku |
|---|---|---|
| Data model | Plain dicts (`{'ac_time': None, 'wa_count': 0}`) | **Typed dataclasses** (`Submission`, `ProblemResult`, `Participant`) |
| CLI argument parsing | Manual `sys.argv` indexing | `argparse` with `--output` flag, auto-generated `--help` |
| Output format | Custom fixed-width string alignment | `tabulate` with `github` style (consistent, no alignment bugs) |
| Problem detail display | Problem IDs only (`A, B, C`) | **Time + penalty per problem** (`A(45) B(100+20) C(60)`) |
| File encoding | Not specified | Explicit `encoding="utf-8"` |
| Type annotations | Partial (`Dict`, `List`, `Tuple` from typing) | Full modern syntax (`list[Submission]`, `dict[str, ProblemResult]`) |
| Dependencies | stdlib only | `tabulate` (declared in `requirements.txt`) |

---

## Sample Data Quality

| | RAW Haiku | RPI Haiku |
|---|---|---|
| Participants | 9 | 6 |
| Edge cases documented | No | Yes — table of expected rankings with notes |
| Covers out-of-order timestamps | No | Yes (eve's duplicate AC) |
| Covers post-AC WA | No | Yes (implicit in data design) |
| Covers penalty tiebreak | Yes | Yes |
| Covers alphabetical tiebreak | Yes | Yes (eve vs. frank, same solved and penalty) |

---

## Experiment Plan vs. Actual Results

The experiment plan predicted 7 likely gaps in the baseline. Final verdict:

| Prediction | Result |
|---|---|
| WA-after-AC penalty bug in baseline | **Confirmed** — real correctness bug |
| Problem detail column shallow in baseline | **Confirmed** |
| File structure arbitrary in baseline | **Confirmed** |
| Silent assumptions throughout baseline | **Confirmed** |
| Multiple-AC handling incorrect in baseline | Not confirmed — baseline got lucky |
| RPI handles out-of-order timestamps | **Confirmed** (bonus: not even in the plan) |
| RPI 4th tiebreaker (earliest AC time) | **Not implemented** — Haiku dropped it |
| RPI file structure (4–5 files) | **Not implemented** — Haiku consolidated to 2 |
| RPI `rank=None` for zero-solve participants | **Not implemented** — Haiku assigned real ranks |

### What the Deviations Tell Us

The RPI version is clearly better, but Haiku didn't implement the plan perfectly.
It dropped the 4th tiebreaker, the `rank=None` zero-solve behavior, and the
multi-file structure — all specified in the plan — without warning.

This is actually a stronger teaching point: the RPI version's failures are
**traceable** (plan says X, code does Y, easy to find and fix). The baseline's
failures are **silent** (code does X, you don't know until you hit the specific
input). The difference is not just output quality — it's debuggability and trust.

---

## The Core Lesson

> "Both prompts used Haiku. One produced code that's correct by luck.
> The other produced code that's correct by design. Which one would you trust
> in production? Which one can you debug when something goes wrong?"

The research and planning phase forced the model to reason about *what could go
wrong* before writing any code. That is where the post-AC WA bug was prevented,
out-of-order timestamp handling was mandated, and row-level skip-vs-abort policy
was resolved. The raw version invented these behaviors on the fly, and got one of
them wrong.

**Quantitative summary:** 27 tests vs. 17 · one correctness bug in baseline ·
richer output format · more robust CSV parsing · better data architecture —
all from the same underlying implementation model.
