# ── pose_detector.py ─────────────────────────────────────────────────────────
# Compatible with mediapipe 0.10.30+  (Tasks API only, no legacy solutions)
# ─────────────────────────────────────────────────────────────────────────────

import os
import urllib.request
import cv2
import mediapipe as mp
from mediapipe.tasks import python as mp_python
from mediapipe.tasks.python.vision import PoseLandmarker, PoseLandmarkerOptions
from mediapipe.tasks.python.vision import RunningMode

MODEL_URL  = ("https://storage.googleapis.com/mediapipe-models/"
              "pose_landmarker/pose_landmarker_lite/float16/1/"
              "pose_landmarker_lite.task")
MODEL_PATH = "pose_landmarker_lite.task"

IDX = {
    "nose":           0,
    "left_shoulder":  11,
    "right_shoulder": 12,
    "left_hip":       23,
    "right_hip":      24,
    "left_knee":      25,
    "right_knee":     26,
    "left_ankle":     27,
    "right_ankle":    28,
}

POSE_CONNECTIONS = [
    (11,12),(11,13),(13,15),(12,14),(14,16),
    (11,23),(12,24),(23,24),(23,25),(24,26),
    (25,27),(26,28),(27,29),(28,30),(29,31),(30,32),
    (0,11),(0,12),
]

def _download_model():
    if not os.path.exists(MODEL_PATH):
        print("[INFO] Downloading MediaPipe pose model (~7 MB)…")
        urllib.request.urlretrieve(MODEL_URL, MODEL_PATH)
        print("[INFO] Model downloaded.")

class PoseDetector:

    def __init__(self):
        _download_model()
        base_opts = mp_python.BaseOptions(model_asset_path=MODEL_PATH)
        opts = PoseLandmarkerOptions(
            base_options=base_opts,
            running_mode=RunningMode.IMAGE,
            num_poses=1,
            min_pose_detection_confidence=0.5,
            min_pose_presence_confidence=0.5,
            min_tracking_confidence=0.5,
        )
        self._landmarker = PoseLandmarker.create_from_options(opts)

    def process(self, bgr_frame):
        rgb = cv2.cvtColor(bgr_frame, cv2.COLOR_BGR2RGB)
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
        results = self._landmarker.detect(mp_image)

        if not results.pose_landmarks:
            return None, results

        lm_list = results.pose_landmarks[0]
        landmarks = {
            name: (lm_list[idx].x,
                   lm_list[idx].y,
                   lm_list[idx].z,
                   lm_list[idx].visibility)
            for name, idx in IDX.items()
        }
        return landmarks, results

    def draw_landmarks(self, frame, results):
        if not results.pose_landmarks:
            return
        h, w = frame.shape[:2]
        lm = results.pose_landmarks[0]
        for a, b in POSE_CONNECTIONS:
            if a < len(lm) and b < len(lm):
                x1, y1 = int(lm[a].x * w), int(lm[a].y * h)
                x2, y2 = int(lm[b].x * w), int(lm[b].y * h)
                cv2.line(frame, (x1,y1), (x2,y2), (80,80,80), 2, cv2.LINE_AA)
        for pt in lm:
            x, y = int(pt.x * w), int(pt.y * h)
            cv2.circle(frame, (x, y), 4, (0, 255, 120), -1)

    def close(self):
        self._landmarker.close()
        