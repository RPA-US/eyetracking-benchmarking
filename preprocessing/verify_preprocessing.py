"""
Compare regenerated UB logs with the published ones, cell by cell.

    python -m preprocessing.verify_preprocessing

Every file ``<generated>/<subject>/<name>.csv`` is compared with
``<reference>/<subject>/<name>.csv`` and gets one of these verdicts:

identical
    Every cell is written exactly the same, decimals included.
identical values
    Same values, but some numbers are written differently (``943`` / ``943.0``,
    or a different last decimal). The published files were read and saved again
    with pandas when they were anonymised, which does that to floats.
random Y offset
    WebGazer only. Rows, timestamps, X coordinates and sample counts are the
    same; the Y of the fixations is not. In the published file each fixation
    is ``127 + r`` px above the regenerated one, with ``r`` a different whole
    number between 87 and 127 for each fixation. See ``Y_OFFSET_RULE`` below.
different
    Anything else. ``first_difference`` says where.

Two columns are left out of the comparison: the first one, which is just the
row number, and ``typed_word``, because the text typed by the participants was
replaced when the data were anonymised for publication.

A CSV report with one row per file is written next to the generated data.
"""
import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from .run_preprocessing import PUBLISHED_OUT_DIR, REPO_ROOT

DEFAULT_REFERENCE_DIR = REPO_ROOT.parent / "preprocessed_data"
IGNORED_COLUMNS = ("typed_word",)
EVENT_TYPE_COLUMN = "category"
FIXATION = "GazeFixation"
Y_COLUMN = "coordY"
NUMERIC_TOLERANCE = 1e-6

# How the Y of a WebGazer fixation was altered after ScreenRPA in the published
# files of S1-S8, with g the regenerated Y and p the published one:
#   p = g - 127 - r   with r a whole number in [87, 127], whenever that is >= 0
#   p = g - 127       otherwise (fixations near the top of the screen)
#   p = g             for fixations on the top edge (g = 0)
# r changes from one fixation to the next and follows no sequence that can be
# regenerated, so these files can be checked against the rule but not rebuilt.
Y_OFFSET_FIXED = 127
Y_OFFSET_RANDOM_RANGE = (87, 127)


def follows_y_offset_rule(generated_y, published_y):
    """Element-wise: is published_y a value the rule above can produce from generated_y?"""
    shift = generated_y - published_y
    whole = np.abs(shift - np.round(shift)) <= NUMERIC_TOLERANCE
    low, high = Y_OFFSET_FIXED + Y_OFFSET_RANDOM_RANGE[0], Y_OFFSET_FIXED + Y_OFFSET_RANDOM_RANGE[1]
    with_random = whole & (np.round(shift) >= low) & (np.round(shift) <= high)
    # g - 127 - r would be negative for some r in the range
    without_random = (np.abs(shift - Y_OFFSET_FIXED) <= NUMERIC_TOLERANCE) & (generated_y - high < 0)
    untouched = (np.abs(shift) <= NUMERIC_TOLERANCE) & (generated_y == 0)
    return with_random | without_random | untouched


def read_ub_log(path):
    df = pd.read_csv(path, dtype=str, keep_default_na=False)
    return df.drop(columns=df.columns[0])  # row number


def to_number(series):
    return pd.to_numeric(series.replace("", np.nan), errors="coerce")


