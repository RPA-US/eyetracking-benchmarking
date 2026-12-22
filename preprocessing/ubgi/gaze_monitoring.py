"""
UB-log generation: the "log processing" (monitoring) phase of UBGI / ScreenRPA.

It detects gaze fixations (I-DT) in a gaze log and interleaves them with the
events of a UI log, producing ``ub_log_fixation.csv`` (the "UB log").

Source
------
Repository : https://github.com/RPA-US/screenrpa   (UBGI is a snapshot of it)
Commit     : 438db04fd7844b0fc720322dc1cbeb0094b1a496  (branch ``develop``, 2025-01-10)
File       : apps/behaviourmonitoring/log_mapping/gaze_monitoring.py

ScreenRPA is a Django application; this module is the same code made runnable
without Django. What changed with respect to upstream:

1. The import block. Upstream imports constants and helpers from the Django
   project (``core.settings``, ``core.utils``, ``apps.analyzer.utils``,
   ``apps.behaviourmonitoring.log_mapping.eyetracker_log_decoders``). They are
   defined here instead, in the section "Helpers taken from other upstream
   modules", each one with the upstream file it comes from.
2. ``get_csv_log_start_datetime`` gets a ``system_timezone`` argument. Upstream
   calls ``astimezone`` on a naive datetime, which silently uses the timezone of
   the computer running ScreenRPA. Here that timezone is an explicit argument,
   so the result does not depend on where the script is run.
3. ``monitoring()`` reads its configuration from arguments instead of from the
   Django models ``Execution`` / ``Monitoring``. Only the ``webgazer`` and
   ``tobii`` branches are kept (the ``imotions`` one needs Step Recorder .mht
   logs, which this study does not use). ``fixation.json`` is always
   regenerated.
4. ``monitoring()`` takes the function that rescales the WebGazer points as an
   argument (default: the upstream one), because the study was processed with
   a variant of it. See ``preprocessing/webgazer_rescale.py``.

Everything between the BEGIN/END VERBATIM markers is copied line by line from
upstream and must not be edited, bugs and prints included: the goal of this
module is to reproduce the published data, not to improve the algorithm.
"""
import os
import re
import logging
import json
import math
import datetime
import pandas as pd
import numpy as np
import pytz
from dateutil.parser import parse

from .eye_tracking_log_processing import add_saccade_index, get_distance_threshold_by_resolution, get_minimum_fixation_gazepoints, int_index, preprocess_gaze_log, rescale_gaze_points


###########################################################################################################################
# Helpers taken from other upstream modules ###############################################################################
###########################################################################################################################

# core/settings.py
MONITORING_IMOTIONS_NEEDED_COLUMNS = ["CoorX","CoorY","EventType","NameApp","Screenshot"]
INCH_PER_CENTIMETRES = 2.54 #1 inch =  2.54cm
FIXATION_MINIMUM_DURATION = 100 #ms (This is for Fixation Minimum Gazepoints) It could be 100ms-200ms. We establish it in 200ms
DEVICE_FREQUENCY_WEBGAZER = 30 #Hz. Frequency of our Eyetracker software (Webgazer)
DEVICE_FREQUENCY_TOBII = 60 #Hz. Frequency of our Eyetracker software (Tobii Pro Spark)


# core/utils.py
def detect_separator(file_path):
    # Leer las primeras líneas del archivo
    with open(file_path, 'r') as file:
        first_line = file.readline()

    # Determinar el separador basado en la primera línea
    if ',' in first_line and ';' in first_line:
        raise ValueError("Ambos separadores ',' y ';' están presentes en la primera línea. No se puede determinar el separador automáticamente.")
    elif ',' in first_line:
        separator = ','
    elif ';' in first_line:
        separator = ';'
    else:
        raise ValueError("No se pudo determinar el separador. Asegúrese de que el archivo tenga un separador ',' o ';'.")

    return separator


# core/utils.py (only the pandas branch; the polars one is not used by this phase)
def read_ui_log_as_dataframe(log_path, nrows=None):
    # Reconoce automaticamente si los separadores son coma o punto y coma, en el dataframe
    separator = detect_separator(log_path)
    return pd.read_csv(log_path, sep=separator, nrows=nrows)#, index_col=0)


# apps/analyzer/utils.py
def get_csv_log_start_datetime(csv_file_path, pattern, system_timezone):
  log_csv = read_ui_log_as_dataframe(csv_file_path)
  first_timestamp = parse(log_csv["time:timestamp"].iloc[0])
  timezone = pytz.timezone("Etc/GMT")
  # Upstream: first_timestamp.astimezone(timezone) on a naive datetime, i.e. the
  # timestamp is taken as local time of the computer running ScreenRPA.
  first_timestamp = pytz.timezone(system_timezone).localize(first_timestamp)
  first_timestamp = first_timestamp.astimezone(timezone)
  first_timestamp = first_timestamp.replace(tzinfo=None)
  return first_timestamp


