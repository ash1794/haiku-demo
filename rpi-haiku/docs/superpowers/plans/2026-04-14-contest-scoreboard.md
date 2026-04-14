# Contest Scoreboard Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a Python CLI tool that reads contest submissions from a CSV, computes ICPC-style rankings, and outputs a formatted leaderboard to terminal and file.

**Architecture:** Two modules — `scoring.py` owns all data models and logic (parsing, scoring, ranking, formatting); `main.py` owns the CLI and orchestration. `tabulate` renders an identical ASCII table for both terminal output and file save.

**Tech Stack:** Python 3.10+, `tabulate`, `argparse`, `dataclasses`, `csv` (stdlib)

---

## File Map

| File | Role |
|------|------|
| `requirements.txt` | Single dependency: `tabulate` |
| `scoring.py` | Dataclasses + parse_csv, compute_participants, rank_participants, format_problem_detail, build_table |
| `main.py` | argparse CLI, orchestration, error exit |
| `tests/test_scoring.py` | All unit tests for scoring.py |
| `sample_data.csv` | Test fixture covering all edge cases |

---

## Task 1: Project scaffolding

**Files:**
- Create: `requirements.txt`
- Create: `tests/__init__.py`

- [ ] **Step 1: Create requirements.txt**

```
tabulate
```

- [ ] **Step 2: Install dependencies**

```bash
pip install -r requirements.txt
```

Expected: `Successfully installed tabulate-x.x.x` (or "already satisfied")

- [ ] **Step 3: Create tests package**

Create `tests/__init__.py` as an empty file.

- [ ] **Step 4: Commit**

```bash
git init
git add requirements.txt tests/__init__.py
git commit -m "chore: project scaffolding"
```

---

## Task 2: Data models

**Files:**
- Create: `scoring.py`

- [ ] **Step 1: Write scoring.py with dataclasses and constants**

```python
# scoring.py
from __future__ import annotations

import csv
from collections import defaultdict
from dataclasses import dataclass, field

from tabulate import tabulate

REQUIRED_COLUMNS = {"username", "problem_id", "timestamp", "verdict"}
VALID_VERDICTS = {"AC", "WA"}
WA_PENALTY = 20


@dataclass
class Submission:
    username: str
    problem_id: str
    timestamp: int
    verdict: str  # "AC" or "WA"


@dataclass
class ProblemResult:
    ac_time: int   # minutes at which the problem was accepted
    wa_count: int  # number of WA submissions before the AC


@dataclass
class Participant:
    username: str
    solved: int
    penalty: int
    problems: dict[str, ProblemResult] = field(default_factory=dict)
```

- [ ] **Step 2: Verify Python can import the module**

```bash
python -c "from scoring import Submission, ProblemResult, Participant; print('OK')"
```

Expected: `OK`

- [ ] **Step 3: Commit**

```bash
git add scoring.py
git commit -m "feat: add data models (Submission, ProblemResult, Participant)"
```

---

## Task 3: parse_csv (TDD)

**Files:**
- Modify: `scoring.py` — add `parse_csv`
- Create: `tests/test_scoring.py`

- [ ] **Step 1: Write failing tests for parse_csv**

