# src/utils.py

import math
import pyttsx3
import json
from pathlib import Path

# Default config; you can load from assets/sample_config.json
DEFAULTS = {
    "SMOOTHING": 0.2,
    "PINCH_THRESHOLD": 0.04,
    "DOUBLE_CLICK_TIME": 0.35,
    "SCROLL_SENSITIVITY": 40,
    "CAM_WIDTH": 1280,
    "CAM_HEIGHT": 720,
    "VOICE_ACTIVE": True
}

# Text to speech singleton
_tts = None

def get_tts():
    global _tts
    if _tts is None:
        _tts = pyttsx3.init()
    return _tts

def speak(text):
    try:
        tts = get_tts()
        tts.say(text)
        tts.runAndWait()
    except Exception as e:
        print("TTS error:", e)

def distance(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])

def load_config(path=None):
    if path is None:
        cfg_path = Path(__file__).parent.parent / "assets" / "sample_config.json"
    else:
        cfg_path = Path(path)
    if cfg_path.exists():
        try:
            return json.loads(cfg_path.read_text())
        except Exception as e:
            print("Failed load config, using defaults:", e)
            return DEFAULTS.copy()
    else:
        return DEFAULTS.copy()
