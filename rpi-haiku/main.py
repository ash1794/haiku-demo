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
