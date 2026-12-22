# eyetracking-benchmarking
Analyzing experimental data comparing the performance of professional eyetrackers and webcam-based eyetrackers.

## Authors
Publication Name: Comparing Infrared and Webcam Eye Tracking for User Behavior Mining in Office Contexts
Journal: WIP
DOI: WIP

- [Manuel García-Romero](https://scholar.google.com/citations?hl=es&user=eu0urvcAAAAJ)
- [Antonio Martínez-Rojas](https://scholar.google.com/citations?user=qhMxtwMAAAAJ&hl=es&oi=ao)
- [Andrés Jiménez Ramírez](https://scholar.google.com/citations?user=qxRi-4gAAAAJ&hl=es&oi=ao)
- [José González Enríquez](https://scholar.google.com/citations?user=uMfdKyEAAAAJ&hl=es&oi=ao)

## Reproducibility

These steps regenerate every table and figure of SQ1 to SQ4 from the raw recordings. Run all the commands from the root of this repository, in this order. The installation takes about one minute and the whole analysis (steps 4 to 8) about one more on a desktop computer. No GPU, eye tracker or LaTeX installation is needed.

### Step 1. Get the code

You need [Git](https://git-scm.com/) and Python 3.10. These steps were tested with that version on Windows 10 and Linux (Debian). Use `git clone` and not the ZIP download: step 9 compares your results with the committed ones through Git.

```bash
git clone https://github.com/RPA-US/eyetracking-benchmarking.git
cd eyetracking-benchmarking
```

### Step 2. Get the data

Download the dataset from Zenodo (<https://doi.org/10.5281/zenodo.19442493>), extract it, and place the `raw_data` folder **next to** the repository, not inside it:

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

If `raw_data` is somewhere else, add `--raw-dir <path>` to the command of step 4. The scripts never modify it.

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
python -m preprocessing.run_preprocessing
```

- **What it does:** detects the gaze fixations of each recording (I-DT, 1 degree of visual angle, minimum duration of 100 ms) and interleaves them with the UI events.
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

- **What it does:** compares both devices with an exact Wilcoxon signed-rank test per test case and metric, with Holm correction within each SQ, 95% confidence intervals and the rank-biserial correlation.
- **Output:** four files in `paper_results/tables/`, listed below.
- **Expected:** `17 comparisons -> ...`.

### Step 8. Figures

```bash
python plots.py
python statisticals_plots.py
```

- **Output:** 11 PNG files in `paper_results/figs/`, 7 from the first command and 4 from the second. Both read the table written in step 7.

### Step 9. Check the results

Steps 6 to 8 overwrite the files that come with the repository, so Git shows whether your results are the same:

```bash
git diff --ignore-cr-at-eol --exit-code -- data/combined_data.csv paper_results/tables
```

**No output means that every value is identical.** Otherwise, Git prints the lines that differ. `git status` may list the figures as modified even when they show the same values: the compression of the PNG files depends on the installed libraries, and the text is drawn with another font (STIX) if Times New Roman is not installed, which is common on Linux. To go back to the files of the repository:

```bash
git checkout -- data/combined_data.csv paper_results
```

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

SQ5 is a questionnaire, so it does not come from the recordings. `plots_questionnaire.py` draws its figures in `output/figs_questionnaire/` from the percentages typed in the script. It is the only script that needs [LaTeX](https://miktex.org/download), [ghostscript](https://ghostscript.com/) and [dvipng](https://www.nongnu.org/dvipng/).

### Optional A. Supplementary analyses

Infrared data at 30 Hz (the sampling rate of the webcam), order of the devices and sensitivity of the design. Run steps 4 to 6 first; these commands take less than one minute:

```bash
python -m preprocessing.run_preprocessing --tobii-step 2 --only tobii --out-dir preprocessing/output/tobii_30hz/preprocessed_data
python metrics.py --in-dir preprocessing/output/tobii_30hz/preprocessed_data --out-dir preprocessing/output/tobii_30hz/postprocessed_data
python results.py --in-dir preprocessing/output/tobii_30hz/postprocessed_data --out-file preprocessing/output/tobii_30hz/combined_data.csv
python supplementary_analyses.py
```

- **Output:** `paper_results/tables/supplementary_analyses.md`. The command of step 9 also checks this file.
- **Expected:** the first command writes 68 of the 70 UB logs and reports two as `FAILED` (S1 and S9, infrared, 90 cm): with half of the samples they have no fixations left. This does not affect the result, because TC6 is not part of the 30 Hz analysis.
- If `raw_data` is somewhere else, add `--raw-dir <path>` to the first and the last command.

### Optional B. Compare with the published UB logs

The `preprocessed_data` folder of the dataset holds the UB logs of the first submission, generated with a different configuration. To regenerate them and compare, place that folder next to `raw_data` and run:

```bash
python -m preprocessing.run_preprocessing --config published
python -m preprocessing.verify_preprocessing
```

Some of the files differ, and the second command then ends with exit code 1. The reason for each difference is in [preprocessing/README.md](preprocessing/README.md).

## Project Structure

- `configuration/`: areas of interest (AOIs) of each scenario.
- `preprocessing/`: from the raw recordings to the UB logs: AGOSUITRACK post-processing of the Tobii gaze data and UBGI / ScreenRPA fixation detection and merge with the UI log.
- `metrics.py`, `results.py`, `statistics.py`, `plots.py`, `statisticals_plots.py`: steps 5 to 8 of [Reproducibility](#reproducibility).
- `settings.py`: screen and visual angle (1 degree, for both the fixation detection and the AOI margin).
- `data/combined_data.csv`: metrics of every recording. `paper_results/`: tables and figures.
- `tests/`, `data/data_collection/`: files of the first submission. They are not used by the scripts; some files in `tests/` belong to a different participant.

## License

This research was supported by the EQUAVEL project PID2022-137646OB-C31, funded
by MICIU/AEI/10.13039/501100011033 and by FEDER, UE; and the
grant FPU20/05984 funded by MICIU/AEI/10.13039/501100011033 and by FSE+.