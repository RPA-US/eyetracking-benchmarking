"""
Additional analyses requested by the reviewers.

    python supplementary_analyses.py [--raw-dir DIR] [--out-file FILE]

1. Sampling rate: infrared data reduced to 30 Hz (the rate of WebGazer) vs. webcam.
2. Device order: which device each participant used first (start time of the
   recordings in raw_data) and whether the difference between devices depends on it.
3. Sensitivity: smallest effect that 10 pairs detect with 80% power.

(1) needs the UB logs at 30 Hz:

    python -m preprocessing.run_preprocessing --tobii-step 2 --only tobii --out-dir preprocessing/output/tobii_30hz/preprocessed_data
    python metrics.py --in-dir preprocessing/output/tobii_30hz/preprocessed_data --out-dir preprocessing/output/tobii_30hz/postprocessed_data
    python results.py --in-dir preprocessing/output/tobii_30hz/postprocessed_data --out-file preprocessing/output/tobii_30hz/combined_data.csv

TC6 is left out of (1): too few infrared samples were recorded at 90 cm.
"""
import argparse
import importlib.util
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

from metrics import REPO_ROOT

# "import statistics" would be ambiguous: the standard library has a module with that name
_spec = importlib.util.spec_from_file_location("paper_statistics", REPO_ROOT / "statistics.py")
paper = importlib.util.module_from_spec(_spec)
sys.modules["paper_statistics"] = paper
_spec.loader.exec_module(paper)

RAW_DIR = REPO_ROOT.parent / "raw_data"
DATA_30HZ = REPO_ROOT / "preprocessing" / "output" / "tobii_30hz" / "combined_data.csv"
OUT_FILE = REPO_ROOT / "paper_results" / "tables" / "supplementary_analyses.md"


def markdown(rows):
    header = list(rows[0])
    lines = ["| " + " | ".join(header) + " |", "| " + " | ".join(["---"] * len(header)) + " |"]
    return "\n".join(lines + ["| " + " | ".join(str(r[c]) for c in header) + " |" for r in rows])


def sampling_rate(data):
    reduced = data.copy()
    is_tobii = reduced["Filename"].str.contains("_tobii_")
    reduced = pd.concat([reduced[~is_tobii], pd.read_csv(DATA_30HZ)])
    rows = []
    for item in paper.COMPARISONS:
        if item.contrast == "TC6":
            continue
        a60, b = paper.paired_vectors(data, item.filename_a, item.filename_b, item.metric_column)
        a30, b30 = paper.paired_vectors(reduced, item.filename_a, item.filename_b, item.metric_column)
        both = a60.index.intersection(a30.index)
        rows.append({"TC": item.contrast, "Metric": item.metric_label, "n": len(a30), "Infrared 60 Hz": f"{a60.mean():.2f}",
                     "Infrared 30 Hz": f"{a30.mean():.2f}", "Webcam 30 Hz": f"{b30.mean():.2f}",
                     "p infrared 30 Hz vs webcam": f"{paper.paired_wilcoxon(a30, b30)[1]:.3f}",
                     "p infrared 60 vs 30 Hz": f"{paper.paired_wilcoxon(a60[both], a30[both])[1]:.3f}"})
    return markdown(rows)


def first_devices(raw_dir):
    """{subject: (first device, interleaved?)} from the start time of every recording."""
    starts = []
    for path in raw_dir.glob("SQ*/S*/*/**/*_properties.json"):
        parts = path.relative_to(raw_dir).parts
        starts.append((parts[1], parts[2].split("_")[0], json.loads(path.read_text(encoding="utf-8"))["SlideShowStartDateTime"]))
    starts = pd.DataFrame(starts, columns=["Subject", "Device", "Start"]).assign(Start=lambda d: pd.to_datetime(d["Start"], format="ISO8601"))
    order = {}
    for subject, g in starts.sort_values("Start").groupby("Subject"):
        order[subject] = (g["Device"].iloc[0], (g["Device"] != g["Device"].shift()).sum() > 2)
    return order


def device_order(data, raw_dir):
    order = first_devices(raw_dir)
    groups = {d: sorted((s for s, (first, _) in order.items() if first == d), key=lambda s: int(s[1:])) for d in ("tobii", "webgazer")}
    text = [f"Infrared first: {', '.join(groups['tobii'])} ({len(groups['tobii'])}). Webcam first: {', '.join(groups['webgazer'])} "
            f"({len(groups['webgazer'])}). Devices not recorded in two separate blocks: "
            f"{', '.join(s for s, (_, mixed) in order.items() if mixed) or 'none'}.", ""]
    rows = []
    for item in paper.COMPARISONS:
        if item.metric_label not in ("STMF", "MTMF"):
            continue
        a, b = paper.paired_vectors(data, item.filename_a, item.filename_b, item.metric_column)
        diff = (a - b).round(2)
        x, y = (diff[diff.index.isin(groups[d])] for d in ("tobii", "webgazer"))
        rows.append({"TC": item.contrast, "Metric": item.metric_label, "Difference, infrared first": f"{x.mean():.2f} (n = {len(x)})",
                     "Difference, webcam first": f"{y.mean():.2f} (n = {len(y)})",
                     "p (Mann-Whitney, uncorrected)": f"{stats.mannwhitneyu(x, y, method=stats.PermutationMethod(n_resamples=np.inf)).pvalue:.3f}"})
    return "\n".join(text) + "\n" + markdown(rows)


def minimum_detectable_effect(n=10, power=0.8, simulations=4000):
    """Smallest dz detected by the exact two-sided Wilcoxon test with normal differences."""
    rng = np.random.default_rng(0)
    noise = rng.standard_normal((simulations, n))
    rows = []
    for label, alpha in (("0.05 (single comparison)", 0.05), ("0.05 / 4 (first Holm step, SQ1)", 0.05 / 4), ("0.05 / 9 (first Holm step, SQ3)", 0.05 / 9)):
        for dz in np.arange(0.5, 3.0, 0.05):
            p = stats.wilcoxon(noise + dz, axis=1, method="exact").pvalue
            if (p < alpha).mean() >= power:
                rows.append({"alpha": label, "Smallest standardized paired difference (dz)": f"{dz:.2f}"})
                break
    return markdown(rows)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Additional analyses requested by the reviewers")
    parser.add_argument("--raw-dir", type=Path, default=RAW_DIR, help="recordings used for the device order (default: %(default)s)")
    parser.add_argument("--out-file", type=Path, default=OUT_FILE, help="default: %(default)s")
    args = parser.parse_args(argv)
    if not any(args.raw_dir.glob("SQ*/S*")):
        parser.error(f"no recordings in {args.raw_dir}")
    data = pd.read_csv(paper.SOURCE_CSV)
    text = f"""# Supplementary analyses

## 1. Infrared data at the sampling rate of the webcam (30 Hz)

{sampling_rate(data)}

p values are uncorrected.

## 2. Device order inferred from the supplied recording start fields

These groups reflect the timestamps in this data release. The original acquisition order
and allocation procedure need independent verification before interpreting order effects.

{device_order(data, args.raw_dir)}

## 3. Sensitivity of a paired design with n = 10 (80% power)

{minimum_detectable_effect()}
"""
    args.out_file.write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
