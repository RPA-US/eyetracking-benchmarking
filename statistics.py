"""
Paired comparisons between both devices: ``data/combined_data.csv`` -> tables of the paper.

    python statistics.py [--source FILE] [--out-dir DIR]

Every comparison only uses the participants with a value for both devices
(``n_pairs``), and its means are the ones shown in the tables and the figures.
"""
import argparse
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats


REPO_ROOT = Path(__file__).resolve().parent
SOURCE_CSV = REPO_ROOT / "data" / "combined_data.csv"
OUTPUT_DIR = REPO_ROOT / "paper_results" / "tables"
SUMMARY_CSV = "statistics_summary.csv"
PAPER_MD = "statistics_paper_table.md"
PAIRED_TEX = "paired_comparisons.tex"    # Table tab:paired_results of the paper
VALUES_TEX = "experiment_results.tex"    # Table table:eval_results of the paper
INFRARED = "Infrared/Tobii Pro Spark"
WEBCAM = "Webcam/WebGazer.js"


@dataclass(frozen=True)
class Comparison:
    family: str
    contrast: str
    metric_column: str
    metric_label: str
    filename_a: str
    filename_b: str
    condition_a: str
    condition_b: str


METRIC_COLUMNS = {"STMF": "%MatchingFixations", "MTMF": "%MatchingFixations", "EIF": "%EventsWithFixations", "MAE": "MAE"}
TEST_CASES = [  # family, test case, recording ({} is the device), metrics
    ("SQ1", "TC1", "SQ1_{}_form_density_low", ["STMF", "MAE"]),
    ("SQ1", "TC2", "SQ1_{}_form_density_high", ["STMF", "MAE"]),
    ("SQ2", "TC3", "SQ2_{}_alternance_buttons", ["STMF", "EIF", "MAE"]),
    ("SQ3", "TC4", "SQ3_{}_position_50cm", ["STMF", "EIF", "MAE"]),
    ("SQ3", "TC5", "SQ3_{}_position_70cm", ["STMF", "EIF", "MAE"]),
    ("SQ3", "TC6", "SQ3_{}_position_90cm", ["STMF", "EIF", "MAE"]),
    ("SQ4", "TC7", "SQ4_{}_rpm", ["MTMF"]),
]
COMPARISONS = [
    Comparison(family, contrast, METRIC_COLUMNS[metric], metric, recording.format("tobii") + "_postprocessed.csv",
               recording.format("webgazer") + "_postprocessed.csv", INFRARED, WEBCAM)
    for family, contrast, recording, metrics in TEST_CASES for metric in metrics
]

METRIC_ORDER = {"STMF": 0, "MTMF": 0, "EIF": 1, "MAE": 2}


def summarize_by_subject(df, metric):
    return df.groupby("Subject")[metric].mean().sort_index().dropna()


def paired_vectors(df, filename_a, filename_b, metric):
    a = summarize_by_subject(df[df["Filename"] == filename_a], metric)
    b = summarize_by_subject(df[df["Filename"] == filename_b], metric)
    common = a.index.intersection(b.index)
    return a.loc[common].astype(float), b.loc[common].astype(float)


def mean_ci95(values):
    arr = np.asarray(values, dtype=float)
    arr = arr[~np.isnan(arr)]
    n = arr.size
    mean = float(np.mean(arr)) if n else np.nan
    if n < 2:
        return mean, np.nan, np.nan
    sem = stats.sem(arr)
    if not np.isfinite(sem) or sem == 0:
        return mean, mean, mean
    margin = stats.t.ppf(0.975, n - 1) * sem
    return mean, float(mean - margin), float(mean + margin)


def rank_biserial_from_diffs(diffs):
    diffs = np.asarray(diffs, dtype=float)
    diffs = diffs[~np.isnan(diffs)]
    diffs = diffs[diffs != 0]
    if diffs.size == 0:
        return 0.0
    ranks = stats.rankdata(np.abs(diffs))
    positive = ranks[diffs > 0].sum()
    negative = ranks[diffs < 0].sum()
    total = positive + negative
    return float((positive - negative) / total) if total else 0.0


def paired_wilcoxon(a, b):
    # results.py stores metrics to hundredths. Restore that precision after
    # subtraction so equal absolute differences get the same signed rank.
    diffs = np.round(np.asarray(a, dtype=float) - np.asarray(b, dtype=float), 2)
    diffs = diffs[~np.isnan(diffs)]
    diffs = diffs[diffs != 0]
    if diffs.size == 0:
        return 0.0, 1.0, 0.0
    result = stats.wilcoxon(diffs, zero_method="wilcox", alternative="two-sided", method="auto")
    return float(result.statistic), float(result.pvalue), rank_biserial_from_diffs(diffs)


