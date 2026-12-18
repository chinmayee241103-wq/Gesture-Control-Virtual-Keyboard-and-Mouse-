import cv2
import mediapipe as mp
import pyautogui
import time
import math
from utils import distance
from voice import speak

mp_hands = mp.solutions.hands
mp_drawing = mp.solutions.drawing_utils

class GestureController:
    def __init__(self, config):
        self.config = config
        self.screen_w, self.screen_h = pyautogui.size()
        self.prev_x = 0
        self.prev_y = 0
        self.pinch_down = False
        self.last_pinch_time = 0
        self.last_click_time = 0

        # NEW FEATURE: zoom memory
        self.prev_zoom_dist = None
        self.zoom_cooldown = 0

        # NEW FEATURE: drag mode
        self.drag_active = False

    def map_coords(self, x, y, frame_w, frame_h):
        if x <= 1 and y <= 1:
            screen_x = self.screen_w * x
            screen_y = self.screen_h * y
        else:
            screen_x = self.screen_w * (x / frame_w)
            screen_y = self.screen_h * (y / frame_h)
        return screen_x, screen_y

    # -------------------------------------------------------------------
    # NEW FEATURE: ZOOM GESTURE (Pinch distance change)
    # -------------------------------------------------------------------
    def process_zoom(self, thumb, index):
        dist = distance(thumb, index)

        if self.prev_zoom_dist is None:
            self.prev_zoom_dist = dist
            return None

        diff = dist - self.prev_zoom_dist

        # Avoid too frequent zooms
        if time.time() < self.zoom_cooldown:
            return None

        # Zoom In
        if diff > 0.05:
            pyautogui.hotkey("ctrl", "+")
            speak("Zooming in")
            self.zoom_cooldown = time.time() + 0.4
            return "Zoom In"

        # Zoom Out
        if diff < -0.05:
            pyautogui.hotkey("ctrl", "-")
            speak("Zooming out")
            self.zoom_cooldown = time.time() + 0.4
            return "Zoom Out"

        self.prev_zoom_dist = dist
        return None

    # -------------------------------------------------------------------
    # NEW FEATURE: DRAG & DROP
    # -------------------------------------------------------------------
    def process_drag(self, thumb, index):
        d = distance(thumb, index)

        if d < 0.03 and not self.drag_active:
            self.drag_active = True
            pyautogui.mouseDown()
            speak("Dragging")
            return "Drag Start"

        if d > 0.05 and self.drag_active:
            self.drag_active = False
            pyautogui.mouseUp()
            speak("Dropped")
            return "Dropped"

        return None

    # -------------------------------------------------------------------
    # NEW FEATURE: COPY / PASTE
    # -------------------------------------------------------------------
    def process_copy_paste(self, thumb, index, middle):
        d1 = distance(thumb, index)
        d2 = distance(thumb, middle)

        # COPY → (thumb-index pinch + middle close)
        if d1 < 0.035 and d2 < 0.045:
            pyautogui.hotkey("ctrl", "c")
            speak("Copied")
            return "Copied"

        # PASTE → (thumb-index pinch hold)  
        if d1 < 0.035:
            if time.time() - self.last_click_time > 0.7:
                pyautogui.hotkey("ctrl", "v")
                speak("Pasted")
                self.last_click_time = time.time()
                return "Pasted"

        return None

    # -------------------------------------------------------------------
    # MAIN LOOP
    # -------------------------------------------------------------------
    def run(self, camera_index=0):
        cap = cv2.VideoCapture(camera_index, cv2.CAP_DSHOW if hasattr(cv2, 'CAP_DSHOW') else 0)
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.config['CAM_WIDTH'])
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.config['CAM_HEIGHT'])

        with mp_hands.Hands(static_image_mode=False, max_num_hands=1, 
                             min_detection_confidence=0.6, 
                             min_tracking_confidence=0.6) as hands:

            while cap.isOpened():
                success, frame = cap.read()
                if not success:
                    time.sleep(0.1)
                    continue

                frame = cv2.flip(frame,1)
                frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                results = hands.process(frame_rgb)
                h, w, _ = frame.shape
                overlay_text = 'No hands'

                if results.multi_hand_landmarks:
                    hand = results.multi_hand_landmarks[0]
                    mp_drawing.draw_landmarks(frame, hand, mp_hands.HAND_CONNECTIONS)
                    lm = hand.landmark

                    idx = (lm[8].x, lm[8].y)
                    thumb = (lm[4].x, lm[4].y)
                    mid = (lm[12].x, lm[12].y)

                    sx, sy = self.map_coords(idx[0], idx[1], w, h)
                    cur_x = self.prev_x + (sx - self.prev_x) * self.config['SMOOTHING']
                    cur_y = self.prev_y + (sy - self.prev_y) * self.config['SMOOTHING']

                    index_extended = lm[8].y < lm[6].y
                    middle_extended = lm[12].y < lm[10].y

                    # --------------------------- Movement ---------------------------
                    if index_extended and not middle_extended:
                        pyautogui.moveTo(cur_x, cur_y, _pause=False)
                        overlay_text = 'Move'
                        self.prev_x, self.prev_y = cur_x, cur_y

                    # --------------------------- New Gestures ---------------------------

                    # DRAG & DROP
                    drag_status = self.process_drag(thumb, idx)
                    if drag_status:
                        overlay_text = drag_status

                    # ZOOM
                    zoom_status = self.process_zoom(thumb, idx)
                    if zoom_status:
                        overlay_text = zoom_status

                    # COPY / PASTE
                    cp = self.process_copy_paste(thumb, idx, mid)
                    if cp:
                        overlay_text = cp

                    # --------------------------- Your Existing Tap Click ---------------------------
                    d_thumb_index = distance(thumb, idx)

                    if d_thumb_index < self.config['PINCH_THRESHOLD']:
                        now = time.time()
                        if not self.pinch_down:
                            self.pinch_down = True
                            if now - self.last_pinch_time < self.config['DOUBLE_CLICK_TIME']:
                                pyautogui.doubleClick()
                                overlay_text = 'Double Click'
                                self.last_pinch_time = 0
                            else:
                                self.last_pinch_time = now
                            pyautogui.mouseDown()
                        else:
                            overlay_text = 'Pinch Hold'
                    else:
                        if self.pinch_down:
                            pyautogui.mouseUp()
                            self.pinch_down = False
                            overlay_text = 'Pinch UP'

                        # Tap click
                        if (not index_extended) and (not middle_extended):
                            now = time.time()
                            if now - self.last_click_time > 0.5:
                                pyautogui.click()
                                overlay_text = 'Tap Click'
                                self.last_click_time = now

                    # --------------------------- Scroll Gesture ---------------------------
                    if index_extended and middle_extended and not self.pinch_down:
                        my = self.map_coords(mid[0], mid[1], w, h)[1]
                        dy = my - self.prev_y
                        if abs(dy) > 20:
                            if dy < 0:
                                pyautogui.scroll(self.config['SCROLL_SENSITIVITY'])
                                overlay_text = 'Scroll Up'
                            else:
                                pyautogui.scroll(-self.config['SCROLL_SENSITIVITY'])
                                overlay_text = 'Scroll Down'
                            self.prev_y = my

                cv2.putText(frame, f"Mode: {overlay_text}", (10,30), cv2.FONT_HERSHEY_SIMPLEX, 1, (0,255,0), 2)
                cv2.putText(frame, f"Voice: (toggle in main)", (10,60), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0,255,255), 2)

                cv2.imshow('Gesture+Voice Control', frame)
                key = cv2.waitKey(1) & 0xFF
                if key == ord('q'):
                    break

        cap.release()
        cv2.destroyAllWindows()
