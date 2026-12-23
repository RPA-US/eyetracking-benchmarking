import math
import numpy as np


INCH_PER_CENTIMETRES = 2.54 #1 inch =  2.54cm

################# Constants to introduce by the user #################
I_DT_THRESHOLD_ANGLE = 1.0 # Visual angle (degrees) of the I-DT dispersion threshold and of the AOI matching margin
SCREEN_INCHES = 21.5 #Screen Inches
OBSERVER_CAMERA_DISTANCE = 50 #cm 
WIDTH_SCREEN = 1920 #Screen Resolution Width
HEIGHT_SCREEN = 1080 #Screen Resolution Height


def get_distance_threshold_by_resolution(
    screen_inches=SCREEN_INCHES, 
    inch_per_centimetres=INCH_PER_CENTIMETRES, 
    observer_camera_distance=OBSERVER_CAMERA_DISTANCE, 
    width=WIDTH_SCREEN, 
    height=HEIGHT_SCREEN
    ):
    
    # 1. Mitad del ángulo
    half_angle_radians = np.radians(I_DT_THRESHOLD_ANGLE / 2) # Mitad del ángulo en radianes
    tan_half_angle = np.tan(half_angle_radians)
    
    # 2. Cálculo del diámetro en cm (tamaño físico en la pantalla)
    diameter_fixation = tan_half_angle * observer_camera_distance * 2 

    screen_diagonal_pixels = math.sqrt((width)**2 + (height)**2)
    
    pixels_per_inches = screen_diagonal_pixels / screen_inches

    pixels_per_centimetres = pixels_per_inches / inch_per_centimetres

    pixels_threshold_i_dt = int(diameter_fixation * pixels_per_centimetres)
    
    return pixels_threshold_i_dt
