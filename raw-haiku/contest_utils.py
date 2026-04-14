"""
Utility functions for Contest Scoreboard application.

Handles CSV parsing, scoring calculations, and ranking logic.
"""

import csv
from typing import List, Dict, Any, Tuple
from pathlib import Path


def read_submissions(filepath: str) -> List[Dict[str, Any]]:
    """
    Read contest submissions from a CSV file.

    CSV columns required: username, problem_id, timestamp, verdict

    Args:
        filepath: Path to the CSV file

    Returns:
        List of submission dictionaries

    Raises:
        FileNotFoundError: If the file doesn't exist
        ValueError: If the CSV format is invalid or data is malformed
    """
    path = Path(filepath)
    if not path.exists():
        raise FileNotFoundError(f"Submission file not found: {filepath}")

    submissions = []

    try:
        with open(filepath, 'r') as f:
            reader = csv.DictReader(f)

            # Validate header
            if reader.fieldnames is None:
                raise ValueError("CSV file is empty")

            expected_cols = {'username', 'problem_id', 'timestamp', 'verdict'}
            actual_cols = set(reader.fieldnames)

            if actual_cols != expected_cols:
                raise ValueError(
                    f"CSV must have columns: {', '.join(sorted(expected_cols))}. "
                    f"Found: {', '.join(sorted(actual_cols))}"
                )

            # Parse rows
            for row_num, row in enumerate(reader, start=2):  # start=2 (row 1 is header)
                try:
                    username = row['username'].strip()
                    problem_id = row['problem_id'].strip()
                    verdict = row['verdict'].strip().upper()

                    if not username or not problem_id:
                        raise ValueError("Username and problem_id cannot be empty")

                    if verdict not in ('AC', 'WA'):
                        raise ValueError(f"Verdict must be 'AC' or 'WA', got '{verdict}'")

                    timestamp = int(row['timestamp'].strip())
                    if timestamp < 0:
                        raise ValueError("Timestamp cannot be negative")

                    submissions.append({
                        'username': username,
                        'problem_id': problem_id,
                        'timestamp': timestamp,
                        'verdict': verdict
                    })

                except ValueError as e:
                    raise ValueError(f"Invalid data at row {row_num}: {e}")
                except KeyError as e:
                    raise ValueError(f"Missing column at row {row_num}: {e}")

    except csv.Error as e:
        raise ValueError(f"CSV parsing error: {e}")

    return submissions


def compute_scores(submissions: List[Dict[str, Any]]) -> Dict[str, Dict[str, Any]]:
    """
    Compute scores for each contestant.

    Penalty calculation:
    - For each solved (AC) problem: add the acceptance timestamp
    - Add 20 minutes for each wrong submission (WA) on that problem
    - Total penalty = sum of (AC_time + 20 * WA_count) for all solved problems

    Args:
        submissions: List of submission dictionaries

    Returns:
        Dictionary mapping username to score info:
        {
            'solved': int,
            'penalty': int,
            'problems': {problem_id: {'ac_time': int or None, 'wa_count': int}}
        }
    """
    scores = {}

    # First pass: collect all submissions per user/problem
    for submission in submissions:
        username = submission['username']
        problem = submission['problem_id']
        timestamp = submission['timestamp']
        verdict = submission['verdict']

        if username not in scores:
            scores[username] = {
                'problems': {},
                'solved': 0,
                'penalty': 0
            }

        if problem not in scores[username]['problems']:
            scores[username]['problems'][problem] = {
                'ac_time': None,
                'wa_count': 0
            }

        # Record AC only if not already solved (first AC counts)
        if verdict == 'AC':
            if scores[username]['problems'][problem]['ac_time'] is None:
                scores[username]['problems'][problem]['ac_time'] = timestamp
        elif verdict == 'WA':
            scores[username]['problems'][problem]['wa_count'] += 1

    # Second pass: calculate solved count and penalty
    for username, data in scores.items():
        solved = 0
        penalty = 0

        for problem, info in data['problems'].items():
            ac_time = info['ac_time']
            wa_count = info['wa_count']

            # Only count if problem was solved
            if ac_time is not None:
                solved += 1
                penalty += ac_time + (20 * wa_count)

        data['solved'] = solved
        data['penalty'] = penalty

    return scores


def rank_contestants(scores: Dict[str, Dict[str, Any]]) -> List[Tuple[int, str, int, int]]:
    """
    Rank contestants based on contest rules.

    Ranking rules (in order):
    1. Number of problems solved (descending)
    2. Total time penalty (ascending)
    3. Alphabetical by username (ascending)

    Args:
        scores: Dictionary mapping username to score info

    Returns:
        List of tuples (rank, username, solved, penalty) in ranked order
    """
    # Build list of (username, solved, penalty)
    contestants = [
        (username, data['solved'], data['penalty'])
        for username, data in scores.items()
    ]

    # Sort: most problems solved, then least penalty, then alphabetically
    contestants.sort(key=lambda x: (-x[1], x[2], x[0]))

    # Assign ranks
    ranked = [
        (rank, username, solved, penalty)
        for rank, (username, solved, penalty) in enumerate(contestants, start=1)
    ]

    return ranked


def format_scoreboard(
    ranked: List[Tuple[int, str, int, int]],
    scores: Dict[str, Dict[str, Any]]
) -> str:
    """
    Format the scoreboard as a nicely formatted table.

    Args:
        ranked: List of (rank, username, solved, penalty) tuples
        scores: Original scores dictionary for problem details

    Returns:
        Formatted scoreboard string ready for printing/saving
    """
    if not ranked:
        return "No submissions found.\n"

    lines = []

    # Title and border
    lines.append("=" * 90)
    lines.append("CONTEST SCOREBOARD".center(90))
    lines.append("=" * 90)
    lines.append("")

    # Column headers
    header = (
        f"{'Rank':<6} "
        f"{'Username':<20} "
        f"{'Solved':<8} "
        f"{'Penalty':<10} "
        f"{'Problem Details':<40}"
    )
    lines.append(header)
    lines.append("-" * 90)

    # Data rows
    for rank, username, solved, penalty in ranked:
        problems = scores[username]['problems']

        # Get solved problems in sorted order
        solved_problems = sorted([
            p for p, info in problems.items()
            if info['ac_time'] is not None
        ])

        problem_str = ", ".join(solved_problems) if solved_problems else "—"

        row = (
            f"{rank:<6} "
            f"{username:<20} "
            f"{solved:<8} "
            f"{penalty:<10} "
            f"{problem_str:<40}"
        )
        lines.append(row)

    lines.append("-" * 90)
    lines.append("")
    lines.append(f"Total participants: {len(ranked)}")
    lines.append("")

    return "\n".join(lines)


def save_scoreboard(content: str, filepath: str) -> None:
    """
    Save the scoreboard to a text file.

    Args:
        content: The formatted scoreboard string
        filepath: Path to save the file

    Raises:
        IOError: If the file cannot be written
    """
    try:
        with open(filepath, 'w') as f:
            f.write(content)
    except IOError as e:
        raise IOError(f"Failed to write scoreboard to {filepath}: {e}")