```python
# tests/test_scoring.py
import pytest
from scoring import Submission, ProblemResult, Participant, parse_csv


# ── parse_csv ──────────────────────────────────────────────────────────────

def test_parse_csv_valid_rows(tmp_path):
    csv_file = tmp_path / "subs.csv"
    csv_file.write_text(
        "username,problem_id,timestamp,verdict\n"
        "alice,A,45,AC\n"
        "alice,B,100,WA\n"
    )
    result = parse_csv(str(csv_file))
    assert len(result) == 2
    assert result[0] == Submission("alice", "A", 45, "AC")
    assert result[1] == Submission("alice", "B", 100, "WA")


def test_parse_csv_empty_returns_empty(tmp_path):
    csv_file = tmp_path / "empty.csv"
    csv_file.write_text("username,problem_id,timestamp,verdict\n")
    assert parse_csv(str(csv_file)) == []


def test_parse_csv_missing_column_raises(tmp_path):
    csv_file = tmp_path / "bad.csv"
    csv_file.write_text("username,problem_id,timestamp\nalice,A,45\n")
    with pytest.raises(ValueError, match="verdict"):
        parse_csv(str(csv_file))


def test_parse_csv_skips_invalid_timestamp(tmp_path, capsys):
    csv_file = tmp_path / "subs.csv"
    csv_file.write_text(
        "username,problem_id,timestamp,verdict\n"
        "alice,A,notanumber,AC\n"
        "bob,B,50,WA\n"
    )
    result = parse_csv(str(csv_file))
    assert len(result) == 1
    assert result[0].username == "bob"
    captured = capsys.readouterr()
    assert "Warning" in captured.out
    assert "row 2" in captured.out


def test_parse_csv_skips_invalid_verdict(tmp_path, capsys):
    csv_file = tmp_path / "subs.csv"
    csv_file.write_text(
        "username,problem_id,timestamp,verdict\n"
        "alice,A,45,TLE\n"
        "bob,B,50,AC\n"
    )
    result = parse_csv(str(csv_file))
    assert len(result) == 1
    assert result[0].username == "bob"
    captured = capsys.readouterr()
    assert "Warning" in captured.out
    assert "row 2" in captured.out


def test_parse_csv_file_not_found():
    with pytest.raises(FileNotFoundError):
        parse_csv("/nonexistent/path/file.csv")


def test_parse_csv_extra_columns_ignored(tmp_path):
    csv_file = tmp_path / "subs.csv"
    csv_file.write_text(
        "username,problem_id,timestamp,verdict,language\n"
        "alice,A,45,AC,Python\n"
    )
    result = parse_csv(str(csv_file))
    assert len(result) == 1
    assert result[0] == Submission("alice", "A", 45, "AC")
```

- [ ] **Step 2: Run tests to confirm they fail**

```bash
pytest tests/test_scoring.py -v -k "parse_csv"
```

Expected: All 7 tests FAIL with `ImportError` or `AttributeError` (parse_csv not defined yet)

- [ ] **Step 3: Implement parse_csv in scoring.py**

Add after the dataclass definitions:

```python
def parse_csv(filepath: str) -> list[Submission]:
    """Read and validate a submissions CSV. Skips malformed rows with warnings."""
    with open(filepath, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames is None:
            return []

        missing = REQUIRED_COLUMNS - set(reader.fieldnames)
        if missing:
            raise ValueError(f"Missing required columns: {', '.join(sorted(missing))}")

        submissions: list[Submission] = []
        for row_num, row in enumerate(reader, start=2):  # row 1 is header
            timestamp_raw = row["timestamp"].strip()
            verdict = row["verdict"].strip()
            username = row["username"].strip()
            problem_id = row["problem_id"].strip()

            try:
                timestamp = int(timestamp_raw)
            except ValueError:
                print(f"Warning: row {row_num} skipped — invalid timestamp: {timestamp_raw!r}")
                continue

            if verdict not in VALID_VERDICTS:
                print(f"Warning: row {row_num} skipped — invalid verdict: {verdict!r}")
                continue

            submissions.append(Submission(
                username=username,
                problem_id=problem_id,
                timestamp=timestamp,
                verdict=verdict,
            ))

    return submissions
```

- [ ] **Step 4: Run tests to confirm they pass**

```bash
pytest tests/test_scoring.py -v -k "parse_csv"
```

Expected: All 7 tests PASS

- [ ] **Step 5: Commit**

```bash
git add scoring.py tests/test_scoring.py
git commit -m "feat: implement parse_csv with validation and row-level error handling"
```

---

## Task 4: compute_participants (TDD)

**Files:**
- Modify: `scoring.py` — add `compute_participants`
- Modify: `tests/test_scoring.py` — add compute_participants tests

- [ ] **Step 1: Write failing tests for compute_participants**

Append to `tests/test_scoring.py`:

