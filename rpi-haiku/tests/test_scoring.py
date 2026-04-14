import pytest
from scoring import Submission, ProblemResult, Participant, parse_csv, compute_participants, rank_participants, format_problem_detail, build_table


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


# ── compute_participants ───────────────────────────────────────────────────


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


# ── rank_participants ──────────────────────────────────────────────────────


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
