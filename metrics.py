"""
UB logs -> postprocessed UB logs.

    python metrics.py [--in-dir DIR] [--out-dir DIR]

For every UB log (``<in-dir>/<subject>/<SQn>_<recording>.csv``, written by
``python -m preprocessing.run_preprocessing``) it decides whether each gaze
fixation falls on the UI element of the event that follows it, and writes
``<out-dir>/<subject>/<SQn>_<recording>_postprocessed.csv``. ``results.py``
computes the metrics from those files.

Rules
- The first UI event of a recording only starts the test case, so it is left
  out. Fixations after the last UI event belong to no event and are left out.
- A fixation belongs to the first UI event after it.
- The target of an event is the AOI group (``configuration/*.json``) that
  contains its coordinates. If there is none (clicks a few pixels outside the
  element), it is the nearest group within EVENT_AOI_TOLERANCE px.
- A fixation matches if it is at most 1 degree of visual angle (``settings.py``:
  35, 49 and 63 px at 50, 70 and 90 cm) away from an AOI of the target group.
  Its error is the distance to that margin, 0 if it matches.
- In SQ4 the groups contain both the Excel cell with the information and the
  form field where it is typed, so matching fixations are the MTMF of the paper.
"""
import argparse
import json
import re
from pathlib import Path

import numpy as np
import pandas as pd
from shapely.geometry import Point, Polygon

from settings import OBSERVER_CAMERA_DISTANCE, get_distance_threshold_by_resolution

REPO_ROOT = Path(__file__).resolve().parent
DEFAULT_IN_DIR = REPO_ROOT / "preprocessing" / "output" / "preprocessed_data"
DEFAULT_OUT_DIR = REPO_ROOT / "output" / "postprocessed_data"

EVENT_CATEGORIES = ["Keyboard", "MouseClick", "DoubleMouseClick"]
EVENT_AOI_TOLERANCE = 50  # px
COLUMNS = ["time:timestamp", "category", "application", "coordX", "coordY", "typed_word", "concept:name"]
CONFIGURATIONS = {  # recording name (without the device) -> AOIs
    "SQ1_form_density_low": "01_01_static_form_density_low.json",
    "SQ1_form_density_high": "01_02_static_form_density_high.json",
    "SQ2_alternance_buttons": "02_alternance_buttons.json",
    "SQ3_position_50cm": "03_position.json",
    "SQ3_position_70cm": "03_position.json",
    "SQ3_position_90cm": "03_position.json",
    "SQ4_rpm": "04_rpm.json",
}