# apps/analyzer/utils.py
def convert_timestamps_and_clean_screenshot_name_in_csv(csv_file_path):
    df = read_ui_log_as_dataframe(csv_file_path)
    df['time:timestamp'] = pd.to_datetime(df['time:timestamp']).dt.strftime('%H:%M:%S')
    df['screenshot'] = df['screenshot'].apply(lambda x: re.split(r'[\\/]+', x)[-1])
    # Save and apply this changes
    df.to_csv(csv_file_path, index=False)
    return df


# apps/behaviourmonitoring/log_mapping/eyetracker_log_decoders.py
#FOR WEBGAZER AND TOBII
def decode_timezone(native_slideevents_path, native_slide_events):
    with open(os.path.join(native_slideevents_path , native_slide_events), 'r') as file:
        data = json.load(file)
    res = parse(data["SlideShowStartDateTime"])
    timezone = pytz.timezone(data["TimeZone"])
    res = res.astimezone(timezone)
    res = res.replace(tzinfo=None)
    return res


###########################################################################################################################
# BEGIN VERBATIM: gaze_monitoring.py, upstream lines 17-419 ###############################################################
###########################################################################################################################

ms_pattern = '%H-%M-%S.%f'
# ui_log_timestamp_pattern = '%H:%M:%S %p'
ui_log_timestamp_pattern = '%H:%M:%S'
# ui_log_format_pattern = '\u200e%m/\u200e%d/\u200e%Y %H:%M:%S %p'
ui_log_format_pattern = None

def euclidean_distance(x1, y1, x2, y2):
  """
  Define a function to calculate the Euclidean distance between two points
  """
  return math.sqrt((x2 - x1)**2 + (y2 - y1)**2)

def fixation_dispersion(fixations, gaze_log, x_column_name="Gaze_X", y_column_name="Gaze_Y"):
    """
    Define a function to calculate the fixation dispersion given a list of fixations
    """
    
    # Calculate the mean x and y coordinates of the fixations
    total_x = 0
    total_y = 0
    for index in fixations:
        total_x += float(gaze_log.loc[index,x_column_name])
        total_y += float(gaze_log.loc[index,y_column_name])
    mean_x = total_x / len(fixations)
    mean_y = total_y / len(fixations)

    # Calculate the sum of squared distances from each fixation to the mean fixation
    ssd = sum(euclidean_distance(float(gaze_log.loc[index,x_column_name]), float(gaze_log.loc[index,y_column_name]), mean_x, mean_y)**2 for index in fixations)

    # Divide the sum of squared distances by the number of fixations minus 1 to get the variance
    if len(fixations) > 1:
      variance = ssd / (len(fixations) - 1)
    else:
      variance = 0

    # Take the square root of the variance to get the standard deviation, which is the fixation dispersion
    fixation_dispersion = math.sqrt(variance)

    return fixation_dispersion
  
def calculate_dispersion(gaze_log, metrics, last_index):
  #Dispersion de https://link.springer.com/article/10.3758/s13428-020-01392-6
    current_fixations = range(metrics["start_index"], last_index + 1)
    fixations_x = [float(gaze_log.loc[index,"Gaze_X"]) for index in current_fixations]
    fixations_y = [float(gaze_log.loc[index,"Gaze_Y"]) for index in current_fixations]
    # REF PyTrack: An end-to-end analysis toolkit for eye tracking -> Parameter extraction - Fixations
    dispersion = euclidean_distance(min(fixations_x), min(fixations_y), max(fixations_x), max(fixations_y))
    
    metrics["last_index"] = last_index
    metrics["dispersion"] = dispersion
    return metrics

def get_timestamp(time_begining, start_datetime, current_timestamp, pattern):
  if pattern == "ms":
    ms = float(current_timestamp) / 1000
    min = int(ms/60)
    hs = int(min/60)
    ms -= min*60
    min -= hs*60
    # Datetime can read 6 digits as miliseconds
    if len(str(float(current_timestamp) / 1000)) > 6:
      ms = str(ms)[:6]
    ms = str(hs)+"-"+str(min)+"-"+str(ms)
    time = datetime.datetime.strptime(ms, ms_pattern).time()
    res = start_datetime + datetime.timedelta(hours=time.hour, minutes=time.minute, seconds=time.second, microseconds=time.microsecond)
    total_seconds = (res - time_begining).total_seconds()
  elif pattern == "ms_webgazer":
    ms = float(current_timestamp) / 1000
    min = int(ms/60)
    hs = int(min/60)
    ms -= min*60
    min -= hs*60
    # # Datetime can read 6 digits as miliseconds
    # if len(str(float(current_timestamp) / 1000)) > 6:
    #   ms = str(ms)[:6]
    ms = round(ms, 3)  # Round to 3 decimal places
    ms = str(hs)+"-"+str(min)+"-"+str(ms)
    time = datetime.datetime.strptime(ms, ms_pattern).time()
    res = start_datetime + datetime.timedelta(hours=time.hour, minutes=time.minute, seconds=time.second, microseconds=time.microsecond)
    total_seconds = (res - time_begining).total_seconds()
  else:
    time =  datetime.datetime.strptime(current_timestamp, pattern).time()
    res = datetime.datetime.combine(start_datetime, time)
    total_seconds = (res - time_begining).total_seconds()
  if total_seconds < 0:
    raise Exception("Timestamps are not well synchronized")
  return total_seconds, res


