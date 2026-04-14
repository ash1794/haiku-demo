#!/usr/bin/env python3
"""
Test suite for Contest Scoreboard application.

Covers edge cases, error handling, and scoring correctness.
"""

import tempfile
import os
from pathlib import Path

from contest_utils import (
    read_submissions,
    compute_scores,
    rank_contestants,
    format_scoreboard,
)


def test_basic_scoring():
    """Test basic scoring with straightforward submissions."""
    submissions = [
        {'username': 'alice', 'problem_id': 'A', 'timestamp': 10, 'verdict': 'AC'},
        {'username': 'alice', 'problem_id': 'B', 'timestamp': 25, 'verdict': 'AC'},
        {'username': 'bob', 'problem_id': 'A', 'timestamp': 5, 'verdict': 'AC'},
    ]

    scores = compute_scores(submissions)

    assert scores['alice']['solved'] == 2
    assert scores['alice']['penalty'] == 10 + 25  # 35
    assert scores['bob']['solved'] == 1
    assert scores['bob']['penalty'] == 5
    print("✅ test_basic_scoring passed")


def test_wa_penalty():
    """Test that WA penalties are correctly calculated."""
    submissions = [
        {'username': 'alice', 'problem_id': 'A', 'timestamp': 30, 'verdict': 'WA'},
        {'username': 'alice', 'problem_id': 'A', 'timestamp': 40, 'verdict': 'WA'},
        {'username': 'alice', 'problem_id': 'A', 'timestamp': 50, 'verdict': 'AC'},
    ]

    scores = compute_scores(submissions)

    # Penalty = AC_time + (20 * WA_count) = 50 + (20 * 2) = 90
    assert scores['alice']['solved'] == 1
    assert scores['alice']['penalty'] == 90
    print("✅ test_wa_penalty passed")


def test_unsolved_problem():
    """Test that unsolved problems don't contribute to score."""
    submissions = [
        {'username': 'alice', 'problem_id': 'A', 'timestamp': 10, 'verdict': 'AC'},
        {'username': 'alice', 'problem_id': 'B', 'timestamp': 20, 'verdict': 'WA'},
        {'username': 'alice', 'problem_id': 'B', 'timestamp': 30, 'verdict': 'WA'},
    ]

    scores = compute_scores(submissions)

    # Only A is solved, B has WA but no AC so doesn't count
    assert scores['alice']['solved'] == 1
    assert scores['alice']['penalty'] == 10
    print("✅ test_unsolved_problem passed")


def test_duplicate_ac():
    """Test that only the first AC counts."""
    submissions = [
        {'username': 'alice', 'problem_id': 'A', 'timestamp': 10, 'verdict': 'AC'},
        {'username': 'alice', 'problem_id': 'A', 'timestamp': 20, 'verdict': 'AC'},
    ]

    scores = compute_scores(submissions)

    assert scores['alice']['solved'] == 1
    assert scores['alice']['penalty'] == 10  # First AC only
    print("✅ test_duplicate_ac passed")


def test_ranking_by_solved():
    """Test that ranking prioritizes problems solved."""
    submissions = [
        {'username': 'alice', 'problem_id': 'A', 'timestamp': 100, 'verdict': 'AC'},
        {'username': 'alice', 'problem_id': 'B', 'timestamp': 100, 'verdict': 'AC'},
        {'username': 'bob', 'problem_id': 'A', 'timestamp': 10, 'verdict': 'AC'},
    ]

    scores = compute_scores(submissions)
    ranked = rank_contestants(scores)

    # Alice solved 2, Bob solved 1 → Alice should rank 1st
    assert ranked[0][1] == 'alice'
    assert ranked[1][1] == 'bob'
    print("✅ test_ranking_by_solved passed")


def test_ranking_by_penalty_tiebreaker():
    """Test that penalty is used as tiebreaker."""
    submissions = [
        {'username': 'alice', 'problem_id': 'A', 'timestamp': 100, 'verdict': 'AC'},
        {'username': 'bob', 'problem_id': 'A', 'timestamp': 10, 'verdict': 'AC'},
    ]

    scores = compute_scores(submissions)
    ranked = rank_contestants(scores)

    # Both solved 1, but Bob has lower penalty
    assert ranked[0][1] == 'bob'
    assert ranked[1][1] == 'alice'
    print("✅ test_ranking_by_penalty_tiebreaker passed")


