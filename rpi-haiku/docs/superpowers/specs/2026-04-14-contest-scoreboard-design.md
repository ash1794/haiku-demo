# Contest Scoreboard — Design Spec
**Date:** 2026-04-14

## Overview

A Python CLI tool that reads contest submission data from a CSV file, computes participant rankings using ICPC-style scoring rules, and outputs a formatted leaderboard to the terminal and saves it as a text file.

---

## File Structure

```
rpi-haiku/
├── main.py           # CLI entry point and orchestration
├── scoring.py        # Data models + all ranking/scoring logic
├── sample_data.csv   # Test fixture covering edge cases
├── requirements.txt  # tabulate
└── docs/superpowers/specs/
    └── 2026-04-14-contest-scoreboard-design.md
```

---

## CLI

```
python main.py <input.csv> [--output <output.txt>]
```

- `<input.csv>` — required positional argument, path to submission data
- `--output` — optional, defaults to `scoreboard.txt`
- Uses `argparse` for argument parsing
- Exits with code 1 on unrecoverable errors, printing a clear message to stderr

---

## CSV Input Format

Each row represents one submission:

| Column       | Type    | Description                              |
|--------------|---------|------------------------------------------|
| `username`   | string  | Participant's handle                     |
| `problem_id` | string  | Problem identifier (e.g., A, B, C)       |
| `timestamp`  | integer | Minutes from contest start               |
| `verdict`    | string  | `"AC"` (accepted) or `"WA"` (wrong answer) |

---

## Data Models (`scoring.py`)

```python
@dataclass
class Submission:
    username: str
    problem_id: str
    timestamp: int
    verdict: str   # "AC" or "WA"

@dataclass
class ProblemResult:
    ac_time: int    # minutes at which the problem was accepted
    wa_count: int   # number of WA submissions before the AC

@dataclass
class Participant:
    username: str
    solved: int
    penalty: int
    problems: dict[str, ProblemResult]  # only solved problems, keyed by problem_id
```

`Participant.problems` contains only solved problems. Problems with only WA submissions are not included.

---

## Scoring Logic

### Functions in `scoring.py`

1. **`parse_csv(filepath: str) -> list[Submission]`**
   - Reads and validates all rows
   - Skips malformed rows with a printed warning (row number + reason)
   - Returns list of valid `Submission` objects

2. **`compute_participants(submissions: list[Submission]) -> list[Participant]`**
   - Groups submissions by username, then by problem_id
   - For each problem per participant:
     - Collect submissions in timestamp order
     - Count WAs that appear before the first AC
     - If AC exists: record `ProblemResult(ac_time=first_ac_time, wa_count=n_was_before_ac)`
     - If no AC: skip entirely (no penalty for unsolved problems)
   - Computes penalty: `sum(result.ac_time + 20 * result.wa_count for result in participant.problems.values())`

3. **`rank_participants(participants: list[Participant]) -> list[Participant]`**
   - Sorts by: `(-solved, penalty, username)` — most solved first, then lowest penalty, then alphabetical

4. **`format_problem_detail(problem_id: str, result: ProblemResult) -> str`**
   - Returns `"A(45)"` if `wa_count == 0`
   - Returns `"B(100+20)"` if `wa_count > 0` (shows `ac_time + actual_penalty_minutes`)

5. **`build_table(ranked: list[Participant]) -> str`**
   - Uses `tabulate` with `tablefmt="github"` for clean pipe-style ASCII output
   - Columns: Rank | Username | Solved | Penalty | Problems
   - Problems column: solved problems sorted lexicographically, formatted with `format_problem_detail`
   - Participants with 0 solved have an empty Problems column

### Ranking Rules

- Primary: problems solved, descending
- Secondary: total time penalty, ascending
- Tertiary: username, alphabetical ascending

### Time Penalty Calculation

```
penalty = sum over all solved problems of:
    acceptance_time + (20 × wrong_submissions_before_acceptance)
```

WA submissions on unsolved problems do not incur any penalty.

---

## Output Format

**Terminal and file output are identical** — same ASCII table from `tabulate`.

Example:

```
| Rank | Username | Solved | Penalty | Problems              |
|------|----------|--------|---------|-----------------------|
|    1 | alice    |      3 |     185 | A(45) B(100+20) C(60) |
|    2 | bob      |      3 |     195 | A(55) B(120) C(80+40) |
|    3 | charlie  |      1 |      75 | C(75)                 |
|    4 | diana    |      0 |       0 |                       |
```

Output file is overwritten if it already exists.

---

## Error Handling

### File-level (`main.py`)
- File not found → print error to stderr, exit code 1
- Missing required CSV columns → print error to stderr, exit code 1

### CSV row-level (`parse_csv`)
- Non-integer timestamp → skip row, print warning with row number
- Verdict not "AC" or "WA" → skip row, print warning with row number
- Rows with missing fields → skip row, print warning with row number
- Extra/unknown columns → silently ignored

### Edge Cases
- Empty CSV (header only or truly empty) → print "No submissions found." and write empty scoreboard
- Multiple ACs for same problem → only earliest timestamp counts
- All WAs for a participant → appears in table with `0` solved, `0` penalty, empty Problems
- Tied participants → resolved by alphabetical username (handled by sort key)
- Problem IDs are arbitrary strings, sorted lexicographically in Problems column

---

## Dependencies

- `tabulate` — ASCII table formatting
- All else: Python stdlib (`csv`, `argparse`, `dataclasses`, `collections`)

`requirements.txt`:
```
tabulate
```

---

## Sample Data (`sample_data.csv`)

Should cover:
- Participant with multiple problems solved including WAs
- Participant with all WAs (0 solved)
- Tie broken by penalty
- Tie broken by username
- Multiple ACs for same problem (only first counts)
- Submissions out of timestamp order