def format_fixation_point_key(i, gaze_log):
  return str(gaze_log.iloc[i]["Fixation X"]) + "#" + str(gaze_log.iloc[i]["Fixation Y"])

def gaze_log_get_key(i, gaze_log, gaze_timestamp):
  init = {  
    "#events": 1,
    "timestamp": gaze_timestamp.strftime(ui_log_timestamp_pattern),
    "start_index": i,
    "ms_start": gaze_log.iloc[i]["Fixation Start"],
    "ms_end": gaze_log.iloc[i]["Fixation End"],
    "duration": gaze_log.iloc[i]["Fixation Duration"], 
    # "imotions_dispersion": gaze_log.iloc[i]["Fixation Dispersion"]
  }
  return format_fixation_point_key(i, gaze_log), init

def update_previous_screenshots_in_splitted_events(fixation_points, j, key, init, ui_log, last_counter, special_colnames):
  for k in range(1, last_counter+1):
    if not (ui_log.iloc[j-k][special_colnames["Screenshot"]] in fixation_points):
      # Initialize gaze metrics
      fixation_points[ui_log.iloc[j-k][special_colnames["Screenshot"]]] = { 'fixation_points': { key: init} }
    elif key in fixation_points[ui_log.iloc[j-k][special_colnames["Screenshot"]]]["fixation_points"]:
      fixation_points[ui_log.iloc[j-k][special_colnames["Screenshot"]]]["fixation_points"][key]["#events"] += 1
    else:
      # Initialize gaze metrics
      #La clave "intersectioned" indica que el punto de fijación intersecciona dos capturas de pantalla, que se corresponden con dos eventos diferentes.
      # El intersectioned estara a True cuando haya un evento de gaze cuyo timestamp se encuentre entre el timestamp del ultimo evento (del UI Log) ocurrido en una captura y el timestamp del primer evento (ui log) de la siguiente captura
      fixation_points[ui_log.iloc[j-k][special_colnames["Screenshot"]]]["fixation_points"][key] = init
    fixation_points[ui_log.iloc[j-k][special_colnames["Screenshot"]]]["fixation_points"][key]["intersectioned"] = "True"
  
  return fixation_points 

