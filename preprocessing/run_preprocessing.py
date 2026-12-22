"""
Regenerate the preprocessed data (UB logs) from the raw recordings.

    python -m preprocessing.run_preprocessing

For every recording under ``raw_data/<scenario>/<subject>/<recording>/`` it

1. (Tobii only) converts ``pre-tobii_gazedata.csv`` into ``tobii_gazedata.csv``
   (see ``agosuitrack_postprocess.py``), and
2. runs the UBGI / ScreenRPA log processing (see ``ubgi/gaze_monitoring.py``),
   which detects the gaze fixations and interleaves them with the UI log,

and writes the resulting UB log to ``<out-dir>/<subject>/<SQn>_<recording>.csv``,
the layout of ``preprocessed_data``. The raw data are never modified: each
recording is processed on a copy inside ``<work-dir>``.
"""
import argparse
import contextlib
import functools
import os
import re
import shutil
import sys
import warnings
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from .agosuitrack_postprocess import postprocess_tobii_gazedata
from .ubgi.gaze_monitoring import monitoring
from .webgazer_rescale import rescale_gaze_points

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_RAW_DIR = REPO_ROOT.parent / "raw_data"
DEFAULT_OUT_DIR = REPO_ROOT / "preprocessing" / "output" / "preprocessed_data"
DEFAULT_WORK_DIR = REPO_ROOT / "preprocessing" / "output" / "work"

################# Configuration used in the study #################
# Values entered in the ScreenRPA "log processing" form.
SCREEN_INCHES = 21.5
SCREEN_WIDTH = 1920
SCREEN_HEIGHT = 1080
# Distance between the participant and the screen, in cm. It sets the I-DT
# dispersion threshold. SQ3 recordings carry their distance in the folder name
# (..._position_70cm); every other recording was made at the default distance.
DEFAULT_OBSERVER_CAMERA_DISTANCE = 50
# Pixels added to the Y of the on-screen WebGazer points (see webgazer_rescale.py).
# 127 is what the study used; 0 is the code that is in the ScreenRPA repository.
DEFAULT_WEBGAZER_Y_OFFSET = 127
# Timezone of the computer where ScreenRPA was run (see ubgi/gaze_monitoring.py)
SYSTEM_TIMEZONE = "Europe/Madrid"
# Which column of the UI log (recorded with SmartRPA) plays each role
SPECIAL_COLNAMES = {
    "Case": "case:concept:name",
    "Activity": "activity_id",    # not present in the SmartRPA log
    "Variant": "auto_variant",    # not present in the SmartRPA log
    "Screenshot": "screenshot",
    "Timestamp": "time:timestamp",
    "NameApp": "application",
    "EventType": "category",
    "CoorX": "coordX",
    "CoorY": "coordY",
}
DEVICES = ("tobii", "webgazer")


@dataclass
class Recording:
    scenario: str      # SQ1_static_form
    subject: str       # S1
    name: str          # tobii_form_density_high
    device: str        # tobii | webgazer
    folder: Optional[Path]  # folder that holds the files (None if it could not be located)
    problem: str = ""  # why it cannot be processed

    @property
    def output_name(self):
        return f"{self.scenario.split('_')[0]}_{self.name}.csv"

    @property
    def observer_camera_distance(self):
        match = re.search(r"_(\d+)cm$", self.name)
        return int(match.group(1)) if match else DEFAULT_OBSERVER_CAMERA_DISTANCE

    @property
    def label(self):
        return f"{self.scenario}/{self.subject}/{self.name}"


def _subject_number(path):
    match = re.search(r"\d+", path.name)
    return int(match.group()) if match else 0


def find_recordings(raw_dir):
    """One Recording per ``raw_data/<scenario>/<subject>/<recording>`` folder."""
    recordings = []
    for scenario_dir in sorted(p for p in raw_dir.iterdir() if p.is_dir()):
        for subject_dir in sorted((p for p in scenario_dir.iterdir() if p.is_dir()), key=_subject_number):
            for rec_dir in sorted(p for p in subject_dir.iterdir() if p.is_dir()):
                device = rec_dir.name.split("_")[0]
                rec = Recording(scenario_dir.name, subject_dir.name, rec_dir.name, device, None)
                recordings.append(rec)
                if device not in DEVICES:
                    rec.problem = f"unknown device '{device}'"
                    continue
                # In a few recordings the files are one folder deeper
                properties = sorted(rec_dir.rglob(f"{device}_properties.json"))
                if len(properties) != 1:
                    rec.problem = f"expected one {device}_properties.json, found {len(properties)}"
                    continue
                rec.folder = properties[0].parent
                needed = ["log.csv", "pre-tobii_gazedata.csv" if device == "tobii" else "webgazer_gazedata.csv"]
                missing = [name for name in needed if not (rec.folder / name).is_file()]
                if missing:
                    rec.problem = "missing " + ", ".join(missing)
    return recordings


