# ── main.py ──────────────────────────────────────────────────────────────────
# AI Plank Coach – main camera loop.
#
# Key controls (preview window must be focused):
#   q / ESC  → quit
#   d        → toggle skeleton + debug overlay
#   p        → pause / resume
#   1        → sensitivity: low
#   2        → sensitivity: medium  (default)
#   3        → sensitivity: high
# ─────────────────────────────────────────────────────────────────────────────

import sys
import os
import time
import collections

import cv2
import numpy as np

from config import (
    DEFAULT_SENSITIVITY, SENSITIVITY_PRESETS,
    COLOR_GOOD, COLOR_WARN, COLOR_BAD, COLOR_HUD, COLOR_LINE,
    GOOD_FORM_FRAMES,
)
from pose_detector   import PoseDetector
from posture_analyzer import PostureAnalyzer
from voice_coach     import VoiceCoach
from session_logger  import SessionLogger


# ── helpers ─────────────────────────────────────────────────────────────────

def to_px(norm_pt, w, h):
    """Convert normalised (x,y) → pixel coords."""
    return int(norm_pt[0] * w), int(norm_pt[1] * h)


def draw_hud(frame, sensitivity, paused, debug,
             issues, corrections, compliments, fps):
    h, w = frame.shape[:2]
    pad = 12

    # ── top-left status bar ──────────────────────────────────────────────────
    lines = [
        f"PLANK COACH  |  {time.strftime('%M:%S', time.gmtime(time.time()))}  "
        f"|  Corrections: {corrections}  |  {sensitivity.upper()}  |  {fps:.0f} fps",
    ]
    if paused:
        lines.append("  ⏸  PAUSED")

    for i, line in enumerate(lines):
        y = pad + (i + 1) * 20
        cv2.putText(frame, line, (pad, y),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.55, (30, 30, 30), 3, cv2.LINE_AA)
        cv2.putText(frame, line, (pad, y),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.55, COLOR_HUD, 1, cv2.LINE_AA)

    # ── bottom-left issue badges ─────────────────────────────────────────────
    if not issues:
        badge_color = COLOR_GOOD
        badge_text  = "✓  GOOD FORM"
    else:
        badge_color = COLOR_BAD
        badge_text  = None

    y_base = h - pad
    if badge_text:
        cv2.putText(frame, badge_text, (pad, y_base),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, badge_color, 2, cv2.LINE_AA)
    else:
        for issue in reversed(issues):
            label = issue.replace("_", " ").upper()
            # colour by severity
            colour = COLOR_BAD if issue not in ("head_down",) else COLOR_WARN
            cv2.putText(frame, f"⚠  {label}", (pad, y_base),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.65, colour, 2, cv2.LINE_AA)
            y_base -= 28

    # ── top-right key hints ──────────────────────────────────────────────────
    hints = ["[q] quit", "[d] debug", "[p] pause", "[1/2/3] sensitivity"]
    for i, hint in enumerate(hints):
        x = w - 200
        y = pad + (i + 1) * 20
        cv2.putText(frame, hint, (x, y),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.45, (60, 60, 60), 2, cv2.LINE_AA)
        cv2.putText(frame, hint, (x, y),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.45, COLOR_HUD,  1, cv2.LINE_AA)


def draw_alignment_line(frame, shoulder_pt, hip_pt, ankle_pt):
    """Draw shoulder-to-ankle alignment line and hip deviation dot."""
    h, w = frame.shape[:2]
    if shoulder_pt is None:
        return

    s_px = to_px(shoulder_pt, w, h)
    h_px = to_px(hip_pt, w, h)
    a_px = to_px(ankle_pt, w, h)

    # ideal line (shoulder → ankle)
    cv2.line(frame, s_px, a_px, COLOR_LINE, 2, cv2.LINE_AA)

    # hip deviation dot (yellow)
    cv2.circle(frame, h_px, 8, (0, 230, 230), -1)
    cv2.circle(frame, h_px, 10, (0, 180, 180), 2)


# ── main ─────────────────────────────────────────────────────────────────────

