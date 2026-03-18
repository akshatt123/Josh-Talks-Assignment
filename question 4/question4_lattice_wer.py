"""CLI entrypoint for Question 4 lattice-WER processing.

This file is necessary to provide a simple command-line wrapper that parses
arguments, runs the pipeline, and prints a quick run summary for users.
"""

import argparse
import json

from lattice_wer.pipeline import build_parser, run_pipeline


def main() -> None:
    parser = build_parser(argparse.ArgumentParser)
    args = parser.parse_args()
    wer_df, segments_df, changed_df, slot_df = run_pipeline(args)
    print(wer_df.to_string(index=False))
    print()
    print(f"Changed segments: {int((segments_df['reference_changed'] == 'yes').sum())}")


if __name__ == '__main__':
    main()