def update_fixation_points(j, i, key, fixation_points, gaze_log, ui_log, last_fixation_index, last_gaze_log_row, last_fixation_index_row, last_ui_log_index_row, starting_point, initial_timestamp, current_timestamp, startDateTime_ui_log, startDateTime_gaze_tz, special_colnames, gaze_log_timestamp_pattern):
  """
  
  Update fixation points values
  
  j: ui_log index
  i: gaze_log index
  fixation_points
  gaze_log: gaze_log content
  ui_log: ui_log content
  last_fixation_index: fixation index of the last row
  last_gaze_log_row: last gaze log row 
  last_fixation_index_row: gaze row index of the last fixation point detected
  last_ui_log_index_row: ui log index that point to last fixation related event
  starting_point: the start time to measure timestamps
  initial_timestamp: first timestamp in the log
  current_timestamp: current timestamp
  startDateTime_ui_log: start datetime in ui log
  startDateTime_gaze_tz: start datetime in gaze log
  special_colnames: json indicating special columns names
  """
  gaze_fixation_start = None
  
  # When a fixation slot ends, dispersion is calculated
  if last_ui_log_index_row != -1 and (not pd.isnull(last_fixation_index)) and \
    last_fixation_index != 0 and (not pd.isnull(gaze_log.iloc[i]["Fixation Index"])) \
    and gaze_log.iloc[i]["Fixation Index"] != last_fixation_index \
    and format_fixation_point_key(last_fixation_index_row, gaze_log) in fixation_points[ui_log.iloc[last_ui_log_index_row][special_colnames["Screenshot"]]]["fixation_points"]:
    screenshot_name = ui_log.iloc[last_ui_log_index_row][special_colnames["Screenshot"]]
    gaze_metrics = fixation_points[screenshot_name]["fixation_points"][format_fixation_point_key(last_fixation_index_row, gaze_log)]
    metrics_aux = calculate_dispersion(gaze_log, gaze_metrics, last_fixation_index_row)
    fixation_points[screenshot_name]["fixation_points"][format_fixation_point_key(last_fixation_index_row, gaze_log)] = metrics_aux
  
  # if fixation_key is in screenshot fixation_points and fixation_index is equal to last_fixation_index
  if key and (key in fixation_points[ui_log.iloc[j][special_colnames["Screenshot"]]]["fixation_points"]) and \
    gaze_log.iloc[i]["Fixation Index"] == last_fixation_index:
    # increase the number of events associated to that fixation + 1
    fixation_points[ui_log.iloc[j][special_colnames["Screenshot"]]]["fixation_points"][key]["#events"] += 1
  # if an UI log event splits a fixation cluster:  
  # if it is the first iteration, and 
  # the row contains fixation, and 
  # dict contains fixation key, and 
  # ui log event screenshot is distinct that the screenshot of the last event
  elif (i == last_gaze_log_row) and \
    gaze_log.iloc[i]["Fixation Start"] and (not pd.isnull(gaze_log.iloc[i]["Fixation Start"])) and \
    (ui_log.iloc[j-1][special_colnames["Screenshot"]] in fixation_points and \
    "fixation_points" in fixation_points[ui_log.iloc[j-1][special_colnames["Screenshot"]]] and \
    key in fixation_points[ui_log.iloc[j-1][special_colnames["Screenshot"]]]["fixation_points"]) and \
      ui_log.iloc[j][special_colnames["Screenshot"]] != ui_log.iloc[j-1][special_colnames["Screenshot"]]:
      # raise an exception
      logging.exception("behaviourmonitoring/monitoring/update_fixation_points line:65. UI Log row " + str(j) + ". Fixation cluster splitted by two UI Log event!")
      raise Exception("Fixation cluster splitted by two UI Log event!")
  else:
    fixation_start = gaze_log.iloc[i]["Fixation Start"]
    if fixation_start and (not pd.isnull(fixation_start)):
      gaze_fixation_start, t = get_timestamp(starting_point, startDateTime_gaze_tz, fixation_start, gaze_log_timestamp_pattern) # + gaze_log_timedelta
      key, init = gaze_log_get_key(i, gaze_log, t)
      last_counter = 1
      aux_index = j-last_counter if j != 0 else j
      last_timestamp, t = get_timestamp(starting_point, startDateTime_ui_log, ui_log.iloc[aux_index][special_colnames["Timestamp"]], ui_log_timestamp_pattern)
      
      while last_timestamp == current_timestamp and j != 0:
        last_timestamp, t = get_timestamp(starting_point, startDateTime_ui_log, ui_log.iloc[j-last_counter][special_colnames["Timestamp"]], ui_log_timestamp_pattern)
        logging.info("behaviourmonitoring/monitoring/update_fixation_points line:76. UI Log row " + str(j) + ". Finding the last timestamp change: " + str(last_counter) + " event before")
        last_counter+=1
      
      if gaze_fixation_start >= current_timestamp:
        if key in fixation_points[ui_log.iloc[j][special_colnames["Screenshot"]]]["fixation_points"]:
          fixation_points[ui_log.iloc[j][special_colnames["Screenshot"]]]["fixation_points"][key]["#events"] += 1
        else:
          # Initialize gaze metrics
          fixation_points[ui_log.iloc[j][special_colnames["Screenshot"]]]["fixation_points"][key] = init
      elif (last_timestamp <= gaze_fixation_start) and (gaze_fixation_start < current_timestamp):
        fixation_points = update_previous_screenshots_in_splitted_events(fixation_points, j, key, init, ui_log, last_counter, special_colnames)
      else:
        logging.info("behaviourmonitoring/monitoring/update_fixation_points line:87. Gaze log event PREVIOUS to UI log capture, gaze log row number:" + str(gaze_log.iloc[i]["RowNumber"]))
        
        if key and (key in fixation_points["previous"]):
          fixation_points["previous"][key]["#events"] += 1
        else:
          # Initialize gaze metrics
          fixation_points["previous"][key] = init
    
    else:
      if gaze_log.iloc[i]["Saccade Index"] and (not pd.isnull(gaze_log.iloc[i]["Saccade Index"])):
        msg = "Row " + str(gaze_log.iloc[i]["RowNumber"]) + ": Saccade movement - Index " + str(gaze_log.iloc[i]["Saccade Index"])
      else:
        msg = "No fixation point in " + str(gaze_log.iloc[i]["RowNumber"]) + ". Saccade: " + str(gaze_log.iloc[i]["Saccade Index"])
      logging.info(msg)
      print(msg)
  
  if not pd.isnull(gaze_log.iloc[i]["Fixation Index"]):
    last_fixation_index = gaze_log.iloc[i]["Fixation Index"]
    last_fixation_index_row = i
    if gaze_fixation_start and gaze_fixation_start >= current_timestamp:
      last_ui_log_index_row = j
  
  return fixation_points, key, last_fixation_index, last_fixation_index_row, last_ui_log_index_row, last_gaze_log_row