def test_ranking_alphabetical_tiebreaker():
    """Test that alphabetical order is final tiebreaker."""
    submissions = [
        {'username': 'charlie', 'problem_id': 'A', 'timestamp': 10, 'verdict': 'AC'},
        {'username': 'alice', 'problem_id': 'A', 'timestamp': 10, 'verdict': 'AC'},
        {'username': 'bob', 'problem_id': 'A', 'timestamp': 10, 'verdict': 'AC'},
    ]

    scores = compute_scores(submissions)
    ranked = rank_contestants(scores)

    # All tied: solved=1, penalty=10
    assert ranked[0][1] == 'alice'
    assert ranked[1][1] == 'bob'
    assert ranked[2][1] == 'charlie'
    print("✅ test_ranking_alphabetical_tiebreaker passed")


def test_no_submissions():
    """Test handling of empty submission list."""
    submissions = []
    scores = compute_scores(submissions)
    ranked = rank_contestants(scores)

    assert scores == {}
    assert ranked == []
    print("✅ test_no_submissions passed")


def test_user_with_no_ac():
    """Test that users with no AC submissions are ranked last."""
    submissions = [
        {'username': 'alice', 'problem_id': 'A', 'timestamp': 10, 'verdict': 'AC'},
        {'username': 'bob', 'problem_id': 'A', 'timestamp': 10, 'verdict': 'WA'},
        {'username': 'bob', 'problem_id': 'B', 'timestamp': 20, 'verdict': 'WA'},
    ]

    scores = compute_scores(submissions)
    ranked = rank_contestants(scores)

    # Alice solved 1, Bob solved 0
    assert ranked[0][1] == 'alice'
    assert ranked[0][2] == 1  # Alice's solved count
    assert ranked[1][1] == 'bob'
    assert ranked[1][2] == 0  # Bob's solved count
    print("✅ test_user_with_no_ac passed")


def test_csv_read_invalid_verdict():
    """Test that invalid verdicts raise ValueError."""
    with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
        f.write("username,problem_id,timestamp,verdict\n")
        f.write("alice,A,10,RE\n")
        f.flush()
        filepath = f.name

    try:
        read_submissions(filepath)
        assert False, "Should have raised ValueError"
    except ValueError as e:
        assert "Verdict must be 'AC' or 'WA'" in str(e)
        print("✅ test_csv_read_invalid_verdict passed")
    finally:
        os.unlink(filepath)


def test_csv_read_missing_columns():
    """Test that missing columns raise ValueError."""
    with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
        f.write("username,problem_id,timestamp\n")  # Missing 'verdict'
        f.write("alice,A,10\n")
        f.flush()
        filepath = f.name

    try:
        read_submissions(filepath)
        assert False, "Should have raised ValueError"
    except ValueError as e:
        assert "must have columns" in str(e)
        print("✅ test_csv_read_missing_columns passed")
    finally:
        os.unlink(filepath)


def test_csv_read_negative_timestamp():
    """Test that negative timestamps raise ValueError."""
    with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
        f.write("username,problem_id,timestamp,verdict\n")
        f.write("alice,A,-10,AC\n")
        f.flush()
        filepath = f.name

    try:
        read_submissions(filepath)
        assert False, "Should have raised ValueError"
    except ValueError as e:
        assert "negative" in str(e).lower()
        print("✅ test_csv_read_negative_timestamp passed")
    finally:
        os.unlink(filepath)


def test_csv_read_file_not_found():
    """Test that missing file raises FileNotFoundError."""
    try:
        read_submissions("/nonexistent/file.csv")
        assert False, "Should have raised FileNotFoundError"
    except FileNotFoundError:
        print("✅ test_csv_read_file_not_found passed")


def test_csv_read_empty_username():
    """Test that empty username raises ValueError."""
    with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
        f.write("username,problem_id,timestamp,verdict\n")
        f.write(",A,10,AC\n")
        f.flush()
        filepath = f.name

    try:
        read_submissions(filepath)
        assert False, "Should have raised ValueError"
    except ValueError as e:
        assert "cannot be empty" in str(e)
        print("✅ test_csv_read_empty_username passed")
    finally:
        os.unlink(filepath)


def test_format_scoreboard_empty():
    """Test formatting empty scoreboard."""
    ranked = []
    scores = {}
    result = format_scoreboard(ranked, scores)

    assert "No submissions found" in result
    print("✅ test_format_scoreboard_empty passed")


