"""
Figures of the results section, with the file names used in the paper.

    python plots.py [--source FILE] [--out-dir DIR]

It reads ``statistics_summary.csv`` (written by ``statistics.py``), so the
figures show the same means as the tables. The questionnaire figures are in
``plots_questionnaire.py``.
"""
import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parent
SOURCE = REPO_ROOT / "paper_results" / "tables" / "statistics_summary.csv"
OUT_DIR = REPO_ROOT / "paper_results" / "figs"

INK, MUTED = "#333333", "#555555"
DEVICES = [  # column of the summary, label, color, hatch, marker
    ("condition_a_mean", "Infrared/Tobii Pro Spark", "#E97132", "///", "o"),
    ("condition_b_mean", "Webcam/WebGazer.js", "#156082", "xxx", "s"),
]
DISTANCES = {"TC4": "50 cm", "TC5": "70 cm", "TC6": "90 cm"}

plt.rcParams.update({
    "font.family": "serif", "font.serif": ["Times New Roman", "STIXGeneral", "DejaVu Serif"], "mathtext.fontset": "stix",
    "font.size": 20, "axes.labelsize": 22, "axes.labelcolor": INK, "xtick.labelsize": 20, "ytick.labelsize": 18,
    "xtick.color": MUTED, "ytick.color": MUTED, "legend.fontsize": 17, "hatch.linewidth": 0.8, "savefig.dpi": 300,
})