def holm_adjust(p_values):
    p_values = np.asarray(p_values, dtype=float)
    n = len(p_values)
    order = np.argsort(p_values)
    adjusted = np.empty(n, dtype=float)
    running_max = 0.0
    for rank, idx in enumerate(order):
        adj = (n - rank) * p_values[idx]
        running_max = max(running_max, adj)
        adjusted[idx] = min(running_max, 1.0)
    return adjusted


def build_results(df):
    rows = []
    for item in COMPARISONS:
        a, b = paired_vectors(df, item.filename_a, item.filename_b, item.metric_column)
        common = a.index.intersection(b.index)
        a = a.loc[common]
        b = b.loc[common]
        diff = a.values - b.values
        a_mean, a_low, a_high = mean_ci95(a.values)
        b_mean, b_low, b_high = mean_ci95(b.values)
        diff_mean, diff_low, diff_high = mean_ci95(diff)
        stat, p_value, effect = paired_wilcoxon(a.values, b.values)
        rows.append({
            "family": item.family,
            "contrast": item.contrast,
            "metric": item.metric_label,
            "metric_column": item.metric_column,
            "condition_a": item.condition_a,
            "condition_b": item.condition_b,
            "filename_a": item.filename_a,
            "filename_b": item.filename_b,
            "n_pairs": int(len(common)),
            "condition_a_mean": a_mean,
            "condition_a_ci95_low": a_low,
            "condition_a_ci95_high": a_high,
            "condition_b_mean": b_mean,
            "condition_b_ci95_low": b_low,
            "condition_b_ci95_high": b_high,
            "paired_difference_mean": diff_mean,
            "paired_difference_ci95_low": diff_low,
            "paired_difference_ci95_high": diff_high,
            "test_name": "Wilcoxon signed-rank",
            "statistic": stat,
            "p_value": p_value,
            "effect_size_name": "rank-biserial r",
            "effect_size_value": effect,
        })
    results = pd.DataFrame(rows)
    results["p_value_holm"] = results.groupby("family")["p_value"].transform(lambda s: holm_adjust(s.to_numpy()))
    results["contrast_num"] = results["contrast"].str.replace("TC", "", regex=False).astype(int)
    results["metric_rank"] = results["metric"].map(METRIC_ORDER).fillna(99).astype(int)
    results = results.sort_values(["family", "contrast_num", "metric_rank", "metric"])
    return results.drop(columns=["contrast_num", "metric_rank"])


def format_ci(mean, low, high):
    if pd.isna(low) or pd.isna(high):
        return f"{mean:.2f}"
    return f"{mean:.2f} [{low:.2f}, {high:.2f}]"


def build_paper_table(results):
    table = pd.DataFrame(
        {
            "SQ/TC": results["family"] + "-" + results["contrast"],
            "Metric": results["metric"],
            "n": results["n_pairs"],
            "Infrared (CI)": [format_ci(m, l, h) for m, l, h in zip(results["condition_a_mean"], results["condition_a_ci95_low"], results["condition_a_ci95_high"])],
            "Webcam (CI)": [format_ci(m, l, h) for m, l, h in zip(results["condition_b_mean"], results["condition_b_ci95_low"], results["condition_b_ci95_high"])],
            "Δ (CI)": [format_ci(m, l, h) for m, l, h in zip(results["paired_difference_mean"], results["paired_difference_ci95_low"], results["paired_difference_ci95_high"])],
            "W": [f"{w:g}" for w in results["statistic"]],
            "p": [f"{p:.3f}" for p in results["p_value_holm"]],
            "r": [f"{r:.3f}" for r in results["effect_size_value"]],
        }
    )
    return table


def write_markdown_table(table):
    lines = ["# Statistics Summary", "", "Note: p values are Holm-adjusted within each SQ.", ""]
    lines.append("| " + " | ".join(table.columns) + " |")
    lines.append("| " + " | ".join(["---"] * len(table.columns)) + " |")
    for _, row in table.iterrows():
        lines.append("| " + " | ".join(str(row[col]) for col in table.columns) + " |")
    return "\n".join(lines) + "\n"


def better_device(row):
    """Devices whose value is highlighted: lower is better for MAE, higher for the rest."""
    a, b = round(row["condition_a_mean"], 2), round(row["condition_b_mean"], 2)
    if a == b:
        return True, True
    return ((a < b), (a > b)) if row["metric"] == "MAE" else ((a > b), (a < b))


def bold(text, condition):
    return rf"\textbf{{{text}}}" if condition else text


