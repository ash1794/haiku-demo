# Contest Scoreboard Application

A Python-based contest scoreboard system that reads submission data from CSV files, computes rankings based on contest rules, and generates formatted leaderboards.

## Features

- **CSV Parsing**: Reads contest submission data with robust error handling
- **Scoring Algorithm**: Calculates problem counts and time penalties with tiebreaker rules
- **Ranking System**: Multi-level sorting (solved problems → penalty → alphabetical)
- **Output Options**: Display to terminal and save to text file
- **Edge Case Handling**: Handles empty submissions, users with no accepted problems, malformed data
- **Production Quality**: Modular code, comprehensive error handling, type hints

## Installation

No external dependencies required. Python 3.6+

```bash
git clone <repo>
cd contest-scoreboard
```

## Usage

### Basic Usage

```bash
python scoreboard.py
```

This reads from `sample_submissions.csv` and saves to `scoreboard.txt`.

### Custom Files

```bash
python scoreboard.py input.csv output.txt
```

## CSV Format

The input CSV must have exactly these columns:

| Column | Type | Description |
|--------|------|-------------|
| `username` | string | Participant's handle (required, non-empty) |
| `problem_id` | string | Problem identifier (e.g., A, B, C, D) |
| `timestamp` | integer | Minutes from contest start (≥ 0) |
| `verdict` | string | Either "AC" (accepted) or "WA" (wrong answer) |

### Example

```csv
username,problem_id,timestamp,verdict
alice,A,10,AC
alice,B,25,AC
alice,C,30,WA
alice,C,45,AC
bob,A,15,AC
bob,A,20,WA
bob,B,40,AC
```

## Ranking Rules

Contestants are ranked by:

1. **Number of problems solved** (descending)
   - More solved problems = better rank
2. **Time penalty** (ascending) — used as tiebreaker
   - For each solved problem: `AC_timestamp + (20 × WA_count_on_that_problem)`
   - Lower penalty = better rank
3. **Username** (alphabetically) — final tiebreaker
   - If all else is equal, rank alphabetically

### Penalty Calculation

For each contestant:
- **Penalty = Σ(AC_time + 20 × WA_count)** for all solved problems
- Only problems with at least one AC count toward penalty
- Each WA on a solved problem adds 20 minutes
- WA on unsolved problems don't affect penalty

### Example

**Alice's submissions:**
- Problem A: AC at 10 min → penalty = 10
- Problem B: AC at 25 min → penalty = 25
- Problem C: WA at 30, AC at 45 → penalty = 45 + (20 × 1) = 65
- **Total: 3 problems solved, 100 penalty**

## Output Format

The leaderboard displays:

```
Rank | Username | Solved | Penalty | Problem Details
-----|----------|--------|---------|----------------
1    | charlie  | 4      | 175     | A, B, C, D
2    | grace    | 4      | 226     | A, B, C, D
3    | alice    | 3      | 100     | A, B, C
...
```

## Edge Cases Handled

✅ **Empty CSV file** — Returns "No submissions found"  
✅ **Users with no AC submissions** — Ranked at bottom with 0 problems/0 penalty  
✅ **Multiple WA before AC** — All penalties counted toward the AC'd problem  
✅ **WA-only problems** — Ignored in scoring (penalty contribution = 0)  
✅ **Duplicate AC submissions** — Only first AC counts  
✅ **Invalid verdict** — Raises ValueError with row number  
✅ **Negative timestamps** — Raises ValueError  
✅ **Missing columns** — Raises ValueError listing expected columns  
✅ **Malformed CSV** — Detailed error messages with row numbers  
✅ **File not found** — Clear error message  

## Testing

Run with the provided sample data:

```bash
python scoreboard.py sample_submissions.csv scoreboard.txt
cat scoreboard.txt
```

### Test Cases

#### 1. Multiple AC scenarios
```csv
user1,A,10,AC
user1,A,20,AC
```
→ Only the first AC (10) counts

#### 2. WA on unsolved problem
```csv
user2,A,5,WA
user2,A,10,WA
```
→ Problem A not solved, penalty = 0

#### 3. Mixed AC/WA
```csv
user3,B,50,WA
user3,B,60,WA
user3,B,70,AC
```
→ B solved, penalty = 70 + (20 × 2) = 110

#### 4. Empty CSV
Create `empty.csv` with only headers:
```csv
username,problem_id,timestamp,verdict
```
→ "No submissions found"

## Code Structure

### `contest_utils.py`
Core logic module with four main functions:

- `read_submissions(filepath)` — Parse CSV with validation
- `compute_scores(submissions)` — Calculate solved/penalty for each user
- `rank_contestants(scores)` — Sort by rules and assign ranks
- `format_scoreboard(ranked, scores)` — Generate formatted output

### `scoreboard.py`
CLI entry point with:

- `main()` — Orchestrates the pipeline
- Error handling and user-friendly output

## Error Handling

All errors are caught and reported with context:

```
❌ Error: Invalid data at row 5: Verdict must be 'AC' or 'WA', got 'RE'
```

Exit codes:
- `0` — Success
- `1` — File error, format error, or I/O error

## Performance

- Time complexity: O(n log n) where n = number of contestants
- Space complexity: O(n + m) where m = number of submissions
- Handles 10,000+ submissions efficiently

## License

MIT
