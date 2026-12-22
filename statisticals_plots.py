"""
Paired differences between both devices (infrared - webcam) with their 95% CI,
one figure per research question, with the file names used in the paper.

    python statisticals_plots.py [--source FILE] [--out-dir DIR]

The color is the device favored by the difference: a positive one favors the
infrared device in STMF, EIF and MTMF, and the webcam in MAE (it is an error).
Percentages and pixels are in separate panels.
"""
import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D

from plots import DEVICES, INK, MUTED, OUT_DIR, SOURCE

INFRARED, WEBCAM = DEVICES[0][2], DEVICES[1][2]


def panel(ax, rows, xlabel):
    y = np.arange(len(rows))[::-1]
    for yi, row in zip(y, rows.itertuples()):
        diff, low, high = row.paired_difference_mean, row.paired_difference_ci95_low, row.paired_difference_ci95_high
        favors_infrared = (diff < 0) if row.metric == "MAE" else (diff > 0)
        color = MUTED if diff == 0 else INFRARED if favors_infrared else WEBCAM
        ax.errorbar(diff, yi, xerr=[[diff - low], [high - diff]], fmt="o", markersize=11, color=color, elinewidth=2.4, capsize=6,
                    markerfacecolor=color if row.p_value_holm < 0.05 else "white", markeredgewidth=1.8)
    ax.axvline(0, color=MUTED, linestyle="--", linewidth=1.2, zorder=0)
    ax.set_yticks(y, [f"{r.contrast} · {r.metric}" + (f" (n = {r.n_pairs})" if r.n_pairs != 10 else "") for r in rows.itertuples()])
    ax.set_ylim(-0.7, len(rows) - 0.3)
    ax.set_xlabel(xlabel)
    ax.grid(axis="x", linestyle="--", alpha=0.5)
    ax.margins(x=0.08)


def make_figure(rows, path):
    is_mae = rows["metric"] == "MAE"
    parts = [(rows[~is_mae], "Infrared − Webcam (percentage points)"), (rows[is_mae], "Infrared − Webcam (px)")]
    parts = [p for p in parts if len(p[0])]
    height = 1.8 + 0.75 * max(len(p[0]) for p in parts)
    fig, axes = plt.subplots(1, len(parts), figsize=(8 * len(parts) + 1, height), squeeze=False)
    for ax, (part, xlabel) in zip(axes[0], parts):
        panel(ax, part, xlabel)
    fig.tight_layout(w_pad=2)
    handles = [
        Line2D([], [], marker="o", color=INFRARED, markersize=11, linewidth=2.4, label="Favors infrared"),
        Line2D([], [], marker="o", color=WEBCAM, markersize=11, linewidth=2.4, label="Favors webcam"),
        Line2D([], [], marker="o", color=INK, linestyle="", markersize=11, label="p < 0.05"),
        Line2D([], [], marker="o", color=INK, linestyle="", markerfacecolor="white", markersize=11, label="not significant"),
    ]
    fig.legend(handles=handles, loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=4 if len(parts) > 1 else 2, frameon=False)
    fig.savefig(path, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Figures of the paired differences")
    parser.add_argument("--source", type=Path, default=SOURCE, help="default: %(default)s")
    parser.add_argument("--out-dir", type=Path, default=OUT_DIR, help="default: %(default)s")
    args = parser.parse_args(argv)
    args.out_dir.mkdir(parents=True, exist_ok=True)
    for family, rows in pd.read_csv(args.source).groupby("family"):
        path = args.out_dir / f"{family.replace('SQ', 'RQ')}_paired_differences.png"
        make_figure(rows, path)
        print(f"  {path.name}")


if __name__ == "__main__":
    main()