def gaze_log_mapping(ui_log, gaze_log, special_colnames, startDateTime_ui_log, startDateTime_gaze_tz, gaze_log_timestamp_pattern):
  # https://imotions.com/release-notes/imotions-9-1-7/
  startDateTime_gaze_tz = startDateTime_gaze_tz.replace(tzinfo=None)

  if startDateTime_ui_log > startDateTime_gaze_tz:
    starting_point = startDateTime_gaze_tz
  elif startDateTime_ui_log < startDateTime_gaze_tz:
    starting_point = startDateTime_ui_log
  else:
    starting_point = startDateTime_gaze_tz
    logging.info("behaviourmonitoring/monitoring/gaze_log_mapping line:109. Gaze Log and UI Log already synchronized!")

  # TODO: we suppose that dataframe timestamps are ordered
  # ui_log = ui_log.sort_values(special_colnames["Timestamp"])
  # gaze_log = gaze_log.sort_values("Timestamp")

  fixation_points = {"previous": {}, "subsequent": {} }
  
  last_gaze_log_row = 0
  last_fixation_index = 0
  last_fixation_index_row = -1
  last_ui_log_index_row = -1
  
  initial_timestamp, t = get_timestamp(starting_point, startDateTime_ui_log, ui_log.iloc[0][special_colnames["Timestamp"]], ui_log_timestamp_pattern)
  
  # Loop: Each UI Log row
  for j in range(len(ui_log)):
      print("Processing "+ui_log.iloc[j][special_colnames["Screenshot"]]+" out of "+str(len(ui_log))+" screenshots.")
      print("UI_Log Size"+str(len(ui_log)))
      
      # Obtain current event timestamp and next event timestamp 
      current_timestamp = ui_log.iloc[j][special_colnames["Timestamp"]]
      current_timestamp, t = get_timestamp(starting_point, startDateTime_ui_log, current_timestamp, ui_log_timestamp_pattern)# + ui_log_timedelta
      if j < (len(ui_log)-1):
        next_timestamp = ui_log.iloc[j+1][special_colnames["Timestamp"]]
        next_timestamp, t = get_timestamp(starting_point, startDateTime_ui_log, next_timestamp, ui_log_timestamp_pattern)# + ui_log_timedelta
      
      #   next_timestamp = ui_log.iloc[j][special_colnames["Timestamp"]]
      #   next_timestamp, t = get_timestamp(starting_point, startDateTime_ui_log, next_timestamp, ui_log_timestamp_pattern)# + ui_log_timedelta
      # if j+1 < len(ui_log):
      #   next_timestamp = ui_log.iloc[j+1][special_colnames["Timestamp"]]
      #   next_timestamp, t = get_timestamp(starting_point, startDateTime_ui_log, next_timestamp, ui_log_timestamp_pattern)# + ui_log_timedelta
      
        if next_timestamp > current_timestamp:
          fixation_points[ui_log.iloc[j][special_colnames["Screenshot"]]] = { 'fixation_points': {} }
          key = None
        
          for i in range(last_gaze_log_row, len(gaze_log)-1):
            gaze_timestamp, t = get_timestamp(starting_point, startDateTime_gaze_tz, gaze_log.iloc[i]["Timestamp"], gaze_log_timestamp_pattern)# + gaze_log_timedelta
          
            # Gaze Event between current ui log event and next ui log event
            if gaze_timestamp < next_timestamp:
              fixation_points, key, last_fixation_index, last_fixation_index_row, last_ui_log_index_row, last_gaze_log_row = update_fixation_points(j, i, key, fixation_points, gaze_log, ui_log, last_fixation_index, last_gaze_log_row, last_fixation_index_row, last_ui_log_index_row, starting_point, initial_timestamp, current_timestamp, startDateTime_ui_log, startDateTime_gaze_tz, special_colnames, gaze_log_timestamp_pattern)
            
            # Gaze Event before current ui log event
            # elif current_timestamp > gaze_timestamp:
            #   raise Exception("current_timestamp > gaze_timestamp")
            # Gaze Event after current ui log event and next ui log event
            else:
              last_gaze_log_row = i
              break
        # Add the dispersion calculation of the last screenshot associated to the UI Log Event
      #LAST SCREENSHOT FROM UI LOG   
      elif j == (len(ui_log)-1):
        fixation_points[ui_log.iloc[j][special_colnames["Screenshot"]]] = { 'fixation_points': {} }
        key = None  
        for i in range(last_gaze_log_row, len(gaze_log)-1):
          gaze_timestamp, t = get_timestamp(starting_point, startDateTime_gaze_tz, gaze_log.iloc[i]["Timestamp"], gaze_log_timestamp_pattern)# + gaze_log_timedelta
          
          # Gaze Event between current ui log event and this LAST ui log event.
          if gaze_timestamp > current_timestamp:  
            fixation_points, key, last_fixation_index, last_fixation_index_row, last_ui_log_index_row, last_gaze_log_row = update_fixation_points(j, i, key, fixation_points, gaze_log, ui_log, last_fixation_index, last_gaze_log_row, last_fixation_index_row, last_ui_log_index_row, starting_point, initial_timestamp, current_timestamp, startDateTime_ui_log, startDateTime_gaze_tz, special_colnames, gaze_log_timestamp_pattern)
            
          else:
            last_gaze_log_row = i
            break        

        screenshot_name = ui_log.iloc[last_ui_log_index_row][special_colnames["Screenshot"]]
        if fixation_points[screenshot_name]["fixation_points"] == {}:
          raise Exception("No fixation points in screenshot " + screenshot_name)
        gaze_metrics = fixation_points[screenshot_name]["fixation_points"][format_fixation_point_key(last_fixation_index_row, gaze_log)]
        metrics_aux = calculate_dispersion(gaze_log, gaze_metrics, last_fixation_index_row)
        fixation_points[screenshot_name]["fixation_points"][format_fixation_point_key(last_fixation_index_row, gaze_log)] = metrics_aux
          
        # If all gaze log events have been covered: break
        if i == len(gaze_log)-2:
          break
      elif next_timestamp < current_timestamp:
        logging.exception("behaviourmonitoring/monitoring/gaze_log_mapping line:152. UI and Gaze Logs Timestamps are not well synchronized, next_timestamp (row " + str(j+1) + ") < current_timestamp (row " + str(j) + "): UI Log Current Screenshot " + ui_log.iloc[j][special_colnames["Screenshot"]])
        raise Exception("UI and Gaze Logs Timestamps are not well synchronized")
      else:
        logging.info("behaviourmonitoring/monitoring/gaze_log_mapping line:155. UI Logs events with the same timestamps: next_timestamp (row " + str(j+1) + ") == current_timestamp (row " + str(j) + ")")
  last_ui_log_timestamp, t = get_timestamp(starting_point, startDateTime_ui_log, ui_log.iloc[len(ui_log)-1][special_colnames["Timestamp"]], ui_log_timestamp_pattern)        
  last_gaze_timestamp, t = get_timestamp(starting_point, startDateTime_gaze_tz, gaze_log.iloc[len(gaze_log)-1]["Timestamp"], gaze_log_timestamp_pattern)# + gaze_log_timedelta
  
  # Store gaze logs that takes place after last UI log event
  if last_gaze_timestamp > last_ui_log_timestamp:
    logging.info("behaviourmonitoring/monitoring/gaze_log_mapping line:161. Gaze log events after UI Log last event")
    for i in range(last_gaze_log_row, len(gaze_log)-1):
      fixation_start = gaze_log.iloc[i]["Fixation Start"]
      if fixation_start and (not pd.isnull(fixation_start)):
        gaze_fixation_start, t = get_timestamp(starting_point, startDateTime_gaze_tz, fixation_start, gaze_log_timestamp_pattern) # + gaze_log_timedelta
        key, init = gaze_log_get_key(i, gaze_log, t)
        if key and (key in fixation_points["subsequent"]):
          fixation_points["subsequent"][key]["#events"] += 1
        else:  
          fixation_points["subsequent"][key] = init
      else:
        if gaze_log.iloc[i]["Saccade Index"] and (not pd.isnull(gaze_log.iloc[i]["Saccade Index"])):
          msg = "Row " + str(gaze_log.iloc[i]["RowNumber"]) + ": Saccade movement - Index " + str(gaze_log.iloc[i]["Saccade Index"])
        else:
          msg = "No fixation point in " + str(gaze_log.iloc[i]["RowNumber"]) + ". Saccade: " + str(gaze_log.iloc[i]["Saccade Index"])
        logging.info(msg)
        print(msg)
    
    #Guardamos aquellos eventos de fijación que no se han guardado en la iteración anterior
    for j in range(len(ui_log)):
      screenshot_name = ui_log.iloc[j][special_colnames["Screenshot"]]
      if screenshot_name not in fixation_points:
        # Añade screenshot_name a fixation_points con un diccionario que contiene "fixation_points" vacío
        fixation_points[screenshot_name] = {"fixation_points": {}}
        # Log para indicar que se ha añadido una nueva entrada para screenshot_name
        logging.info(f"Added {screenshot_name} to fixation_points with empty fixation_points.")    

  
  return fixation_points

