# src/main.py

import sys
import time
from utils import load_config, speak
from gestures import GestureController
from voice import VoiceController

def main():
    cfg = load_config()

    # create controllers
    gesture = GestureController(cfg)
    voice = VoiceController(active=True)

    # start voice thread
    voice.start()

    # run gesture loop (blocking)
    try:
        gesture.run(camera_index=0)
    except KeyboardInterrupt:
        print('Interrupted')
    finally:
        # stop voice thread cleanly
        voice.stop()
        speak('Shutting down')

if __name__ == '__main__':
    main()
