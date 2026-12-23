# Preprocessing: from the raw recordings to the UB logs

This folder generates the UB logs (UI events with the gaze fixations
interleaved) from `raw_data`, with the configuration described in the paper. It
can also run the configuration that generated the published `preprocessed_data`
and check the result against those files.

```
raw_data/<scenario>/<subject>/<recording>/
    pre-tobii_gazedata.csv ──(1) agosuitrack_postprocess.py──► tobii_gazedata.csv ─┐
    webgazer_gazedata.csv ─────────────────────────────────────────────────────────┤
    log.csv  (UI log, SmartRPA) ───────────────────────────────────────────────────┤
    <device>_properties.json  (start of the gaze recording) ───────────────────────┤
                                                                                    ▼
                                              (2) ubgi/gaze_monitoring.py  (I-DT fixations + merge)
                                                                                    ▼
                                     preprocessed_data/<subject>/<SQn>_<recording>.csv
```

## How to run it

From the root of the repository, with the environment of the main README
(`pip install -r requirements.txt`; nothing else is needed):

```bash
python -m preprocessing.run_preprocessing                      # raw_data -> UB logs, about 1 minute

python -m preprocessing.run_preprocessing --config published   # configuration of the published files
python -m preprocessing.verify_preprocessing                   # the previous output vs. the published preprocessed_data
```

Both scripts expect the dataset next to the repository (`../raw_data` and
`../preprocessed_data`); use `--raw-dir` and `--reference` if it is somewhere
else. Everything is written to `preprocessing/output/` (ignored by git):

| Path | Content |
| --- | --- |
| `output/preprocessed_data/` | the UB logs with the configuration of the paper, same layout as `preprocessed_data` |
| `output/published_config/preprocessed_data/` | the UB logs with `--config published` |
| `work/`, next to each of them | per recording: the copies that were processed and the intermediate files (`tobii_gazedata.csv`, `*_gazedata_postprocessed.csv`, `fixation.json`) |
| `output/published_config/verification_report.csv` | one row per file with the verdict and the number of cells that differ |

`raw_data` is never modified. Other options: `--only S9` (process a subset),
`--jobs N`, `--webgazer-y-offset`, `--tobii-step 2` (Tobii data reduced to 30 Hz),
`--help`.

## Where the code comes from