class Figures:
    def __init__(self, summary, out_dir):
        self.summary = summary.set_index(["contrast", "metric"])
        self.out_dir = out_dir
        # Same MAE scale in every figure
        self.mae_top = float(np.ceil(summary.loc[summary["metric"] == "MAE", ["condition_a_mean", "condition_b_mean"]].max().max() * 1.15 / 100) * 100)

    def save(self, fig, name):
        fig.savefig(self.out_dir / name, bbox_inches="tight", facecolor="white")
        plt.close(fig)
        print(f"  {name}")

    def format_axis(self, ax, metric):
        if metric == "MAE":
            ax.set(ylabel="MAE (px)", ylim=(0, self.mae_top), yticks=np.arange(0, self.mae_top + 1, 100))
        else:
            ax.set(ylabel=f"{metric} (%)", ylim=(0, 112), yticks=np.arange(0, 101, 20))
        ax.grid(axis="y", linestyle="--", alpha=0.6)
        ax.set_axisbelow(True)

    def value_label(self, ax, x, y, metric, **kwargs):
        ax.annotate(f"{y:.2f}" + (" px" if metric == "MAE" else "%"), (x, y), textcoords="offset points",
                    **{"xytext": (0, 6), "ha": "center", "fontsize": 18, "fontweight": "bold", "color": INK, **kwargs})

    def device_bars(self, ax, contrast, metric):
        for x, (column, _, color, hatch, _) in enumerate(DEVICES):
            value = self.summary.loc[(contrast, metric), column]
            ax.bar(x, value, width=0.7, color=color, edgecolor=INK, hatch=hatch)
            self.value_label(ax, x, value, metric, fontsize=22)
        ax.set_xticks(range(len(DEVICES)), [d[1] for d in DEVICES])
        ax.set_xlim(-0.6, 1.6)
        self.format_axis(ax, metric)

    def distance_ticks(self, ax, metric):
        labels = []
        for contrast, distance in DISTANCES.items():
            n = self.summary.loc[(contrast, metric), "n_pairs"]
            labels.append(f"{contrast} ({distance})" + ("" if n == self.summary["n_pairs"].max() else f"\nn = {n}"))
        ax.set_xticks(range(len(DISTANCES)), labels)
        ax.set_xlabel("Test case (user-screen/device distance)")
        self.format_axis(ax, metric)

    def distance_bars(self, ax, metric):
        for i, (column, label, color, hatch, _) in enumerate(DEVICES):
            x = np.arange(len(DISTANCES)) + (i - 0.5) * 0.42
            values = [self.summary.loc[(c, metric), column] for c in DISTANCES]
            ax.bar(x, values, width=0.38, color=color, edgecolor=INK, hatch=hatch, label=label)
            for xi, v in zip(x, values):
                self.value_label(ax, xi, v, metric, fontsize=15)
        self.distance_ticks(ax, metric)

    def distance_lines(self, ax, metric):
        values = {d[0]: [self.summary.loc[(c, metric), d[0]] for c in DISTANCES] for d in DEVICES}
        for (column, label, color, _, marker), (other, *_) in zip(DEVICES, DEVICES[::-1]):
            ax.plot(range(len(DISTANCES)), values[column], color=color, marker=marker, markersize=10, linewidth=2.5, label=label)
            for x, (v, o) in enumerate(zip(values[column], values[other])):
                above = v > o or (v == o and column == "condition_a_mean")
                self.value_label(ax, x, v, metric, fontsize=15, xytext=(0, 10 if above else -24))
        ax.set_xlim(-0.35, len(DISTANCES) - 0.65)
        self.distance_ticks(ax, metric)

    def two_panels(self, name, contrast, metrics=("STMF", "MAE")):
        fig, axes = plt.subplots(1, 2, figsize=(16, 5.2))
        for ax, metric, letter in zip(axes, metrics, "ab"):
            self.device_bars(ax, contrast, metric)
            ax.set_title(f"{letter})", loc="left", fontsize=22)
        fig.tight_layout(w_pad=3)
        self.save(fig, name)

    def one_panel(self, name, contrast, metric):
        fig, ax = plt.subplots(figsize=(8.5, 5.2))
        self.device_bars(ax, contrast, metric)
        self.save(fig, name)

    def legend(self, fig, ax):
        fig.legend(*ax.get_legend_handles_labels(), loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=2, frameon=False)

    def distance_stmf_mae(self, name):
        fig, axes = plt.subplot_mosaic([["1a", "1a", "1b", "1b"], [".", "2", "2", "."]], figsize=(17, 11))
        self.distance_bars(axes["1a"], "STMF")
        self.distance_lines(axes["1b"], "STMF")
        self.distance_bars(axes["2"], "MAE")
        for key, ax in axes.items():
            ax.set_title(f"{key})", loc="left", fontsize=22)
        fig.tight_layout(w_pad=2, h_pad=2)
        self.legend(fig, axes["1a"])
        self.save(fig, name)

    def distance_eif(self, name):
        fig, axes = plt.subplots(1, 2, figsize=(17, 5.6))
        self.distance_bars(axes[0], "EIF")
        self.distance_lines(axes[1], "EIF")
        for ax, letter in zip(axes, "ab"):
            ax.set_title(f"{letter})", loc="left", fontsize=22)
        fig.tight_layout(w_pad=2)
        self.legend(fig, axes[0])
        self.save(fig, name)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Figures of the results section")
    parser.add_argument("--source", type=Path, default=SOURCE, help="default: %(default)s")
    parser.add_argument("--out-dir", type=Path, default=OUT_DIR, help="default: %(default)s")
    args = parser.parse_args(argv)
    args.out_dir.mkdir(parents=True, exist_ok=True)
    print(f"Figures in {args.out_dir}:")
    figures = Figures(pd.read_csv(args.source), args.out_dir)
    figures.two_panels("RQ1_TC1_STMF&MAE.png", "TC1")
    figures.two_panels("RQ1_TC2_STMF&MAE.png", "TC2")
    figures.two_panels("RQ2_TC3_STMF&MAE.png", "TC3")
    figures.one_panel("RQ2_TC3_EIF.png", "TC3", "EIF")
    figures.distance_stmf_mae("RQ3_TC4_TC5_TC6_STMF&MAE.png")
    figures.distance_eif("RQ3_TC4_TC5_TC6_EIF.png")
    figures.one_panel("RQ4_TC7_MTMF.png", "TC7", "MTMF")


if __name__ == "__main__":
    main()