def test_format_scoreboard_with_data():
    """Test formatting non-empty scoreboard."""
    ranked = [
        (1, 'alice', 3, 100),
        (2, 'bob', 2, 80),
    ]
    scores = {
        'alice': {
            'problems': {
                'A': {'ac_time': 10, 'wa_count': 0},
                'B': {'ac_time': 25, 'wa_count': 0},
                'C': {'ac_time': 45, 'wa_count': 1},
            },
            'solved': 3,
            'penalty': 100,
        },
        'bob': {
            'problems': {
                'A': {'ac_time': 5, 'wa_count': 1},
                'B': {'ac_time': 40, 'wa_count': 0},
            },
            'solved': 2,
            'penalty': 80,
        }
    }

    result = format_scoreboard(ranked, scores)

    assert 'alice' in result
    assert 'bob' in result
    assert '3' in result  # Alice's solved count
    assert '100' in result  # Alice's penalty
    assert 'A, B, C' in result  # Alice's problems
    print("✅ test_format_scoreboard_with_data passed")


def test_complex_scenario():
    """Test a complex real-world scenario."""
    submissions = [
        # Charlie: fast solver
        {'username': 'charlie', 'problem_id': 'A', 'timestamp': 5, 'verdict': 'AC'},
        {'username': 'charlie', 'problem_id': 'B', 'timestamp': 20, 'verdict': 'AC'},
        {'username': 'charlie', 'problem_id': 'C', 'timestamp': 50, 'verdict': 'AC'},
        {'username': 'charlie', 'problem_id': 'D', 'timestamp': 100, 'verdict': 'AC'},

        # Alice: more mistakes
        {'username': 'alice', 'problem_id': 'A', 'timestamp': 10, 'verdict': 'AC'},
        {'username': 'alice', 'problem_id': 'B', 'timestamp': 25, 'verdict': 'AC'},
        {'username': 'alice', 'problem_id': 'C', 'timestamp': 30, 'verdict': 'WA'},
        {'username': 'alice', 'problem_id': 'C', 'timestamp': 45, 'verdict': 'AC'},

        # Bob: fewer problems
        {'username': 'bob', 'problem_id': 'A', 'timestamp': 15, 'verdict': 'AC'},
        {'username': 'bob', 'problem_id': 'A', 'timestamp': 20, 'verdict': 'WA'},
        {'username': 'bob', 'problem_id': 'B', 'timestamp': 40, 'verdict': 'AC'},

        # Eve: no solutions
        {'username': 'eve', 'problem_id': 'A', 'timestamp': 100, 'verdict': 'WA'},
        {'username': 'eve', 'problem_id': 'B', 'timestamp': 120, 'verdict': 'WA'},
    ]

    scores = compute_scores(submissions)
    ranked = rank_contestants(scores)

    # Verify Charlie ranks first (4 problems)
    assert ranked[0][1] == 'charlie'
    assert ranked[0][2] == 4

    # Verify Alice ranks second (3 problems, lower penalty than others)
    assert ranked[1][1] == 'alice'
    assert ranked[1][2] == 3

    # Verify Bob ranks third (2 problems)
    assert ranked[2][1] == 'bob'
    assert ranked[2][2] == 2

    # Verify Eve ranks last (0 problems)
    assert ranked[3][1] == 'eve'
    assert ranked[3][2] == 0

    print("✅ test_complex_scenario passed")


if __name__ == '__main__':
    print("Running Contest Scoreboard tests...\n")

    # Scoring logic tests
    test_basic_scoring()
    test_wa_penalty()
    test_unsolved_problem()
    test_duplicate_ac()

    # Ranking logic tests
    test_ranking_by_solved()
    test_ranking_by_penalty_tiebreaker()
    test_ranking_alphabetical_tiebreaker()
    test_no_submissions()
    test_user_with_no_ac()

    # CSV parsing tests
    test_csv_read_invalid_verdict()
    test_csv_read_missing_columns()
    test_csv_read_negative_timestamp()
    test_csv_read_file_not_found()
    test_csv_read_empty_username()

    # Formatting tests
    test_format_scoreboard_empty()
    test_format_scoreboard_with_data()

    # Complex scenario test
    test_complex_scenario()

    print("\n" + "=" * 50)
    print("✅ All tests passed!")
    print("=" * 50)