def compare(generated_path, reference_path, is_webgazer):
    """Returns a dict describing how the two UB logs differ."""
    generated, reference = read_ub_log(generated_path), read_ub_log(reference_path)
    is_fixation = generated[EVENT_TYPE_COLUMN] == FIXATION
    result = {
        "rows_generated": len(generated),
        "rows_reference": len(reference),
        "ui_events_generated": int((~is_fixation).sum()),
        "ui_events_reference": int((reference[EVENT_TYPE_COLUMN] != FIXATION).sum()),
        "fixations_generated": int(is_fixation.sum()),
        "fixations_reference": int((reference[EVENT_TYPE_COLUMN] == FIXATION).sum()),
        "cells_written_differently": "",
        "cells_random_y_offset": "",
        "cells_different": "",
        "columns_with_differences": "",
        "first_difference": "",
    }
    if list(generated.columns) != list(reference.columns):
        result["status"] = "different"
        result["first_difference"] = "the two files do not have the same columns"
        return result
    if len(generated) != len(reference):
        result["status"] = "different"
        result["first_difference"] = "the two files do not have the same number of rows"
        return result

    columns = [c for c in generated.columns if c not in IGNORED_COLUMNS]
    text_differs = generated[columns] != reference[columns]
    # Same number written in two ways
    same_number = pd.DataFrame(False, index=text_differs.index, columns=columns)
    for column in columns:
        if text_differs[column].any():
            a, b = to_number(generated[column]), to_number(reference[column])
            same_number[column] = text_differs[column] & ((a - b).abs() <= NUMERIC_TOLERANCE)
    differs = text_differs & ~same_number
    # Y of the WebGazer fixations
    random_y = pd.Series(False, index=differs.index)
    if is_webgazer:
        random_y = differs[Y_COLUMN] & is_fixation & follows_y_offset_rule(to_number(generated[Y_COLUMN]), to_number(reference[Y_COLUMN]))
        # fixations whose Y happens to be untouched by the rule do not show up in `differs`
        differs[Y_COLUMN] = differs[Y_COLUMN] & ~random_y

    result["cells_written_differently"] = int(same_number.values.sum())
    result["cells_random_y_offset"] = int(random_y.sum())
    result["cells_different"] = int(differs.values.sum())
    if result["cells_different"]:
        result["status"] = "different"
        per_column = differs.sum()
        result["columns_with_differences"] = "; ".join(f"{c} ({n})" for c, n in per_column[per_column > 0].items())
        column = per_column[per_column > 0].index[0]
        row = differs[column].idxmax()
        result["first_difference"] = f"row {row}, {column}: generated {generated.at[row, column]!r}, reference {reference.at[row, column]!r}"
    elif result["cells_random_y_offset"]:
        result["status"] = "random Y offset"
    elif result["cells_written_differently"]:
        result["status"] = "identical values"
    else:
        result["status"] = "identical"
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.strip().splitlines()[0])
    parser.add_argument("--generated", type=Path, default=PUBLISHED_OUT_DIR, help="UB logs written by run_preprocessing (default: %(default)s)")
    parser.add_argument("--reference", type=Path, default=DEFAULT_REFERENCE_DIR, help="published UB logs (default: %(default)s)")
    parser.add_argument("--report", type=Path, default=None, help="CSV report (default: <generated>/../verification_report.csv)")
    args = parser.parse_args(argv)
    for folder in (args.generated, args.reference):
        if not folder.is_dir():
            parser.error(f"folder not found: {folder}")
    report_path = args.report or args.generated.parent / "verification_report.csv"

    generated_files = {p.relative_to(args.generated).as_posix(): p for p in args.generated.glob("*/*.csv")}
    reference_files = {p.relative_to(args.reference).as_posix(): p for p in args.reference.glob("*/*.csv")}
    rows = []
    for name in sorted(set(generated_files) | set(reference_files)):
        if name not in generated_files:
            rows.append({"file": name, "status": "not generated"})
        elif name not in reference_files:
            rows.append({"file": name, "status": "not in reference"})
        else:
            rows.append({"file": name, **compare(generated_files[name], reference_files[name], is_webgazer="webgazer" in Path(name).name)})
    report = pd.DataFrame(rows)
    report.to_csv(report_path, index=False)

    counts = report["status"].value_counts()
    print(f"{len(report)} files: " + ", ".join(f"{n} {status}" for status, n in counts.items()))
    reproduced = ("identical", "identical values", "random Y offset")
    for _, row in report[~report["status"].isin(reproduced)].iterrows():
        detail = row.get("first_difference", "")
        print(f"  {row['status']:16} {row['file']}" + (f"  ->  {detail}" if isinstance(detail, str) and detail else ""))
    print(f"Report: {report_path}")
    return 0 if report["status"].isin(reproduced).all() else 1


if __name__ == "__main__":
    sys.exit(main())