def fixation_json_to_dataframe(ui_log, fixation_p, special_colnames, root_path):
  ub_log = ui_log.copy()
  acum = 0
  columns_added = [special_colnames["Screenshot"], special_colnames["NameApp"]]
  var_act_case_bool = [False,False,False]
  if special_colnames["Variant"] in ui_log.columns:
    var_act_case_bool[0] = True
    columns_added.append(special_colnames["Variant"])
  if special_colnames["Activity"] in ui_log.columns:
    var_act_case_bool[1] = True
    columns_added.append(special_colnames["Activity"])
  if special_colnames["Case"] in ui_log.columns:
    var_act_case_bool[2] = True
    columns_added.append(special_colnames["Case"])
  
  columns_nan = ui_log.columns
  columns_nan = columns_nan.drop(columns_added)
  
  for ui_event_index in range(len(ui_log)):
    print("Processing fixation.json to dataframe. ui_event_index: "+str(ui_event_index)+" out of "+str((len(ui_log)-1))+" ## "+str(int(ui_event_index*100/(len(ui_log)-1))) + "% ##")
    new_row_json = {}
    screenshot = ui_log.iloc[ui_event_index][special_colnames["Screenshot"]]
    new_row_json[special_colnames["Screenshot"]] = [screenshot]
    nameapp = ui_log.iloc[ui_event_index][special_colnames["NameApp"]]
    new_row_json[special_colnames["NameApp"]] = [nameapp]
    if var_act_case_bool[0]:
      variant = ui_log.iloc[ui_event_index][special_colnames["Variant"]]
      new_row_json[special_colnames["Variant"]] = [variant]
    if var_act_case_bool[1]:
      activity = ui_log.iloc[ui_event_index][special_colnames["Activity"]]
      new_row_json[special_colnames["Activity"]] = [activity]
    if var_act_case_bool[2]:
      case = ui_log.iloc[ui_event_index][special_colnames["Case"]]
      new_row_json[special_colnames["Case"]] = [case]

    for col in columns_nan:
      new_row_json[col] = [np.nan]
    
    new_row_json[special_colnames["EventType"]] = ["GazeFixation"]
    
    if screenshot in fixation_p: 
      for coor_coded in fixation_p[screenshot]["fixation_points"]:
        coordinates = coor_coded.split("#")
        new_row_json[special_colnames["CoorX"]] = [coordinates[0]]
        new_row_json[special_colnames["CoorY"]] = [coordinates[1]]
        new_row_json["#events"] = [fixation_p[screenshot]["fixation_points"][coor_coded]["#events"]]
        new_row_json[special_colnames["Timestamp"]] = [fixation_p[screenshot]["fixation_points"][coor_coded]["timestamp"]]
        # new_row_json["dispersion"] = [fixation_p[screenshot]["fixation_points"][coor_coded]["dispersion"]]
        # new_row_json["imotions_dispersion"] = [fixation_p[screenshot]["fixation_points"][coor_coded]["imotions_dispersion"]]
        
        new_row_json = pd.DataFrame(new_row_json)
        
        ub_log = pd.concat([ub_log.iloc[:ui_event_index+acum+1], new_row_json, ub_log.iloc[ui_event_index+acum+1:]]).reset_index(drop=True)
        acum+=1
      

  ub_log.to_csv(os.path.join(root_path , "ub_log_fixation.csv"))

