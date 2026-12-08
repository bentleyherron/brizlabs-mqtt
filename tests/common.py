"""Values the tests share. No Home Assistant imports."""

PRODUCT = "CI9BbKosSSJaab"
DEVICE = "rn01A120ffe630B7"
REPORT = f"rlink/v2/{PRODUCT}/{DEVICE}/report"
ISSUE = f"rlink/v2/{PRODUCT}/{DEVICE}/issue"

BLUE_DATA = "00f003e803e8"
WHITE_RED_DATA = "0003000000" + "0000000003e8" + "000003e803e8"

# Looks, as properties.
BLUE = {"work_mode": "colour", "colour_data": BLUE_DATA}
WHITE_RED = {"work_mode": "colour", "paint_colour_data": WHITE_RED_DATA}
CHASING = {"work_mode": "scene", "fixed_scene_1": 4}
RAINBOW_SCENE = {"work_mode": "scene", "fixed_scene_1": 9}
ENERGY_MUSIC = {"work_mode": "music", "device_music": 3}
