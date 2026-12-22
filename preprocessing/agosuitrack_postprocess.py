"""
Tobii recordings only: raw Tobii SDK samples -> gaze log in screen pixels.

``pre-tobii_gazedata.csv`` is what the recorder (AGOSUITRACK ``tracker.py``)
writes: one row per sample, with the gaze point of each eye in normalised
display coordinates (0-1) and the device clock in microseconds. This step
turns it into ``tobii_gazedata.csv``, which has the three columns the UB-log
generator needs: ``Gaze_X`` and ``Gaze_Y`` in pixels and ``Timestamp`` in
milliseconds since the first sample.

Source
------
Repository : https://github.com/RPA-US/agosuitrack
Commit     : 16484b7e1bdb2cd344a28dc7d34e8d11b5b95918  (2024-10-17)
File       : postprocess.py

That is the version of the script that was in use when the study was recorded
(December 2024 - February 2025). Later versions add blink and pupil columns and
write a different set of columns.

What changed with respect to upstream: the paths and the screen resolution are
arguments. Upstream reads ``media/pre-tobii_gazedata.csv``, writes
``media/tobii_gazedata.csv`` and asks the operating system for the resolution
of the last monitor it finds (``screeninfo.get_monitors()``), which would make
the result depend on the computer where the script is run. The study screen
was 1920x1080.
"""
import pandas as pd


def postprocess_tobii_gazedata(pre_gazedata_path, gazedata_path, screen_width=1920, screen_height=1080):
    df = pd.read_csv(pre_gazedata_path)

    #Obtención de Gaze_X y Gaze_Y
    df["Gaze_X"] = (df["left_gaze_point_on_display_area_x"]+df["right_gaze_point_on_display_area_x"])/2
    df["Gaze_X"] = (df["Gaze_X"]*screen_width).round(2)
    df["Gaze_Y"] = (df["left_gaze_point_on_display_area_y"]+df["right_gaze_point_on_display_area_y"])/2
    df["Gaze_Y"] = (df["Gaze_Y"]*screen_height).round(2)

    #Obtención de Timestamp

    df["device_time_stamp_ms"] = df["device_time_stamp"].astype(str).str[:-3].astype(int) #Eliminamos los valores de los microsegundos para dejar el device_time_stamp en milisegundos
    df["Timestamp"] = df["device_time_stamp_ms"] - df["device_time_stamp_ms"].iloc[0]#comparamos cada timestamp con el primer timestamp para obtener la diferencia
    df.loc[0,"Timestamp"]=1 # Primer valor lo marcamos con el valor 1

    # Reordenamos las columnas para colocar Timestamp, Gaze_X, and Gaze_Y al principio para mayor comodidad a la hora de visualizar los datos
    columns_order = ["Gaze_X", "Gaze_Y","Timestamp","device_time_stamp","device_time_stamp_ms"] + [col for col in df.columns if col not in [ "Gaze_X","Gaze_Y","Timestamp","device_time_stamp","device_time_stamp_ms"]]
    df = df[columns_order]

    df.to_csv(gazedata_path, index=False)
    return df