###########################################################################################################################
# END VERBATIM ############################################################################################################
###########################################################################################################################

GAZE_LOG_POSTPROCESSED_FILENAME = {
    "webgazer": "webgazer_gazedata_postprocessed.csv",
    "tobii": "tobii_gazedata_postprocessed.csv",
}

def monitoring(root_path, monitoring_type, special_colnames, gaze_log_filename, native_slide_events,
               ui_log_filename="log.csv", screen_inches=21.5, observer_camera_distance=50,
               screen_width=1920, screen_height=1080, system_timezone="Europe/Madrid",
               rescale_webgazer_points=rescale_gaze_points,
               distance_threshold=get_distance_threshold_by_resolution, tobii_frequency=DEVICE_FREQUENCY_TOBII):
    """
    Upstream ``monitoring(log_path, root_path, execution)``, ``webgazer`` and
    ``tobii`` branches, with the Django models replaced by arguments. The
    defaults are the defaults of the upstream ``Monitoring`` model.

    ``rescale_webgazer_points(gaze_log, screen_width, screen_height)`` is the
    function that maps the WebGazer points to the screen; by default, the
    upstream one.

    ``distance_threshold(screen_inches, cm_per_inch, distance, width, height)``
    returns the I-DT dispersion threshold in pixels; by default, the upstream
    one (``2 * distance * sin(1 deg)``, about 2 deg of visual angle).

    ``tobii_frequency`` (Hz) sets the minimum number of samples of a Tobii
    fixation; change it only if the gaze log has been subsampled.

    ``root_path`` must be a working copy of the recording folder: as upstream,
    this function rewrites ``log.csv`` in place and writes its outputs there
    (``<type>_gazedata_postprocessed.csv``, ``fixation.json`` and
    ``ub_log_fixation.csv``).
    """
    if monitoring_type not in GAZE_LOG_POSTPROCESSED_FILENAME:
      raise Exception("You select a gaze analysis that is not available in the system")

    log_path = os.path.join(root_path, ui_log_filename)
    ui_log = read_ui_log_as_dataframe(log_path)
    eyetracking_log_filename = gaze_log_filename
    postprocessed_filename = GAZE_LOG_POSTPROCESSED_FILENAME[monitoring_type]

    pixels_threshold_i_dt = distance_threshold(screen_inches,INCH_PER_CENTIMETRES, observer_camera_distance,screen_width,screen_height) #Capturing the distance threshold in pixels regarding to the screen resolution
    if monitoring_type == "webgazer":
      minimum_fixation_gazepoints = get_minimum_fixation_gazepoints(DEVICE_FREQUENCY_WEBGAZER, FIXATION_MINIMUM_DURATION) #Capturing the minimum number of gazepoints to consider a fixation
    else:
      minimum_fixation_gazepoints = get_minimum_fixation_gazepoints(tobii_frequency, FIXATION_MINIMUM_DURATION) #Capturing the minimum number of gazepoints to consider a fixation

    if eyetracking_log_filename and os.path.exists(os.path.join(root_path , eyetracking_log_filename)):
        gaze_log = read_ui_log_as_dataframe(os.path.join(root_path , eyetracking_log_filename))
    else:
        raise Exception("Eyetracking log cannot be read: " + root_path + eyetracking_log_filename)
    if monitoring_type == "webgazer":
      gaze_log = rescale_webgazer_points(gaze_log, screen_width, screen_height)# Rescale the WebGazer Log to the screen resolution
    fixations_log_build = preprocess_gaze_log(gaze_log, "Gaze_X", "Gaze_Y",minimum_fixation_gazepoints,pixels_threshold_i_dt)# First Preprocesing of the gaze Log. In this Log, we get the fixations (Timestamps, duration, start,end, x,y, etc.)
    fixations_saccade_log_build = add_saccade_index(fixations_log_build)# Second Preprocesing of the gaze Log. In this Log, we get the saccades (Timestamps, duration, start,end, x,y, etc.)
    fixations_saccade_index_log_build = int_index(fixations_saccade_log_build)#Last Preprocesing of the gaze Log. In this Log, we get the index of the fixations and saccades to finally get the gazeanalysis Log (Idem to imotions log)
    fixations_saccade_index_log_build.to_csv(os.path.join(root_path , postprocessed_filename))
    # As upstream, the fixations are read back from the file that has just been written
    gazeanalysis_log = read_ui_log_as_dataframe(os.path.join(root_path , postprocessed_filename))

    # fixation.json to Dataframe checker
    for col_name in MONITORING_IMOTIONS_NEEDED_COLUMNS:
      if special_colnames[col_name] not in ui_log.columns:
        raise Exception("Your UI log doesn't have a column representing : " + col_name + ". It must store information about " + str(MONITORING_IMOTIONS_NEEDED_COLUMNS))

    #Es la información de base de la zona horaria donde se esta llevando a cabo la grabación. (ej:UTC+1)
    startDateTime_gaze_tz = decode_timezone(root_path, native_slide_events)#timezone y startslideeventdatetime

    #If the ui log file is a csv file. We need to get the startdatetime from the csv file with the get_csv_log_start_datetime function
    if not ui_log_filename.endswith('.csv'):
      raise Exception("Only csv UI logs are supported in this standalone version")
    startDateTime_ui_log = get_csv_log_start_datetime(os.path.join(root_path , ui_log_filename), ui_log_format_pattern, system_timezone)
    ui_log = convert_timestamps_and_clean_screenshot_name_in_csv(log_path)

    fixation_p = gaze_log_mapping(ui_log, gazeanalysis_log, special_colnames, startDateTime_ui_log, startDateTime_gaze_tz, 'ms_webgazer')

    # Serializing json
    json_object = json.dumps(fixation_p, indent=4)
    with open(os.path.join(root_path ,"fixation.json"), "w") as outfile:
        outfile.write(json_object)

    fixation_json_to_dataframe(ui_log, fixation_p, special_colnames, root_path)

    return os.path.join(root_path , "ub_log_fixation.csv")
