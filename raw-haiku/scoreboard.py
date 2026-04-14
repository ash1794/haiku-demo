#!/usr/bin/env python3
"""
Contest Scoreboard Application

Reads contest submission data from a CSV file, computes rankings, and outputs
a formatted leaderboard to the terminal and saves it to a text file.

Usage:
    python scoreboard.py [input_csv] [output_txt]

Example:
    python scoreboard.py sample_submissions.csv scoreboard.txt
"""

import sys
from pathlib import Path

from contest_utils import (
    read_submissions,
    compute_scores,
    rank_contestants,
    format_scoreboard,
    save_scoreboard
)


def main():
    """Main entry point for the Contest Scoreboard application."""

    # Default file paths
    input_file = "sample_submissions.csv"
    output_file = "scoreboard.txt"

    # Allow command-line argument overrides
    if len(sys.argv) > 1:
        input_file = sys.argv[1]
    if len(sys.argv) > 2:
        output_file = sys.argv[2]

    try:
        # Step 1: Read submissions
        print(f"📖 Reading submissions from '{input_file}'...")
        submissions = read_submissions(input_file)

        if not submissions:
            print("⚠️  No submissions found in the file.")
            return

        print(f"   Found {len(submissions)} submissions")

        # Step 2: Compute scores
        print("🧮 Computing scores...")
        scores = compute_scores(submissions)
        print(f"   Processing {len(scores)} contestants")

        # Step 3: Rank contestants
        print("🏆 Ranking contestants...")
        ranked = rank_contestants(scores)

        # Step 4: Format and display
        print("📊 Generating scoreboard...\n")
        scoreboard = format_scoreboard(ranked, scores)
        print(scoreboard)

        # Step 5: Save to file
        print(f"💾 Saving to '{output_file}'...")
        save_scoreboard(scoreboard, output_file)
        print("✅ Done!\n")

    except FileNotFoundError as e:
        print(f"❌ Error: {e}", file=sys.stderr)
        sys.exit(1)
    except ValueError as e:
        print(f"❌ Error: {e}", file=sys.stderr)
        sys.exit(1)
    except IOError as e:
        print(f"❌ Error: {e}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"❌ Unexpected error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