def build_paired_tex(results):
    lines = [r"""\begin{table}[!p]
\centering
\caption{Reference analysis. Means and pointwise 95\% confidence intervals for $n$ paired participants. $\Delta$ is infrared minus webcam, in percentage points or pixels (MAE). Bold indicates the higher mean for coverage and matching, or the lower mean for MAE. $W$ is the signed-rank statistic, $p$ is adjusted by Holm within each SQ and $r$ is the rank-biserial correlation.}
\setlength{\tabcolsep}{3pt}
\medskip
\renewcommand{\arraystretch}{1.2}
\label{tab:paired_results}
\resizebox{\textwidth}{!}{%
\begin{tabular}{llccccccc}
\hline
SQ--TC & Metric & $n$ & Infrared & Webcam & $\Delta$ & $W$ & $p$ & $r$ \\
\hline\noalign{\vskip 6pt}"""]
    previous = None
    for _, row in results.iterrows():
        if row["contrast"] != previous:
            lines.append("")
            previous = row["contrast"]
        best_a, best_b = better_device(row)
        cells = [f"{row['family']}-{row['contrast']}", row["metric"], str(row["n_pairs"])]
        for prefix, best in (("condition_a", best_a), ("condition_b", best_b), ("paired_difference", False)):
            mean = bold(f"{row[f'{prefix}_mean']:.2f}", best)
            lo, hi = row[f"{prefix}_ci95_low"], row[f"{prefix}_ci95_high"]
            cells.append(r"\shortstack{" + mean + r" \\ {\small [" + f"{lo:.2f}, {hi:.2f}" + r"]}}")
        p = "$<$0.001" if row["p_value_holm"] < 0.0005 else f"{row['p_value_holm']:.3f}"
        cells += [f"{row['statistic']:g}", p, f"{row['effect_size_value']:.2f}"]
        lines.append(" & ".join(cells) + r" \\[4pt]")
    lines.append(r"""
\hline
\end{tabular}%
}
\end{table}""")
    return "\n".join(lines) + "\n"


def build_values_tex(results):
    """Same means as the paired table, arranged by device."""
    metrics = ["STMF", "MAE", "EIF", "MTMF"]
    lines = [r"""\renewcommand{\arraystretch}{1.5}
\begin{table}[h!]
    \centering
    \resizebox{\textwidth}{!}{
    \begin{tabular}{ccrrrr}
        \hline
        \textbf{Device} & \textbf{Test Case} & \textbf{STMF (\%)} & \textbf{MAE (px)} & \textbf{EIF (\%)} & \textbf{MTMF (\%)} \\
        \hline"""]
    for index, (prefix, title, name) in enumerate((("condition_a", "Infrared Device", "Tobii Pro Spark"),
                                                   ("condition_b", "Webcam-based Software", "WebGazer.js"))):
        lines.append(rf"        \multirow{{7}}{{*}}{{\shortstack{{\textbf{{{title}}} \\ {name}}}}}")
        for _, contrast, _, _ in TEST_CASES:
            cells = [contrast]
            for metric in metrics:
                row = results[(results["contrast"] == contrast) & (results["metric"] == metric)]
                cells.append("-" if row.empty else bold(f"{row.iloc[0][f'{prefix}_mean']:.2f}", better_device(row.iloc[0])[index]))
            lines.append("        & " + " & ".join(cells) + r" \\")
        lines.append(r"        \hline")
    n_tc6 = results.loc[(results["contrast"] == "TC6") & (results["metric"] == "STMF"), "n_pairs"].item()
    lines.append(r"""    \end{tabular}}
    \caption{Metric values obtained in the experiment. STMF (\%): Single Target Matching Fixations. MAE (px): Mean Absolute Error in pixels. EIF (\%): Events Including Fixations. MTMF (\%): Multiple Targets Matching Fixations. Best results for each metric are highlighted in bold. STMF and MAE in TC6 only include the """ + str(n_tc6) + r""" participants for whom the infrared device recorded at least one fixation.}
    \label{table:eval_results}
\end{table}""")
    return "\n".join(lines) + "\n"


def main(argv=None):
    parser = argparse.ArgumentParser(description="Paired comparisons between both devices")
    parser.add_argument("--source", type=Path, default=SOURCE_CSV, help="default: %(default)s")
    parser.add_argument("--out-dir", type=Path, default=OUTPUT_DIR, help="default: %(default)s")
    args = parser.parse_args(argv)
    results = build_results(pd.read_csv(args.source))
    args.out_dir.mkdir(parents=True, exist_ok=True)
    results.to_csv(args.out_dir / SUMMARY_CSV, index=False)
    for name, text in ((PAPER_MD, write_markdown_table(build_paper_table(results))),
                       (PAIRED_TEX, build_paired_tex(results)), (VALUES_TEX, build_values_tex(results))):
        (args.out_dir / name).write_text(text, encoding="utf-8")
    print(f"{len(results)} comparisons -> {args.out_dir}")


if __name__ == "__main__":
    main()