def process_recording(rec, out_dir, work_dir, webgazer_y_offset=DEFAULT_WEBGAZER_Y_OFFSET):
    """Returns (label, status, detail) with status in {'ok', 'skipped', 'failed'}."""
    if rec.problem:
        return rec.label, "skipped", rec.problem
    warnings.simplefilter("ignore", FutureWarning)
    work = Path(work_dir) / rec.scenario / rec.subject / rec.name
    try:
        if work.exists():
            shutil.rmtree(work)
        work.mkdir(parents=True)
        gaze_log_filename = f"{rec.device}_gazedata.csv"
        properties_filename = f"{rec.device}_properties.json"
        shutil.copyfile(rec.folder / "log.csv", work / "log.csv")
        shutil.copyfile(rec.folder / properties_filename, work / properties_filename)
        if rec.device == "tobii":
            gaze = postprocess_tobii_gazedata(rec.folder / "pre-tobii_gazedata.csv", work / gaze_log_filename, SCREEN_WIDTH, SCREEN_HEIGHT)
            if gaze[["Gaze_X", "Gaze_Y"]].dropna().empty:
                # The upstream code cannot build a UB log without fixations
                return rec.label, "skipped", "the eye tracker did not record any valid gaze sample"
        else:
            shutil.copyfile(rec.folder / gaze_log_filename, work / gaze_log_filename)

        # The upstream code prints several lines per gaze sample
        with open(os.devnull, "w") as devnull, contextlib.redirect_stdout(devnull):
            ub_log_path = monitoring(
                str(work), rec.device, SPECIAL_COLNAMES, gaze_log_filename, properties_filename,
                screen_inches=SCREEN_INCHES, observer_camera_distance=rec.observer_camera_distance,
                screen_width=SCREEN_WIDTH, screen_height=SCREEN_HEIGHT, system_timezone=SYSTEM_TIMEZONE,
                rescale_webgazer_points=functools.partial(rescale_gaze_points, y_offset=webgazer_y_offset),
            )

        destination = Path(out_dir) / rec.subject / rec.output_name
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ub_log_path, destination)
        return rec.label, "ok", str(destination)
    except Exception as error:  # one broken recording must not stop the other 139
        return rec.label, "failed", f"{type(error).__name__}: {error}"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.strip().splitlines()[0])
    parser.add_argument("--raw-dir", type=Path, default=DEFAULT_RAW_DIR, help="folder with the raw recordings (default: %(default)s)")
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR, help="where the UB logs are written (default: %(default)s)")
    parser.add_argument("--work-dir", type=Path, default=DEFAULT_WORK_DIR, help="working copies and intermediate files (default: %(default)s)")
    parser.add_argument("--webgazer-y-offset", type=float, default=DEFAULT_WEBGAZER_Y_OFFSET,
                        help="pixels added to the Y of the on-screen WebGazer points (default: %(default)s, as in the study; "
                             "0 = code in the ScreenRPA repository)")
    parser.add_argument("--only", default="", help="process only the recordings whose scenario/subject/name contains this text")
    parser.add_argument("--jobs", type=int, default=max(1, (os.cpu_count() or 2) - 1), help="parallel processes (default: %(default)s)")
    args = parser.parse_args(argv)

    if not args.raw_dir.is_dir():
        parser.error(f"raw data folder not found: {args.raw_dir}")
    recordings = [r for r in find_recordings(args.raw_dir) if args.only in r.label]
    if not recordings:
        parser.error("no recordings found")
    print(f"{len(recordings)} recordings in {args.raw_dir}")

    with ProcessPoolExecutor(max_workers=args.jobs) as pool:
        results = list(pool.map(functools.partial(process_recording, out_dir=args.out_dir, work_dir=args.work_dir,
                                                  webgazer_y_offset=args.webgazer_y_offset), recordings))

    not_ok = [r for r in results if r[1] != "ok"]
    for label, status, detail in not_ok:
        print(f"  {status.upper():8} {label}: {detail}")
    print(f"{len(results) - len(not_ok)} UB logs written to {args.out_dir}, {len(not_ok)} recordings not processed")
    return 1 if not_ok else 0


if __name__ == "__main__":
    sys.exit(main())