def main():
    sensitivity = DEFAULT_SENSITIVITY

    # Validate Gradium key presence (warn, but don't block)
    from config import GRADIUM_API_KEY
    if not GRADIUM_API_KEY:
        print("[WARN] GRADIUM_API_KEY not set. "
              "Will fall back to system TTS (macOS say / espeak / pyttsx3).")

    detector  = PoseDetector()
    analyzer  = PostureAnalyzer(sensitivity)
    coach     = VoiceCoach(cooldown=SENSITIVITY_PRESETS[sensitivity]["cooldown"])
    logger    = SessionLogger(sensitivity)

    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("[ERROR] Cannot open camera. "
              "Check camera permissions or try a different device index.")
        sys.exit(1)

    cap.set(cv2.CAP_PROP_FRAME_WIDTH,  1280)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)

    debug   = False
    paused  = False
    running = True

    # sliding window for consecutive-bad-frame counting
    issue_counters = collections.defaultdict(int)

    fps_ring  = collections.deque(maxlen=30)
    prev_time = time.time()

    print("AI Plank Coach started. Position camera to your SIDE at torso height.")
    print("Keys: [q/ESC] quit  [d] debug  [p] pause  [1] low  [2] medium  [3] high")

    while running:
        ret, frame = cap.read()
        if not ret:
            print("[ERROR] Failed to read frame from camera.")
            break

        # ── FPS ─────────────────────────────────────────────────────────────
        now = time.time()
        fps_ring.append(1.0 / max(now - prev_time, 1e-6))
        prev_time = now
        fps = sum(fps_ring) / len(fps_ring)

        # ── Key handling ─────────────────────────────────────────────────────
        key = cv2.waitKey(1) & 0xFF
        if key in (ord('q'), 27):          # q or ESC
            running = False
        elif key == ord('d'):
            debug = not debug
        elif key == ord('p'):
            paused = not paused
        elif key == ord('1'):
            sensitivity = "low";    _update(analyzer, coach, logger, sensitivity)
        elif key == ord('2'):
            sensitivity = "medium"; _update(analyzer, coach, logger, sensitivity)
        elif key == ord('3'):
            sensitivity = "high";   _update(analyzer, coach, logger, sensitivity)

        if paused:
            cv2.putText(frame, "PAUSED", (frame.shape[1]//2 - 80, frame.shape[0]//2),
                        cv2.FONT_HERSHEY_SIMPLEX, 2, COLOR_WARN, 4, cv2.LINE_AA)
            cv2.imshow("AI Plank Coach", frame)
            continue

        # ── Pose detection ────────────────────────────────────────────────────
        landmarks, results = detector.process(frame)

        if debug:
            detector.draw_landmarks(frame, results)

        # ── Posture analysis ──────────────────────────────────────────────────
        issues = analyzer.analyse(landmarks, good_form_threshold=GOOD_FORM_FRAMES)

        # ── Consecutive-frame gating ─────────────────────────────────────────
        required = SENSITIVITY_PRESETS[sensitivity]["consecutive_frames"]
        voiced_issues = []
        for issue in issues:
            issue_counters[issue] += 1
            if issue_counters[issue] >= required or issue == "good_form":
                voiced_issues.append(issue)
        # decay counters for issues not seen this frame
        for k in list(issue_counters.keys()):
            if k not in issues:
                issue_counters[k] = max(0, issue_counters[k] - 1)

        # ── Voice & logging ───────────────────────────────────────────────────
        for issue in voiced_issues:
            coach.speak(issue)
            logger.log_issue(issue)

        # ── Alignment line overlay ────────────────────────────────────────────
        shoulder_pt, hip_pt, ankle_pt = analyzer.get_alignment_points(landmarks)
        if shoulder_pt:
            draw_alignment_line(frame, shoulder_pt, hip_pt, ankle_pt)

        # ── HUD ───────────────────────────────────────────────────────────────
        draw_hud(frame, sensitivity, paused, debug,
                 issues, logger.total_corrections, logger.compliments, fps)

        cv2.imshow("AI Plank Coach", frame)

    # ── cleanup ──────────────────────────────────────────────────────────────
    cap.release()
    cv2.destroyAllWindows()
    coach.stop()
    detector.close()
    logger.save()


def _update(analyzer, coach, logger, sensitivity):
    analyzer.set_sensitivity(sensitivity)
    coach.set_cooldown(SENSITIVITY_PRESETS[sensitivity]["cooldown"])
    logger.sensitivity = sensitivity
    print(f"[INFO] Sensitivity → {sensitivity}")


if __name__ == "__main__":
    main()
