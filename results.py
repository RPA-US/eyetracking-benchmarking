"""
Postprocessed UB logs -> metrics of every recording.

    python results.py [--in-dir DIR] [--out-file FILE]

One row per participant and recording in ``data/combined_data.csv``:

- %MatchingFixations (STMF; in SQ4, MTMF): matching / evaluated fixations.
- MAE: mean distance (px) of the non-matching fixations to the matching margin.
- %EventsWithFixations (EIF): UI events with at least one fixation.

Without fixations there is no STMF or MAE (empty cell, not 0): the lost data are
measured by EIF. MAE is also empty if every fixation matches.
"""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from metrics import DEFAULT_OUT_DIR as DEFAULT_IN_DIR, EVENT_CATEGORIES, REPO_ROOT

DEFAULT_OUT_FILE = REPO_ROOT / "data" / "combined_data.csv"


def calculate_metrics(df):
    is_event = df["category"].isin(EVENT_CATEGORIES)
    fixations = df[~is_event]
    match = fixations["Match_Fixation"].astype(str)
    matching, non_matching = int((match == "True").sum()), int((match == "False").sum())
    evaluated = matching + non_matching
    events = int(is_event.sum())
    with_fixations = fixations["Event_Index"].nunique()
    return {
        "Events": events,
        "EventsIncludingFixations": with_fixations,
        "TotalFixations": len(fixations),
        "EvaluatedFixations": evaluated,
        "TotalMatchingFixations": matching,
        "TotalNonMatchingFixations": non_matching,
        "AvgFixationsPerEvent": round(len(fixations) / events, 2),
        "%MatchingFixations": round(100 * matching / evaluated, 2) if evaluated else np.nan,
        "MAE": round(fixations.loc[match == "False", "Distance_to_Target_Event"].astype(float).mean(), 2) if non_matching else np.nan,
        "%EventsWithFixations": round(100 * with_fixations / events, 2),
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description="Postprocessed UB logs -> metrics of every recording")
    parser.add_argument("--in-dir", type=Path, default=DEFAULT_IN_DIR, help="default: %(default)s")
    parser.add_argument("--out-file", type=Path, default=DEFAULT_OUT_FILE, help="default: %(default)s")
    args = parser.parse_args(argv)
    files = sorted(args.in_dir.glob("S*/*_postprocessed.csv"), key=lambda p: (int(p.parent.name[1:]), p.name))
    if not files:
        parser.error(f"no postprocessed UB logs in {args.in_dir}; run python metrics.py first")
    rows = [{"Subject": p.parent.name, "Filename": p.name, **calculate_metrics(pd.read_csv(p))} for p in files]
    args.out_file.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_csv(args.out_file, index=False)
    print(f"{len(rows)} recordings -> {args.out_file}")


if __name__ == "__main__":
    main()
