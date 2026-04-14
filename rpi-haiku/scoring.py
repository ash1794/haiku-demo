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
