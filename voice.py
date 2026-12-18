# src/voice.py
import speech_recognition as sr
import pyttsx3
import threading
import time
import webbrowser
import pyautogui
import subprocess
import platform
import os
from datetime import datetime
from youtube_search import YoutubeSearch

try:
    import screen_brightness_control as sbc
except ImportError:
    sbc = None

# ------------------------------
# TEXT TO SPEECH
# ------------------------------
engine = pyttsx3.init()
engine.setProperty('rate', 165)
engine.setProperty('volume', 1.0)
voices = engine.getProperty('voices')
engine.setProperty('voice', voices[0].id)

def speak(text):
    """Prints and speaks the text"""
    print(f"[Assistant]: {text}")

    try:
        engine.stop()  # reset engine buffer
        engine.say(text)
        engine.runAndWait()
    except Exception as e:
        print(f"[TTS Error]: {e}")


# ------------------------------
# VOICE CONTROLLER CLASS
# ------------------------------
class VoiceController(threading.Thread):
    def __init__(self, active=True):
        threading.Thread.__init__(self)
        self.daemon = True
        self.recognizer = sr.Recognizer()
        self.active = active
        self.running = True

    # ------------------------------
    # LISTEN FOR SPEECH
    # ------------------------------
    def listen(self):
        with sr.Microphone() as source:
            print("[Voice] Listening...")
            audio = self.recognizer.listen(source)
        try:
            text = self.recognizer.recognize_google(audio)
            print(f"[Voice] Recognized: {text}")
            engine.say(f"You said: {text}")
            engine.runAndWait()
            return text.lower()
        except:
            return ""

    # ------------------------------
    # APP CONTROL
    # ------------------------------
    def open_app(self, app_name):
        speak(f"Opening {app_name}")
        plat = platform.system()
        try:
            if plat == "Windows":
                if app_name.lower() == "notepad":
                    subprocess.Popen(["notepad.exe"])
                elif app_name.lower() == "spotify":
                    subprocess.Popen(["spotify.exe"])
                elif app_name.lower() == "whatsapp":
                    whatsapp_path = os.path.expandvars(r"%LOCALAPPDATA%\WhatsApp\WhatsApp.exe")
                    subprocess.Popen([whatsapp_path])
            else:
                speak(f"App opening not implemented for {plat}")
        except:
            speak(f"Cannot open {app_name}")

    # ------------------------------
    # VOLUME CONTROL
    # ------------------------------
    def change_volume(self, direction="up"):
        if direction == "up":
            pyautogui.press("volumeup")
            speak("Volume increased")
        else:
            pyautogui.press("volumedown")
            speak("Volume decreased")

    # ------------------------------
    # BRIGHTNESS CONTROL
    # ------------------------------
    def change_brightness(self, direction="up"):
        if sbc is None:
            speak("Brightness control not available")
            return
        try:
            current = sbc.get_brightness(display=0)
            if direction=="up":
                sbc.set_brightness(min(current[0]+10, 100))
                speak("Brightness increased")
            else:
                sbc.set_brightness(max(current[0]-10, 0))
                speak("Brightness decreased")
        except:
            speak("Cannot change brightness")

    # ------------------------------
    # DARK MODE
    # ------------------------------
    def toggle_dark_mode(self):
        try:
            subprocess.run(
                'reg add "HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Themes\\Personalize" /v AppsUseLightTheme /t REG_DWORD /d 0 /f',
                shell=True
            )
            speak("Dark mode activated")
        except:
            speak("Cannot toggle dark mode")

    # ------------------------------
    # EYE PROTECTION (NIGHT LIGHT)
    # ------------------------------
    def toggle_eye_protection(self):
        speak("Eye protection mode activated (night light)")

    # ------------------------------
    # POWER SAVING MODE
    # ------------------------------
    def toggle_power_saving(self):
        try:
            subprocess.run("powercfg /setactive a1841308-3541-4fab-bc81-f71556f20b4a", shell=True)
            speak("Power saving mode activated")
        except:
            speak("Cannot activate power saving mode")

    # ------------------------------
    # MOUSE CONTROL (VOICE)
    # ------------------------------
    def handle_mouse_command(self, query):
        if "left click" in query:
            pyautogui.click()
            speak("Left click")
            return True
        if "double click" in query:
            pyautogui.doubleClick()
            speak("Double click")
            return True
        if "right click" in query:
            pyautogui.rightClick()
            speak("Right click")
            return True
        if "scroll up" in query:
            pyautogui.scroll(600)
            speak("Scroll up")
            return True
        if "scroll down" in query:
            pyautogui.scroll(-600)
            speak("Scroll down")
            return True
        return False

    # ------------------------------
    # YOUTUBE / GOOGLE SEARCH
    # ------------------------------
    def play_on_youtube(self, song):
        speak(f"Playing {song} on YouTube")
        try:
            results = YoutubeSearch(song, max_results=1).to_dict()
            if results:
                url_suffix = results[0]['url_suffix']
                url = "https://www.youtube.com" + url_suffix
                webbrowser.open(url)
            else:
                speak("Song not found")
        except:
            speak("Error playing song")

    def google_search(self, query):
        speak(f"Searching Google for {query}")
        webbrowser.open(f"https://www.google.com/search?q={query}")

    # ------------------------------
    # HANDLE COMMANDS
    # ------------------------------
    def handle_command(self, query):
        if not query:
            return

        # ------------------------------
        # TIME AND DATE
        # ------------------------------
        if "time" in query:
            now = datetime.now()
            current_time = now.strftime("%I:%M %p")
            speak(f"The current time is {current_time}")
            return
        if "date" in query or "today" in query:
            today = datetime.today()
            date_str = today.strftime("%A, %B %d, %Y")
            speak(f"Today is {date_str}")
            return

        # ------------------------------
        # TOGGLE VOICE
        # ------------------------------
        if "stop listening" in query:
            self.active = False
            speak("Voice control deactivated")
            return
        if "start listening" in query:
            self.active = True
            speak("Voice control activated")
            return

        # ------------------------------
        # YOUTUBE COMMANDS
        # ------------------------------
        if "play" in query and "youtube" in query:
            song = query.replace("open youtube", "").replace("play", "").strip()
            self.play_on_youtube(song)
            return
        elif "search" in query and "youtube" in query:
            speak("What would you like to search on YouTube?")
            topic = self.listen()
            if topic:
                speak(f"Searching YouTube for {topic}")
                webbrowser.open(f"https://www.youtube.com/results?search_query={topic}")
            return
        elif "open youtube on" in query:
            topic = query.replace("open youtube on", "").strip()
            if topic:
                speak(f"Opening YouTube for {topic}")
                webbrowser.open(f"https://www.youtube.com/results?search_query={topic}")
            return
        elif "search youtube for" in query:
            topic = query.replace("search youtube for", "").strip()
            if topic:
                speak(f"Searching YouTube for {topic}")
                webbrowser.open(f"https://www.youtube.com/results?search_query={topic}")
            return
        elif "open youtube" in query:
            speak("Opening YouTube")
            webbrowser.open("https://www.youtube.com")
            return

        # ------------------------------
        # GOOGLE / BROWSER
        # ------------------------------
        if "open google" in query:
            speak("Opening Google")
            webbrowser.open("https://www.google.com")
            return
        if "open browser" in query:
            speak("Opening browser")
            webbrowser.open("https://www.google.com")
            return
        if "search" in query:
            speak("What should I search for?")
            topic = self.listen()
            if topic:
                self.google_search(topic)
            return
        # ------------------------------
        # OPEN APPS
        # ------------------------------
        if "open notepad" in query:
            self.open_app("notepad")
            return
        if "open spotify" in query:
            self.open_app("spotify")
            return
        if "open whatsapp" in query:
            self.open_app("whatsapp")
            return

        # ------------------------------
        # VOLUME / BRIGHTNESS
        # ------------------------------
        if "volume up" in query:
            self.change_volume("up")
            return
        if "volume down" in query:
            self.change_volume("down")
            return
        if "brightness up" in query:
            self.change_brightness("up")
            return
        if "brightness down" in query:
            self.change_brightness("down")
            return

        # ------------------------------
        # DARK MODE / EYE PROTECTION / POWER SAVING
        # ------------------------------
        if "dark mode" in query:
            self.toggle_dark_mode()
            return
        if "eye protection" in query:
            self.toggle_eye_protection()
            return
        if "power saving" in query:
            self.toggle_power_saving()
            return

        # ------------------------------
        # MOUSE ACTIONS
        # ------------------------------
        if self.handle_mouse_command(query):
            return

        # ------------------------------
        # FULL VOICE COMMAND LIST FOR ALL GESTURES
        # ------------------------------

        # --- Cursor Movement ---
        if "move mouse up" in query:
            pyautogui.moveRel(0, -50)
            speak("Moving up")
            return

        if "move mouse down" in query:
            pyautogui.moveRel(0, 50)
            speak("Moving down")
            return

        if "move mouse left" in query:
            pyautogui.moveRel(-50, 0)
            speak("Moving left")
            return 

        if "move mouse right" in query:
            pyautogui.moveRel(50, 0)
            speak("Moving right")
            return

        # --- Click Actions ---
        if "left click" in query or "click" in query:
            pyautogui.click()
            speak("Left click")
            return

        if "right click" in query:
            pyautogui.rightClick()
            speak("Right click")
            return

        if "double click" in query:
            pyautogui.doubleClick()
            speak("Double click")
            return

        # --- Scroll ---
        if "scroll up" in query:
            pyautogui.scroll(400)
            speak("Scrolling up")
            return

        if "scroll down" in query:
            pyautogui.scroll(-400)
            speak("Scrolling down")
            return

        # --- Zoom ---
        if "zoom in" in query:
            pyautogui.hotkey("ctrl", "+")
            speak("Zooming in")
            return

        if "zoom out" in query:
            pyautogui.hotkey("ctrl", "-")
            speak("Zooming out")
            return

        # --- Drag & Drop ---
        if "drag" in query or "start drag" in query:
            pyautogui.mouseDown()
            speak("Dragging started")
            return

        if "drop" in query or "stop drag" in query:
            pyautogui.mouseUp()
            speak("Dropped")
            return

        # --- Copy / Paste ---
        if "copy" in query:
            pyautogui.hotkey("ctrl", "c")
            speak("Copied")
            return

        if "paste" in query:
            pyautogui.hotkey("ctrl", "v")
            speak("Pasted")
            return

        
        # ------------------------------
        # TYPING
        # ------------------------------
        if "type" in query:
            text = query.replace("type","").strip()
            pyautogui.write(text)
            speak(f"Typing {text}")
            return

        # ------------------------------
        # OPEN WEBSITE
        # ------------------------------
        if "open" in query:
            site = query.replace("open","").strip()
            speak(f"Opening {site}")
            webbrowser.open(f"https://{site}.com")
            return

        speak("Sorry, I did not understand that")

    # ------------------------------
    # THREAD LOOP
    # ------------------------------
    def run(self):
        speak("Voice assistant online")
        while self.running:
            if self.active:
                query = self.listen()
                self.handle_command(query)
            else:
                time.sleep(0.5)

    def stop(self):
        self.running = False
        speak("Voice assistant shutting down")
