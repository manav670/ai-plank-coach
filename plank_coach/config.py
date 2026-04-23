# ── config.py ────────────────────────────────────────────────────────────────
# Central configuration: sensitivity presets, thresholds, voice messages
# ─────────────────────────────────────────────────────────────────────────────

import os

# ---------------------------------------------------------------------------
# Gradium TTS
# ---------------------------------------------------------------------------
GRADIUM_API_KEY = os.getenv("GRADIUM_API_KEY", "")

# ---------------------------------------------------------------------------
# Sensitivity presets
# Each preset: (hip_threshold, head_up_threshold, head_down_threshold,
#               consecutive_frames, cooldown_seconds)
# All spatial thresholds are normalised by shoulder-to-ankle body length.
# ---------------------------------------------------------------------------
SENSITIVITY_PRESETS = {
    "low": {
        "hip_threshold":       0.04,
        "head_up_threshold":   0.05,
        "head_down_threshold": 0.18,
        "consecutive_frames":  12,
        "cooldown":            6.0,
    },
    "medium": {
        "hip_threshold":       0.025,
        "head_up_threshold":   0.035,
        "head_down_threshold": 0.14,
        "consecutive_frames":  8,
        "cooldown":            4.0,
    },
    "high": {
        "hip_threshold":       0.015,
        "head_up_threshold":   0.02,
        "head_down_threshold": 0.10,
        "consecutive_frames":  4,
        "cooldown":            2.5,
    },
}

DEFAULT_SENSITIVITY = "medium"

# How many degrees from horizontal counts as "not in plank"
PLANK_ANGLE_THRESHOLD = 30  # degrees

# How many consecutive frames of good form before giving a compliment
GOOD_FORM_FRAMES = 40

# ---------------------------------------------------------------------------
# Voice messages  (cycled in order so the same phrase isn't repeated)
# ---------------------------------------------------------------------------
VOICE_MESSAGES = {
    "hip_high": [
        "Bring those hips down — you're piking.",
        "Lower your hips to form a straight line.",
        "Hips are too high. Drop them back into plank.",
    ],
    "hip_low": [
        "Engage your core and lift your hips up.",
        "Your hips are sagging. Squeeze your glutes.",
        "Drive those hips up — keep a straight line from head to heel.",
    ],
    "head_up": [
        "Lower your head. Keep your neck neutral.",
        "Eyes on the floor — don't crane your neck up.",
        "Neutral spine means neutral neck too. Drop your head slightly.",
    ],
    "head_down": [
        "Lift your head slightly so your neck stays neutral.",
        "Don't tuck your chin too far. Look just in front of your hands.",
    ],
    "not_in_plank": [
        "Get into plank position — body should be horizontal.",
        "Set up your plank: hands under shoulders, body straight.",
    ],
    "good_form": [
        "Great form! Keep it up.",
        "Perfect plank. Stay strong!",
        "Excellent — hold that position.",
        "Looking solid. Keep breathing.",
    ],
}

# ---------------------------------------------------------------------------
# Visual overlay colours  (BGR for OpenCV)
# ---------------------------------------------------------------------------
COLOR_GOOD   = (0, 220, 100)   # green
COLOR_WARN   = (0, 165, 255)   # orange
COLOR_BAD    = (0, 60, 220)    # red
COLOR_HUD    = (220, 220, 220) # light grey text
COLOR_LINE   = (200, 180, 50)  # blue alignment line

# Session log path
SESSION_LOG_PATH = "session_log.json"