```python
# ── compute_participants ───────────────────────────────────────────────────

from scoring import compute_participants


def test_compute_single_ac():
    subs = [Submission("alice", "A", 45, "AC")]
    participants = compute_participants(subs)
    assert len(participants) == 1
    p = participants[0]
    assert p.username == "alice"
    assert p.solved == 1
    assert p.penalty == 45
    assert p.problems["A"] == ProblemResult(ac_time=45, wa_count=0)


def test_compute_wa_before_ac_adds_penalty():
    subs = [
        Submission("alice", "A", 30, "WA"),
        Submission("alice", "A", 30, "WA"),
        Submission("alice", "A", 60, "AC"),
    ]
    p = compute_participants(subs)[0]
    assert p.solved == 1
    assert p.penalty == 100  # 60 + 2*20
    assert p.problems["A"] == ProblemResult(ac_time=60, wa_count=2)


def test_compute_only_wa_gives_zero_solved():
    subs = [Submission("alice", "A", 30, "WA")]
    p = compute_participants(subs)[0]
    assert p.solved == 0
    assert p.penalty == 0
    assert p.problems == {}


def test_compute_multiple_ac_takes_first():
    subs = [
        Submission("alice", "A", 45, "AC"),
        Submission("alice", "A", 60, "AC"),
    ]
    p = compute_participants(subs)[0]
    assert p.solved == 1
    assert p.problems["A"].ac_time == 45


def test_compute_wa_after_ac_not_counted():
    subs = [
        Submission("alice", "A", 45, "AC"),
        Submission("alice", "A", 60, "WA"),
    ]
    p = compute_participants(subs)[0]
    assert p.problems["A"].wa_count == 0
    assert p.penalty == 45


def test_compute_multiple_problems_sum_penalty():
    subs = [
        Submission("alice", "A", 45, "AC"),
        Submission("alice", "B", 30, "WA"),
        Submission("alice", "B", 80, "AC"),
    ]
    p = compute_participants(subs)[0]
    assert p.solved == 2
    assert p.penalty == 145  # 45 + (80 + 20)


def test_compute_out_of_order_timestamps():
    # Submissions out of CSV order — should sort by timestamp
    subs = [
        Submission("alice", "A", 60, "AC"),
        Submission("alice", "A", 30, "WA"),
    ]
    p = compute_participants(subs)[0]
    # WA at 30, AC at 60 → wa_count=1, ac_time=60
    assert p.problems["A"] == ProblemResult(ac_time=60, wa_count=1)
    assert p.penalty == 80  # 60 + 20


def test_compute_multiple_participants():
    subs = [
        Submission("alice", "A", 45, "AC"),
        Submission("bob", "A", 60, "AC"),
    ]
    participants = compute_participants(subs)
    usernames = {p.username for p in participants}
    assert usernames == {"alice", "bob"}
```

- [ ] **Step 2: Run tests to confirm they fail**

```bash
pytest tests/test_scoring.py -v -k "compute"
```

Expected: All 8 tests FAIL (`ImportError` — compute_participants not defined yet)

- [ ] **Step 3: Implement compute_participants in scoring.py**

Add after `parse_csv`:

```python
def compute_participants(submissions: list[Submission]) -> list[Participant]:
    """Compute per-participant solved count and penalty from raw submissions."""
    user_problems: dict[str, dict[str, list[Submission]]] = defaultdict(
        lambda: defaultdict(list)
    )
    for sub in submissions:
        user_problems[sub.username][sub.problem_id].append(sub)

    participants: list[Participant] = []
    for username, problems in user_problems.items():
        problem_results: dict[str, ProblemResult] = {}

        for problem_id, subs in problems.items():
            subs_sorted = sorted(subs, key=lambda s: s.timestamp)
            wa_count = 0
            ac_time: int | None = None

            for sub in subs_sorted:
                if sub.verdict == "WA" and ac_time is None:
                    wa_count += 1
                elif sub.verdict == "AC" and ac_time is None:
                    ac_time = sub.timestamp
                # Ignore anything after first AC

            if ac_time is not None:
                problem_results[problem_id] = ProblemResult(
                    ac_time=ac_time, wa_count=wa_count
                )

        solved = len(problem_results)
        penalty = sum(
            r.ac_time + WA_PENALTY * r.wa_count for r in problem_results.values()
        )
        participants.append(Participant(
            username=username,
            solved=solved,
            penalty=penalty,
            problems=problem_results,
        ))

    return participants
```

