"""
Air Canvas Pro — Flask Backend
Runs on Render.com (free tier)
Browser sends webcam frames → Flask + MediaPipe processes → returns landmarks
Browser draws everything (canvas, skeleton, UI)
"""

from flask import Flask, render_template, request, jsonify
from flask_cors import CORS
import numpy as np
import base64
import cv2
import os
import urllib.request
import math
import threading

import mediapipe as mp
from mediapipe.tasks import python as mp_python
from mediapipe.tasks.python import vision as mp_vision

app = Flask(__name__)
CORS(app)

# ─────────────────────────────────────────────
#  MODEL DOWNLOAD & LOAD (once at startup)
# ─────────────────────────────────────────────
MODEL_PATH = "hand_landmarker.task"
MODEL_URL  = (
    "https://storage.googleapis.com/mediapipe-models/"
    "hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task"
)

def load_model():
    if not os.path.exists(MODEL_PATH):
        print("Downloading hand model...")
        urllib.request.urlretrieve(MODEL_URL, MODEL_PATH)
        print("Model ready.")

    base_opts = mp_python.BaseOptions(model_asset_path=MODEL_PATH)
    opts = mp_vision.HandLandmarkerOptions(
        base_options=base_opts,
        running_mode=mp_vision.RunningMode.IMAGE,  # IMAGE mode for per-request processing
        num_hands=2,
        min_hand_detection_confidence=0.6,
        min_hand_presence_confidence=0.6,
        min_tracking_confidence=0.5,
    )
    return mp_vision.HandLandmarker.create_from_options(opts)

print("Loading MediaPipe model...")
landmarker = load_model()
model_lock = threading.Lock()
frame_counter = 0
print("Model loaded. Server ready.")

# ─────────────────────────────────────────────
#  FINGER STATE DETECTION
# ─────────────────────────────────────────────
def finger_states(lms, handedness):
    diff = lms[4]["x"] - lms[3]["x"]
    thumb = diff < -0.01 if handedness == "Right" else diff > 0.01
    fingers = [thumb]
    for tip, pip in [(8,6),(12,10),(16,14),(20,18)]:
        fingers.append(lms[tip]["y"] < lms[pip]["y"] - 0.02)
    return fingers

# ─────────────────────────────────────────────
#  GESTURE CLASSIFY
# ─────────────────────────────────────────────
def classify_gesture(fingers):
    thumb, index, middle, ring, pinky = fingers
    count = sum(fingers)

    if count == 5:                                          return "toolbar"
    if index and middle and not ring and not pinky:         return "hover"
    if index and not middle and not ring and not pinky:     return "draw"
    if count == 0:                                          return "erase"
    if thumb and not index and not middle and not ring and not pinky: return "undo"
    if pinky and not index and not middle and not ring:     return "save"
    if index and middle and ring and not pinky:             return "clear"
    return "idle"

# ─────────────────────────────────────────────
#  ROUTES
# ─────────────────────────────────────────────
@app.route("/")
def index():
    return render_template("index.html")

@app.route("/detect", methods=["POST"])
def detect():
    """
    Receives a base64 JPEG frame from the browser.
    Returns: hand landmarks + gesture as JSON.
    Browser handles ALL drawing.
    """
    global frame_counter

    data = request.get_json()
    if not data or "frame" not in data:
        return jsonify({"hands": []})

    # Decode base64 image
    try:
        img_b64  = data["frame"].split(",")[-1]  # strip "data:image/jpeg;base64,"
        img_bytes = base64.b64decode(img_b64)
        img_arr   = np.frombuffer(img_bytes, np.uint8)
        img       = cv2.imdecode(img_arr, cv2.IMREAD_COLOR)
        if img is None:
            return jsonify({"hands": []})
    except Exception as e:
        return jsonify({"hands": [], "error": str(e)})

    # Convert BGR → RGB for MediaPipe
    rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
    mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)

    # Run detection (thread-safe)
    with model_lock:
        result = landmarker.detect(mp_image)

    hands_out = []

    if result.hand_landmarks:
        for lms_raw, hand_info in zip(result.hand_landmarks, result.handedness):
            handedness = hand_info[0].category_name

            # Serialize landmarks as list of {x,y,z}
            lms_list = [{"x": lm.x, "y": lm.y, "z": lm.z} for lm in lms_raw]

            fingers  = finger_states(lms_list, handedness)
            gesture  = classify_gesture(fingers)

            hands_out.append({
                "landmarks":  lms_list,
                "handedness": handedness,
                "fingers":    fingers,
                "gesture":    gesture,
            })

    return jsonify({"hands": hands_out})

@app.route("/health")
def health():
    return jsonify({"status": "ok", "model": "loaded"})

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)