def load_aois(json_path):
    """{group: [(name, polygon), ...]}"""
    with open(json_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    aois = {}
    for element in data["elements"]:
        points = [tuple(map(int, point.split(","))) for point in element["dimensions"]]
        aois.setdefault(element["group"], []).append((element["name"], Polygon(points)))
    return aois


def group_distance(point, group):
    return min(polygon.distance(point) for _, polygon in group)


def find_target_group(x, y, aois):
    """(group, distance to it) of a UI event, (None, nan) if it has no target."""
    if pd.isna(x) or pd.isna(y):
        return None, np.nan
    point = Point(x, y)
    distances = {name: group_distance(point, group) for name, group in aois.items()}
    nearest = min(distances, key=distances.get)  # the first one that contains the point, if any
    return (nearest, distances[nearest]) if distances[nearest] <= EVENT_AOI_TOLERANCE else (None, np.nan)


def postprocess_ub_log(ub_log, aois, margin):
    df = ub_log.iloc[1:][COLUMNS].reset_index(drop=True)
    is_event = df["category"].isin(EVENT_CATEGORIES)
    if not is_event.any():
        raise ValueError("the UB log has no UI events")
    df = df.iloc[: is_event[is_event].index.max() + 1].copy()
    is_event = is_event.loc[df.index]
    if not (is_event | (df["category"] == "GazeFixation")).all():
        raise ValueError(f"unknown categories: {set(df['category'])}")
    for column in ("coordX", "coordY"):  # a malformed coordinate in the UI log becomes an event without target
        df[column] = pd.to_numeric(df[column], errors="coerce").round(2)
    if df.loc[~is_event, ["coordX", "coordY"]].isna().any(axis=None):
        raise ValueError("a gaze fixation has no coordinates")

    df.insert(0, "index", np.arange(1, len(df) + 1))
    df["TotalEvents"] = int(is_event.sum())
    df["Event_Index"] = is_event.cumsum() + (~is_event)  # event each fixation belongs to
    for column in ("Match_Fixation", "Distance_to_Target_Event", "Group", "Event_AOI_Distance", "Target_Object_List",
                   "Number_True_Fixation_In_This_Event", "Number_False_Fixation_In_This_Event"):
        df[column] = pd.Series(None, index=df.index, dtype=object)

    for i in df.index[is_event]:
        group, distance = find_target_group(df.at[i, "coordX"], df.at[i, "coordY"], aois)
        df.at[i, "Match_Fixation"] = "BaselineComponentClick"
        df.at[i, "Group"], df.at[i, "Event_AOI_Distance"] = group, round(distance, 2)
        matches = 0
        fixations = df.index[(df["Event_Index"] == df.at[i, "Event_Index"]) & ~is_event]
        for k in fixations:
            point = Point(df.at[k, "coordX"], df.at[k, "coordY"])
            on_fixation = {name: [aoi for aoi, polygon in g if polygon.distance(point) <= margin] for name, g in aois.items()}
            df.at[k, "Group"] = next((name for name, hit in on_fixation.items() if hit), None)
            df.at[k, "Target_Object_List"] = [aoi for hit in on_fixation.values() for aoi in hit]
            if group is None:  # no target: the fixation cannot be evaluated
                df.at[k, "Match_Fixation"] = "NotEvaluated"
                continue
            error = max(0.0, group_distance(point, aois[group]) - margin)
            df.at[k, "Match_Fixation"] = str(error == 0)
            df.at[k, "Distance_to_Target_Event"] = round(error, 2)
            matches += error == 0
        if group is not None:
            df.at[i, "Number_True_Fixation_In_This_Event"] = matches
            df.at[i, "Number_False_Fixation_In_This_Event"] = len(fixations) - matches
    return df


def split_name(stem):
    """'SQ3_tobii_position_70cm' -> ('SQ3_position_70cm', 'tobii', 70)"""
    scenario, device, name = stem.split("_", 2)
    distance = re.search(r"_(\d+)cm$", name)
    return f"{scenario}_{name}", device, int(distance.group(1)) if distance else OBSERVER_CAMERA_DISTANCE


def main(argv=None):
    parser = argparse.ArgumentParser(description="UB logs -> postprocessed UB logs")
    parser.add_argument("--in-dir", type=Path, default=DEFAULT_IN_DIR, help="UB logs (default: %(default)s)")
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR, help="default: %(default)s")
    args = parser.parse_args(argv)

    files = sorted(args.in_dir.glob("S*/*.csv"))
    if not files:
        parser.error(f"no UB logs in {args.in_dir}; run python -m preprocessing.run_preprocessing first")
    outside, without_target = 0, []
    for path in files:
        recording, _, distance = split_name(path.stem)
        if recording not in CONFIGURATIONS:
            print(f"  SKIPPED {path.parent.name}/{path.name}: no AOI configuration")
            continue
        aois = load_aois(REPO_ROOT / "configuration" / CONFIGURATIONS[recording])
        result = postprocess_ub_log(pd.read_csv(path), aois, get_distance_threshold_by_resolution(observer_camera_distance=distance))
        events = result[result["category"].isin(EVENT_CATEGORIES)]
        outside += int((events["Event_AOI_Distance"].astype(float) > 0).sum())
        without_target += [f"{path.parent.name}/{path.stem} (event {n})" for n in events.loc[events["Group"].isna(), "Event_Index"]]
        destination = args.out_dir / path.parent.name / f"{path.stem}_postprocessed.csv"
        destination.parent.mkdir(parents=True, exist_ok=True)
        result.to_csv(destination, index=False)
    print(f"{len(files)} postprocessed UB logs written to {args.out_dir}")
    print(f"UI events outside every AOI assigned to the nearest one: {outside}")
    print("UI events without target: " + (", ".join(without_target) or "none"))


if __name__ == "__main__":
    main()
