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

To execute this, you can create a virtual environment (tested with Python 3.10 and the versions in `requirements.txt`):

Create a virtual environment in the current folder:

```bash
python -m venv .venv
```

3. Activate the virtual environment:
    - On Windows:
        
```bash
.venv\Scripts\activate
```
    - On macOS/Linux:
        
```bash
source .venv/bin/activate
```

4. Make sure the virtual environment is activated. You should see the name of the virtual environment in the terminal prompt.

5. Select the Python interpreter of the virtual environment in Visual Studio Code:
    - Open the command palette and run the command **Python: Select Interpreter**.

Run the following command to install the required packages:

```bash
pip install -r requirements.txt
```

## Running the Project

The dataset (`raw_data`) is expected next to this repository; `run_preprocessing` and `supplementary_analyses.py` accept another location with `--raw-dir`. From the root of the repository:

```bash
python -m preprocessing.run_preprocessing   # raw_data -> UB logs (preprocessing/output/preprocessed_data)
python metrics.py                           # UB logs -> postprocessed UB logs (output/postprocessed_data)
python results.py                           # -> metrics per recording (data/combined_data.csv)
python statistics.py                        # -> tables of the paper (paper_results/tables)
python plots.py                             # -> figures of the paper (paper_results/figs)
python statisticals_plots.py                # -> figures of the paired differences (paper_results/figs)
```

The whole chain takes about one minute. The rules used to compute the metrics are documented at the top of `metrics.py` and `results.py`.

Optional:

- `supplementary_analyses.py`: sampling rate, device order and sensitivity (the commands it needs are in the file).
- `plots_questionnaire.py`: figures of the questionnaire. It needs [LaTeX](https://miktex.org/download), [ghostscript](https://ghostscript.com/) and [dvipng](https://www.nongnu.org/dvipng/).
- To regenerate the published `preprocessed_data` and compare it, see [preprocessing/README.md](preprocessing/README.md).

## Project Structure

- `configuration/`: areas of interest (AOIs) of each scenario.
- `preprocessing/`: from the raw recordings to the UB logs: AGOSUITRACK post-processing of the Tobii gaze data and UBGI / ScreenRPA fixation detection and merge with the UI log.
- `metrics.py`, `results.py`, `statistics.py`, `plots.py`, `statisticals_plots.py`: see above.
- `settings.py`: screen and visual angle (1 degree, for both the fixation detection and the AOI margin).
- `data/combined_data.csv`: metrics of every recording. `paper_results/`: tables and figures.
- `tests/`, `data/data_collection/`: files of the first submission. They are not used by the scripts; some files in `tests/` belong to a different participant.

## License

This research was supported by the EQUAVEL project PID2022-137646OB-C31, funded
by MICIU/AEI/10.13039/501100011033 and by FEDER, UE; and the
grant FPU20/05984 funded by MICIU/AEI/10.13039/501100011033 and by FSE+.