- [ ] **Step 4: Run tests to confirm they pass**

```bash
pytest tests/test_scoring.py -v -k "compute"
```

Expected: All 8 tests PASS

- [ ] **Step 5: Commit**

```bash
git add scoring.py tests/test_scoring.py
git commit -m "feat: implement compute_participants with WA/AC scoring logic"
```

---

## Task 5: rank_participants, format_problem_detail, build_table (TDD)

**Files:**
- Modify: `scoring.py` — add remaining three functions
- Modify: `tests/test_scoring.py` — add tests for all three

- [ ] **Step 1: Write failing tests**

Append to `tests/test_scoring.py`:

```python
# ── rank_participants ──────────────────────────────────────────────────────

from scoring import rank_participants, format_problem_detail, build_table


def _p(username: str, solved: int, penalty: int) -> Participant:
    return Participant(username=username, solved=solved, penalty=penalty)


def test_rank_by_solved_descending():
    ranked = rank_participants([
        _p("bob", 1, 50),
        _p("alice", 3, 200),
        _p("charlie", 2, 100),
    ])
    assert [p.username for p in ranked] == ["alice", "charlie", "bob"]


def test_rank_tiebreak_by_penalty():
    ranked = rank_participants([
        _p("bob", 2, 150),
        _p("alice", 2, 100),
    ])
    assert ranked[0].username == "alice"


def test_rank_tiebreak_by_username():
    ranked = rank_participants([
        _p("charlie", 2, 100),
        _p("alice", 2, 100),
        _p("bob", 2, 100),
    ])
    assert [p.username for p in ranked] == ["alice", "bob", "charlie"]


def test_rank_zero_solved_last():
    ranked = rank_participants([
        _p("alice", 0, 0),
        _p("bob", 2, 100),
    ])
    assert ranked[0].username == "bob"
    assert ranked[1].username == "alice"


# ── format_problem_detail ──────────────────────────────────────────────────

def test_format_no_wa():
    assert format_problem_detail("A", ProblemResult(ac_time=45, wa_count=0)) == "A(45)"


def test_format_one_wa():
    assert format_problem_detail("B", ProblemResult(ac_time=100, wa_count=1)) == "B(100+20)"


def test_format_multiple_wa():
    assert format_problem_detail("C", ProblemResult(ac_time=120, wa_count=3)) == "C(120+60)"


# ── build_table ────────────────────────────────────────────────────────────

def test_build_table_headers_present():
    p = Participant("alice", solved=1, penalty=45, problems={"A": ProblemResult(45, 0)})
    table = build_table([p])
    for header in ["Rank", "Username", "Solved", "Penalty", "Problems"]:
        assert header in table


def test_build_table_row_data():
    p = Participant("alice", solved=1, penalty=45, problems={"A": ProblemResult(45, 0)})
    table = build_table([p])
    assert "alice" in table
    assert "A(45)" in table


def test_build_table_problems_sorted_lexicographically():
    p = Participant("alice", solved=2, penalty=145, problems={
        "B": ProblemResult(80, 1),
        "A": ProblemResult(45, 0),
    })
    table = build_table([p])
    assert table.index("A(45)") < table.index("B(80+20)")


def test_build_table_zero_solved_empty_problems_col():
    p = Participant("diana", solved=0, penalty=0, problems={})
    table = build_table([p])
    assert "diana" in table
    # Rank 1 is present
    assert "1" in table


def test_build_table_rank_numbers():
    participants = [
        Participant("alice", solved=2, penalty=100, problems={"A": ProblemResult(50, 0), "B": ProblemResult(50, 0)}),
        Participant("bob", solved=1, penalty=60, problems={"A": ProblemResult(60, 0)}),
    ]
    table = build_table(participants)
    lines = table.split("\n")
    # alice is rank 1, bob is rank 2
    alice_line = next(l for l in lines if "alice" in l)
    bob_line = next(l for l in lines if "bob" in l)
    assert "1" in alice_line
    assert "2" in bob_line
```