| File | Upstream | Changes |
| --- | --- | --- |
| `agosuitrack_postprocess.py` | [RPA-US/agosuitrack](https://github.com/RPA-US/agosuitrack) `postprocess.py`, commit `16484b7` (2024-10-17). MIT license | paths and screen resolution are arguments |
| `ubgi/eye_tracking_log_processing.py` | [RPA-US/screenrpa](https://github.com/RPA-US/screenrpa) `apps/behaviourmonitoring/log_mapping/`, branch `develop`, commit `438db04` (2025-01-10). CC BY-NC 4.0 | none, byte-identical |
| `ubgi/gaze_monitoring.py` | same repository, commit and folder | fixation detection and merge are copied line by line; only the Django plumbing around them is replaced (listed in the module docstring). The I-DT threshold and the sampling rate of Tobii are arguments |
| `webgazer_rescale.py` | variant of `rescale_gaze_points` from the file above | reconstructed, see next section |
| `run_preprocessing.py`, `verify_preprocessing.py` | written for this repository | |

UBGI is a snapshot of the behaviour-monitoring part of ScreenRPA. The public
[RPA-US/ubgi](https://github.com/RPA-US/ubgi) repository (v1.0) is an older
snapshot that cannot read the files of this study (no Tobii logs, no CSV UI
logs, different column names), so the code here is taken from the ScreenRPA
commit that does reproduce the published data.

## Configurations

| Parameter | Paper (default) | Published files (`--config published`) |
| --- | --- | --- |
| Screen | 21.5", 1920x1080 | same |
| Participant-screen distance | 50 cm; 70 or 90 cm in SQ3 (taken from the folder name) | same |
| I-DT dispersion threshold | `2 * distance * tan(0.5°)`, 1° of visual angle: 35 px at 50 cm, 49 px at 70 cm, 63 px at 90 cm. Same value as the AOI margin of `metrics.py` (`settings.py`) | `2 * distance * sin(1°)`, the code of ScreenRPA, about 2°: 70, 98 and 126 px |
| Minimum fixation duration | 100 ms: 6 samples for Tobii (60 Hz), 3 for WebGazer (30 Hz) | same |
| Timezone of the UI log | Europe/Madrid | same |
| WebGazer Y offset | none | 127 px |

**WebGazer Y offset.** ScreenRPA rescales the WebGazer points from the browser
viewport (1920x737.6) to the screen (1920x1080). The published UB logs were
generated with a local variant of that function that also moves every
on-screen point 127 px down and that is not in the ScreenRPA repository.
`webgazer_rescale.py` reconstructs it from the published data: with it, the 15
WebGazer recordings of S9, S10 and S4/SQ1 high density are regenerated exactly.
The configuration of the paper runs the function as it is in the repository: with
the offset, the WebGazer fixations are on average further below the clicks (about
206 px) than without it (about 79 px).

**Recordings without gaze data.** In S3 and S4 at 90 cm the Tobii device recorded
no valid sample. Their UB logs only hold the UI events, so the lost data are
counted by the EIF metric.

## What is reproduced

Result of `--config published` followed by `verify_preprocessing` on the 141
published files:

| Verdict | Tobii | WebGazer | Meaning |
| --- | ---: | ---: | --- |
| identical | 45 | 13 | every cell is written the same |
| identical values | 12 | 2 | same values; some floats are written differently (`943` / `943.0`, last decimal) because the published files were re-saved with pandas when they were anonymised |
| random Y offset | 0 | 50 | everything is the same except the Y of the fixations (below) |
| different | 13 | 5 | explained file by file below |
| not generated | 1 | 0 | explained below |

The first column (row number) and `typed_word` (replaced when the data were
anonymised) are not compared. The `tobii_gazedata.csv` regenerated in step (1)
is byte-identical to the one shipped in `raw_data` for the 70 Tobii recordings.

### Random Y offset in the WebGazer fixations of S1-S8

In the published WebGazer files of S1 to S8 (all except S4/SQ1 high density)
the Y coordinate of the fixations was changed after the UB log was generated.
With `g` the regenerated value and `p` the published one:

- `p = g - 127 - r`, with `r` a whole number between 87 and 127 that is
  different for each fixation;
- `p = g - 127` for fixations near the top of the screen, where the above
  would be negative, and `p = g` when `g = 0`.

Rows, timestamps, X coordinates and number of gaze samples are identical. The
rule holds for every one of the 9,634 fixations of the 53 files that can be
compared row by row. `r` follows no sequence that could be regenerated: it is
not shared between files, and the two published copies of the same session
(`S1/SQ2_webgazer_alternance_buttons` and `S2/SQ2_webgazer_alternance_buttons`,
see below) carry different values. The step is not part of ScreenRPA, UBGI or
this repository, so these files can be checked against the rule but not
rebuilt bit by bit.

In other words, taking the rescaled points without any offset as the
reference: the published fixations of S1-S8 are 87 to 127 px higher on the
screen, and those of S9, S10 and S4/SQ1 high density are 127 px lower.

### Files that are not regenerated from `raw_data`

| Published file | Why it differs |
| --- | --- |
| `S2/SQ2_tobii_alternance_buttons`, `S2/SQ2_webgazer_alternance_buttons` | the published files hold the session of S1 (the Tobii one is a byte-identical copy of `S1/SQ2_tobii_alternance_buttons`). `raw_data` holds the recordings of S2, which are a different session |
| `S2/SQ2_tobii_alternance_buittons` (not generated) | stray duplicate of the previous Tobii file |
| `S4/SQ3_tobii_position_70cm` | was processed with a distance of 50 cm instead of 70 (identical when run with 50) |
| `S1/SQ3_tobii_position_90cm`, `S7/SQ1_webgazer_form_density_high` | generated from the UI log before its timestamps were moved 600 ms back (`fix_log_time.py`); `raw_data` holds the corrected log. The S1 file also keeps one malformed row (shifted columns) that is repaired in `raw_data`. In the S7 file the last two UI events and the fixations after them were removed |
| `S1/SQ1_tobii_form_density_high` | three UI events (14:07:12, 14:07:13, 14:07:28) and the fixations that follow the events of 14:07:26 and 14:07:28 were removed after generation; the rest is identical |
| `S3/SQ1_tobii_form_density_high` (5 events), `S3/SQ1_tobii_form_density_low` (1), `S3/SQ3_tobii_position_70cm` (2), `S4/SQ3_webgazer_position_90cm` (1), `S5/SQ1_tobii_form_density_high` (3), `S5/SQ1_webgazer_form_density_high` (1), `S6/SQ1_tobii_form_density_high` (4), `S8/SQ1_tobii_form_density_high` (1), `S8/SQ1_webgazer_form_density_high` (2), `S9/SQ1_tobii_form_density_high` (2) | the coordinates of some UI events (clicks and keystrokes) differ from the raw UI log by 1 to 47 px (the S4 event has no coordinates in the raw log); fixations and everything else are identical. 18 of the 22 events are outside every AOI of `configuration/` with the raw coordinates and inside one with the published ones |
| `S3/SQ3_tobii_position_90cm`, `S4/SQ3_tobii_position_90cm` | no valid gaze sample, only UI events in both cases. The published files contain six UI events, with the screenshots of the 70 cm recording of the same participant, and no fixations |

### Logs of `raw_data` with timestamps in whole seconds

The `log.csv` of S2 in SQ1, SQ3 and SQ4 and of `SQ4_rpm/S6/webgazer_rpm` have
whole-second timestamps (`.000`) and only the file name of each screenshot.
Those of S2 were recovered from the working copies of this pipeline, and the
one of S6 from its published UB log. The result is the same, because the UB-log
generator discards the milliseconds. S2 used both devices at the same time in
those three scenarios, so its Tobii and WebGazer recordings share the UI log.
