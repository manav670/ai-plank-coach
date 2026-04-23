# ── posture_analyzer.py ──────────────────────────────────────────────────────
# All geometric plank-form checks.
# Everything is normalised by shoulder-to-ankle body length so the thresholds
# work regardless of how far the person is from the camera.
# ─────────────────────────────────────────────────────────────────────────────

import math
from config import SENSITIVITY_PRESETS, DEFAULT_SENSITIVITY, PLANK_ANGLE_THRESHOLD


def _midpoint(a, b):
    """Return midpoint of two (x, y) tuples."""
    return ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)


def _dist(a, b):
    return math.sqrt((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2)


def _angle_from_horizontal(p1, p2):
    """
    Angle in degrees between the line p1→p2 and the horizontal axis.
    0° = perfectly horizontal, 90° = vertical.
    """
    dx = p2[0] - p1[0]
    dy = p2[1] - p1[1]
    return abs(math.degrees(math.atan2(dy, dx)))


def _point_line_signed_dist(point, line_start, line_end):
    """
    Signed perpendicular distance from *point* to the line defined by
    line_start → line_end, normalised by the line length.
    Positive = point is above the line (in image coords, lower y value).
    """
    lx = line_end[0]  - line_start[0]
    ly = line_end[1]  - line_start[1]
    length = math.sqrt(lx * lx + ly * ly)
    if length < 1e-6:
        return 0.0
    # signed area of the triangle / base length
    signed = ((line_end[0] - line_start[0]) * (line_start[1] - point[1]) -
              (line_start[0] - point[0]) * (line_end[1] - line_start[1]))
    return signed / (length * length) * length  # normalised signed dist


class PostureAnalyzer:
    """
    Analyses a set of pose landmarks and returns a list of active issues.

    Issues (strings):
        "hip_high"    – hips above the shoulder-ankle alignment line
        "hip_low"     – hips sagging below the line
        "head_up"     – nose significantly above shoulder level
        "head_down"   – nose significantly below shoulder level
        "not_in_plank"– body is not roughly horizontal
        "good_form"   – no issues detected for GOOD_FORM_FRAMES frames
    """

    def __init__(self, sensitivity: str = DEFAULT_SENSITIVITY):
        self.set_sensitivity(sensitivity)
        self._good_frames = 0

    def set_sensitivity(self, sensitivity: str):
        preset = SENSITIVITY_PRESETS.get(sensitivity, SENSITIVITY_PRESETS[DEFAULT_SENSITIVITY])
        self.hip_threshold      = preset["hip_threshold"]
        self.head_up_threshold  = preset["head_up_threshold"]
        self.head_down_threshold= preset["head_down_threshold"]
        self.consecutive_frames = preset["consecutive_frames"]
        self.cooldown           = preset["cooldown"]
        self.sensitivity_name   = sensitivity

    def analyse(self, landmarks: dict, good_form_threshold: int = 40) -> list[str]:
        """
        Parameters
        ----------
        landmarks : dict returned by PoseDetector.process()
        good_form_threshold : consecutive issue-free frames → "good_form"

        Returns
        -------
        list of issue strings (empty = still processing)
        """
        if landmarks is None:
            self._good_frames = 0
            return ["not_in_plank"]

        # ── extract 2-D points (x, y normalised 0-1) ────────────────────────
        def pt(name):
            return landmarks[name][0], landmarks[name][1]

        shoulder = _midpoint(pt("left_shoulder"), pt("right_shoulder"))
        hip      = _midpoint(pt("left_hip"),      pt("right_hip"))
        ankle    = _midpoint(pt("left_ankle"),     pt("right_ankle"))
        nose     = pt("nose")

        body_length = _dist(shoulder, ankle)
        if body_length < 0.01:          # person not visible / too small
            return []

        issues = []

        # ── 1. Plank angle (body must be roughly horizontal) ─────────────────
        angle = _angle_from_horizontal(shoulder, ankle)
        # In image coords, a horizontal person → angle near 0° or 180°
        # We want the acute angle from horizontal:
        acute = angle if angle <= 90 else 180 - angle
        if acute > PLANK_ANGLE_THRESHOLD:
            issues.append("not_in_plank")
            self._good_frames = 0
            return issues          # no point checking form if not in plank

        # ── 2. Hip deviation from shoulder-ankle line ────────────────────────
        hip_dev = _point_line_signed_dist(hip, shoulder, ankle) / body_length
        if hip_dev > self.hip_threshold:
            issues.append("hip_high")
        elif hip_dev < -self.hip_threshold:
            issues.append("hip_low")

        # ── 3. Head position relative to shoulder level ──────────────────────
        # In image coords y increases downward, so a *lower* y = higher in frame
        head_rel = (shoulder[1] - nose[1]) / body_length  # +ve → nose above shoulder
        if head_rel > self.head_up_threshold:
            issues.append("head_up")
        elif head_rel < -self.head_down_threshold:
            issues.append("head_down")

        # ── 4. Good-form tracking ────────────────────────────────────────────
        if not issues:
            self._good_frames += 1
            if self._good_frames >= good_form_threshold:
                self._good_frames = 0          # reset so it's not constant
                return ["good_form"]
        else:
            self._good_frames = 0

        return issues

    def get_alignment_points(self, landmarks: dict):
        """Return (shoulder_pt, hip_pt, ankle_pt) in normalised coords."""
        if landmarks is None:
            return None, None, None

        def pt(name):
            return landmarks[name][0], landmarks[name][1]

        shoulder = _midpoint(pt("left_shoulder"), pt("right_shoulder"))
        hip      = _midpoint(pt("left_hip"),      pt("right_hip"))
        ankle    = _midpoint(pt("left_ankle"),     pt("right_ankle"))
        return shoulder, hip, ankle
