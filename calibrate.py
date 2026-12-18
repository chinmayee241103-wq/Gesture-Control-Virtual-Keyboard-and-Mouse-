# src/calibrate.py

import time
import cv2
from utils import distance

def calibrate_hand_size(hands_module, cap, duration=3):
    """
    Return average distance between wrist and index tip over `duration` seconds.
    hands_module is a MediaPipe Hands object (i.e., mp_hands.Hands(...))
    """
    start = time.time()
    vals = []
    while time.time() - start < duration:
        success, frame = cap.read()
        if not success:
            continue
        frame = cv2.flip(frame, 1)
        frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = hands_module.process(frame_rgb)
        if results.multi_hand_landmarks:
            hand = results.multi_hand_landmarks[0]
            lm = hand.landmark
            wrist = (lm[0].x, lm[0].y)
            idx = (lm[8].x, lm[8].y)
            vals.append(distance(wrist, idx))
    if vals:
        return sum(vals) / len(vals)
    return None