- [ ] **Step 2: Run tests to confirm they fail**

```bash
pytest tests/test_scoring.py -v -k "rank or format or build_table"
```

Expected: All 12 tests FAIL

- [ ] **Step 3: Implement rank_participants, format_problem_detail, build_table in scoring.py**

Add after `compute_participants`:

```python
def rank_participants(participants: list[Participant]) -> list[Participant]:
    """Sort participants: most solved first, then lowest penalty, then alphabetical."""
    return sorted(participants, key=lambda p: (-p.solved, p.penalty, p.username))


def format_problem_detail(problem_id: str, result: ProblemResult) -> str:
    """Format a single solved problem as 'A(45)' or 'B(100+20)'."""
    if result.wa_count == 0:
        return f"{problem_id}({result.ac_time})"
    return f"{problem_id}({result.ac_time}+{result.wa_count * WA_PENALTY})"


def build_table(ranked: list[Participant]) -> str:
    """Render ranked participants as a pipe-style ASCII table."""
    rows = []
    for rank, participant in enumerate(ranked, start=1):
        problem_details = " ".join(
            format_problem_detail(pid, result)
            for pid, result in sorted(participant.problems.items())
        )
        rows.append([
            rank,
            participant.username,
            participant.solved,
            participant.penalty,
            problem_details,
        ])
    headers = ["Rank", "Username", "Solved", "Penalty", "Problems"]
    return tabulate(rows, headers=headers, tablefmt="github")
```

- [ ] **Step 4: Run all tests to confirm they pass**

```bash
pytest tests/test_scoring.py -v
```

Expected: All tests PASS

- [ ] **Step 5: Commit**

```bash
git add scoring.py tests/test_scoring.py
git commit -m "feat: implement rank_participants, format_problem_detail, build_table"
```

---

## Task 6: main.py CLI

**Files:**
- Create: `main.py`

- [ ] **Step 1: Write main.py**

```python
# main.py
import argparse
import sys

from scoring import build_table, compute_participants, parse_csv, rank_participants


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate a contest scoreboard from a CSV of submissions."
    )
    parser.add_argument("input", help="Path to submissions CSV file")
    parser.add_argument(
        "--output",
        default="scoreboard.txt",
        help="Output file path (default: scoreboard.txt)",
    )
    args = parser.parse_args()

    try:
        submissions = parse_csv(args.input)
    except FileNotFoundError:
        print(f"Error: file not found: {args.input}", file=sys.stderr)
        sys.exit(1)
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(1)

    if not submissions:
        output = "No submissions found."
    else:
        participants = compute_participants(submissions)
        ranked = rank_participants(participants)
        output = build_table(ranked)

    print(output)

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(output)
        f.write("\n")

    print(f"\nScoreboard saved to {args.output}")


if __name__ == "__main__":
    main()
```

- [ ] **Step 2: Verify --help works**

```bash
python main.py --help
```

Expected output:
```
usage: main.py [-h] [--output OUTPUT] input

Generate a contest scoreboard from a CSV of submissions.
...
```

- [ ] **Step 3: Verify error on missing file**

```bash
python main.py nonexistent.csv
echo "Exit code: $?"
```

Expected:
```
Error: file not found: nonexistent.csv
Exit code: 1
```

- [ ] **Step 4: Commit**

```bash
git add main.py
git commit -m "feat: add main.py CLI with argparse and error handling"
```

---

## Task 7: Sample data and end-to-end validation

**Files:**
- Create: `sample_data.csv`

- [ ] **Step 1: Create sample_data.csv**

This fixture covers: multiple problems with WAs, all-WA participant, penalty tiebreak, username tiebreak, duplicate AC (only first counts), and submissions out of timestamp order in the file.

