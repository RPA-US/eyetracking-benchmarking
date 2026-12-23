# eyetracking-benchmarking
Analyzing experimental data comparing the performance of professional eyetrackers and webcam-based eyetrackers.

## Authors
Publication Name: Comparing Infrared and Webcam Eye Tracking for User Behavior Mining in Office Contexts
Journal: [Array](https://www.sciencedirect.com/journal/array)
DOI: https://doi.org/10.5281/zenodo.25546649
- [Manuel García-Romero](https://scholar.google.com/citations?hl=es&user=eu0urvcAAAAJ)-(https://orcid.org/0000-0003-2113-3497)
- [Antonio Martínez-Rojas](https://scholar.google.com/citations?user=qhMxtwMAAAAJ&hl=es&oi=ao)-(https://orcid.org/0000-0002-2782-9893)
- [Andrés Jiménez Ramírez](https://scholar.google.com/citations?user=qxRi-4gAAAAJ&hl=es&oi=ao)-(https://orcid.org/0000-0001-8657-992X)
- [José González Enríquez](https://scholar.google.com/citations?user=uMfdKyEAAAAJ&hl=es&oi=ao)-(https://orcid.org/0000-0002-2631-5890)

## Reproducibility

Steps 1–8 reproduce the reference analysis of SQ1–SQ4 from raw recordings. Run the commands from the repository root in order. No GPU or eye tracker is required. Only the historical SQ5 plots in step 8 require LaTeX, Ghostscript and dvipng.

### Step 1. Get the code

You need [Git](https://git-scm.com/) and Python 3.10. These steps were tested with that version on Windows 10 and Linux (Debian). Record the branch, commit and data release used for a comparison.

```bash
git clone https://github.com/RPA-US/eyetracking-benchmarking.git
cd eyetracking-benchmarking
```

### Step 2. Get the data

Download the dataset from Zenodo (<https://doi.org/10.5281/zenodo.25546649>), extract it, and place the `raw_data` folder **next to** the repository, not inside it:

```
<any folder>/
├── eyetracking-benchmarking/        this repository
└── raw_data/
    ├── SQ1_static_form/S1 ... S10/  TC1: *_form_density_low, TC2: *_form_density_high
    ├── SQ2_alternance/S1 ... S10/   TC3: *_alternance_buttons
    ├── SQ3_position/S1 ... S10/     TC4: *_position_50cm, TC5: *_position_70cm, TC6: *_position_90cm
    └── SQ4_rpm/S1 ... S10/          TC7: *_rpm
```

There are 140 recordings: 10 participants x 7 test cases x 2 devices. The name of each recording folder starts with the device, `tobii` (infrared) or `webgazer` (webcam). The scripts read three files from each one:

| File | Content |
| --- | --- |
| `log.csv` | UI log: clicks and keystrokes with their time and coordinates |
| `pre-tobii_gazedata.csv` or `webgazer_gazedata.csv` | gaze samples as recorded by the device |
| `tobii_properties.json` or `webgazer_properties.json` | start time of the gaze recording |

If folder `raw_data` is somewhere else, add `--raw-dir <path>` to the command of step 4.

### Step 3. Create the environment

Windows (PowerShell):

```powershell
py -3.10 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

If PowerShell blocks the activation script, run `Set-ExecutionPolicy -Scope Process Bypass` first; it only affects that window.

macOS / Linux:

```bash
python3.10 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

### Step 4. Raw recordings to UB logs

```bash
python -m preprocessing.run_preprocessing --jobs 3
```

- **What it does:** UBGI detects fixation clusters (I-DT, 1 degree of visual angle) and interleaves them with UI events. The nominal 100 ms minimum uses six rows at 60 Hz or three at 30 Hz. The reference code can count missing positions toward this minimum.
- **Output:** `preprocessing/output/preprocessed_data/<subject>/<SQn>_<recording>.csv`, one row per UI event or fixation.
- **Expected:** the first line says `140 recordings` and the last one `140 UB logs written to ..., 0 recordings not processed`. Two `NO GAZE` messages (S3 and S4, infrared, 90 cm) are normal: the device recorded no valid sample there.

### Step 5. UB logs to matched fixations

```bash
python metrics.py
```

- **What it does:** decides whether each fixation falls on the UI element of the event that follows it, using the areas of interest in `configuration/` and a margin of 1 degree. The rules are at the top of `metrics.py`.
- **Output:** `output/postprocessed_data/<subject>/<SQn>_<recording>_postprocessed.csv`.
- **Expected:** `140 postprocessed UB logs written to ...`. The next two lines report the UI events outside every area of interest; they are not errors.

### Step 6. Metrics of each recording

```bash
python results.py
```

- **What it does:** computes the metrics of each recording: STMF (MTMF in SQ4), MAE and EIF. The definitions are at the top of `results.py`.
- **Output:** `data/combined_data.csv`, one row per participant and recording. In this file STMF and MTMF are the column `%MatchingFixations`, and EIF is `%EventsWithFixations`.
- **Expected:** `140 recordings -> ...`.

### Step 7. Statistical tests and tables

```bash
python statistics.py
```

- **What it does:** compares both devices with an exact Wilcoxon signed-rank test per case and metric, Holm correction within each SQ, pointwise 95% t intervals for means and rank-biserial correlations. Paired differences are rounded to the source precision of 0.01 before assigning ranks to tied values.
- **Output:** four files in `paper_results/tables/`, listed below.
- **Expected:** `17 comparisons -> ...`.

### Step 8. Figures

```bash
python plots.py
python statisticals_plots.py
python plots_questionnaire.py
```
- **Output:** 11 PNG files in `paper_results/figs/`, 7 from the first command and 4 from the second. Both read the table written in step 7.
- The third command writes 11 historical JPG panels to `paper_results/figs/figs_questionnaire/`. It uses manually entered percentages and counts.

### Where each result of the paper is

The prefix `RQn` in the name of a figure stands for SQn.

| Result | File in `paper_results/` | Script |
| --- | --- | --- |
| SQ1 to SQ4, paired comparisons (CI, W, p, r) | `tables/paired_comparisons.tex`; same content in `tables/statistics_paper_table.md` | `statistics.py` |
| SQ1 to SQ4, mean of each metric per device and test case | `tables/experiment_results.tex` | `statistics.py` |
| SQ1 to SQ4, all the values without rounding | `tables/statistics_summary.csv` | `statistics.py` |
| SQ1 (TC1, TC2) | `figs/RQ1_TC1_STMF&MAE.png`, `figs/RQ1_TC2_STMF&MAE.png` | `plots.py` |
| SQ2 (TC3) | `figs/RQ2_TC3_STMF&MAE.png`, `figs/RQ2_TC3_EIF.png` | `plots.py` |
| SQ3 (TC4, TC5, TC6) | `figs/RQ3_TC4_TC5_TC6_STMF&MAE.png`, `figs/RQ3_TC4_TC5_TC6_EIF.png` | `plots.py` |
| SQ4 (TC7) | `figs/RQ4_TC7_MTMF.png` | `plots.py` |
| SQ1 to SQ4, paired differences | `figs/RQ1_paired_differences.png` ... `figs/RQ4_paired_differences.png` | `statisticals_plots.py` |

### Optional A. Supplementary analyses

After steps 4–6, reduce infrared data to a nominal 30 Hz, derive device order from recording times and simulate design sensitivity.

```bash
python -m preprocessing.run_preprocessing --jobs 3 --tobii-step 2 --only tobii --out-dir preprocessing/output/tobii_30hz/preprocessed_data
python metrics.py --in-dir preprocessing/output/tobii_30hz/preprocessed_data --out-dir preprocessing/output/tobii_30hz/postprocessed_data
python results.py --in-dir preprocessing/output/tobii_30hz/postprocessed_data --out-file preprocessing/output/tobii_30hz/combined_data.csv
python supplementary_analyses.py
```

- **Output:** `paper_results/tables/supplementary_analyses.md`, with unadjusted p values.
- Check the preprocessing summary before continuing. In the local run 68 of 70 infrared recordings produced logs. S1 and S9 failed in TC6 at 90 cm. The rate analysis excludes TC6 in full and uses ten complete pairs for each remaining comparison. Investigate any other failures or stale files before calculating statistics.
- Device order in this output comes only from the recording start fields of the supplied files. Check the original session records before using it as an allocation variable.


## Project Structure

- `configuration/`: areas of interest (AOIs) of each scenario.
- `preprocessing/`: from the raw recordings to the UB logs: AGOSUITRACK post-processing of the Tobii gaze data and UBGI / ScreenRPA fixation detection and merge with the UI log.
- `metrics.py`, `results.py`, `statistics.py`, `plots.py`, `statisticals_plots.py`: steps 5 to 8 of [Reproducibility](#reproducibility).
- `settings.py`: screen and visual angle (1 degree, for both the fixation detection and the AOI margin).
- `data/combined_data.csv`: metrics of every recording. `paper_results/`: tables and figures.

## Acknowledgments

This research was supported by the MERIS project PID2025-168494OB-C31 funded by MICIU/AEI/10.13039/501100011033.
