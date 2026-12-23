"""
Rescaling of the WebGazer gaze points, as it was run for the study.

WebGazer reports the gaze in the coordinates of the browser viewport. Before
looking for fixations, ScreenRPA rescales those points to the screen resolution
with ``rescale_gaze_points`` (``ubgi/eye_tracking_log_processing.py``).

The published UB logs were NOT generated with the ``rescale_gaze_points`` that
is in the ScreenRPA repository, but with a local variant of it that was never
committed: it also moves every on-screen point 127 px down (87 px of browser
tabs and address bar plus 40 px of Windows taskbar, the two figures that
appear in the upstream comments).

The variant below was reconstructed from the published data, not copied from a
source file. The evidence is in ``verify_preprocessing.py``: with
``y_offset=127`` the 15 WebGazer recordings of S9, S10 and S4/SQ1 high density
are regenerated exactly, and in the other WebGazer recordings every row,
timestamp, X coordinate and sample count is regenerated exactly (the Y
coordinate of those was altered after ScreenRPA, see the README).

With ``y_offset=0`` this function is the upstream one (commit 438db04).
"""

# Height of the browser viewport that WebGazer recorded in the study laptop.
# Upstream overwrites the Screen_Y column with this value.
VIEWPORT_HEIGHT = 737.60


def rescale_gaze_points(df, width, height, y_offset=127):
    df = df.copy()
    if df["Screen_X"].iloc[0] != width or df["Screen_Y"].iloc[0] != height:
        df["Screen_Y"] = VIEWPORT_HEIGHT
        # Reescalado de los gazepoints a la resolución configurada
        df['Gaze_X'] = df['Gaze_X'] * width / df['Screen_X']
        df['Gaze_Y'] = df['Gaze_Y'] * height / df['Screen_Y']
        # Asegurar que los valores de Gaze_X y Gaze_Y estén dentro de los límites
        df['Gaze_X'] = df['Gaze_X'].apply(lambda x: width if x > width  else ( 0 if x < 0 else round(x,2)))
        # Points outside the screen are moved to its edge and are not offset
        df['Gaze_Y'] = df['Gaze_Y'].apply(lambda y: height  if y > height  else ( 0 if y < 0 else round(y,2) + y_offset))
    return df