```csv
username,problem_id,timestamp,verdict
alice,A,45,AC
alice,B,30,WA
alice,B,100,AC
alice,C,60,AC
bob,A,55,AC
bob,B,120,AC
bob,C,40,WA
bob,C,40,WA
bob,C,80,AC
charlie,C,30,WA
charlie,C,75,AC
diana,A,20,WA
diana,A,50,WA
diana,A,90,WA
eve,A,45,AC
eve,A,50,AC
eve,B,100,AC
frank,A,45,AC
frank,B,100,AC
```

Expected rankings after running:
| Rank | Username | Solved | Penalty | Notes |
|------|----------|--------|---------|-------|
| 1 | alice | 3 | 225 | A(45) B(100+20) C(60) |
| 2 | bob | 3 | 295 | A(55) B(120) C(80+40) |
| 3 | eve | 2 | 145 | A(45) B(100) — second AC on A ignored |
| 4 | frank | 2 | 145 | A(45) B(100) — eve < frank alphabetically |
| 5 | charlie | 1 | 95 | C(75+20) |
| 6 | diana | 0 | 0 | all WAs |

- [ ] **Step 2: Run end-to-end with sample data**

```bash
python main.py sample_data.csv --output scoreboard.txt
```

Expected terminal output:
```
| Rank | Username | Solved | Penalty | Problems              |
|------|----------|--------|---------|-----------------------|
|    1 | alice    |      3 |     225 | A(45) B(100+20) C(60) |
|    2 | bob      |      3 |     295 | A(55) B(120) C(80+40) |
|    3 | eve      |      2 |     145 | A(45) B(100)          |
|    4 | frank    |      2 |     145 | A(45) B(100)          |
|    5 | charlie  |      1 |      95 | C(75+20)              |
|    6 | diana    |      0 |       0 |                       |

Scoreboard saved to scoreboard.txt
```

Verify file was written:
```bash
cat scoreboard.txt
```

Expected: identical table content.

- [ ] **Step 3: Run full test suite one final time**

```bash
pytest tests/test_scoring.py -v
```

Expected: All tests PASS

- [ ] **Step 4: Commit**

```bash
git add sample_data.csv scoreboard.txt
git commit -m "feat: add sample_data.csv and generated scoreboard.txt"
```

- [ ] **Step 5: Final commit with any remaining files**

```bash
git status
git add -A
git commit -m "chore: finalize contest scoreboard implementation"
```

---

## Self-Review

**Spec coverage check:**
- [x] Reads CSV with username, problem_id, timestamp, verdict → `parse_csv` (Task 3)
- [x] Ranking by solved desc → `rank_participants` (Task 5)
- [x] Tiebreak by penalty asc → `rank_participants` sort key (Task 5)
- [x] Tiebreak by username alpha → `rank_participants` sort key (Task 5)
- [x] Penalty = ac_time + 20 × WA count → `compute_participants` (Task 4)
- [x] WAs on unsolved problems not penalized → `compute_participants` (Task 4)
- [x] Output: terminal + file → `main.py` (Task 6)
- [x] Problem details format `X(time+penalty)` → `format_problem_detail` (Task 5)
- [x] Empty CSV edge case → `parse_csv` returns `[]`, `main.py` prints message (Task 3, 6)
- [x] File not found → `main.py` exit 1 (Task 6)
- [x] Malformed CSV → row-level warnings, skip row (Task 3)
- [x] 2+ files (main logic + utility) → `main.py` + `scoring.py` (Task 2)
- [x] Sample CSV → `sample_data.csv` (Task 7)
- [x] Multiple ACs same problem → first only (Task 4 test: `test_compute_multiple_ac_takes_first`)
- [x] All WAs → 0 solved, 0 penalty (Task 4 test: `test_compute_only_wa_gives_zero_solved`)

**Type consistency check:** All tasks use `Submission`, `ProblemResult`, `Participant` as defined in Task 2. `parse_csv` → `list[Submission]`, `compute_participants` takes `list[Submission]` returns `list[Participant]`, `rank_participants` takes and returns `list[Participant]`, `build_table` takes `list[Participant]` returns `str`. Consistent throughout.

**Placeholder scan:** No TBDs or TODOs found.
