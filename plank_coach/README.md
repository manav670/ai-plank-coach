# 🏋️ AI Plank Coach

Real-time plank form checker using **MediaPipe Pose** + spoken corrections via **Gradium TTS** (or system fallback).

---

## How it works

1. Captures frames from your camera via **OpenCV**.
2. Runs **MediaPipe Pose** to detect 33 body landmarks per frame.
3. Runs **3 geometric checks** each frame:
   - **Hip deviation** – how far hips stray above/below the shoulder→ankle line
   - **Head rise** – whether nose is at/below shoulder (neutral), raised, or drooped
   - **Body angle** – whether body is roughly horizontal (in plank) or not
4. Requires a configurable number of **consecutive bad frames** before alerting (avoids single-frame noise).
5. Plays a **spoken correction** via Gradium TTS, with a cooldown so the same note isn't repeated immediately.
6. Cycles through all messages for a given issue before repeating.
7. Saves a **session summary** to `session_log.json` on exit.

---

## Camera setup ⚠️ Important

Place the camera to your **side** at roughly **torso height**, so your body is horizontal in the frame:

```
[Camera] ──────────────────────────────────────────>
          HEAD ── SHOULDER ── HIP ── KNEE ── ANKLE
```

> Front-facing cameras will NOT work well — the hip-deviation check relies on a side view.

---

## Posture checks

| Issue | Trigger | What you'll hear |
|---|---|---|
| **Hips too high** | Hip above shoulder–ankle line (pike) | "Bring those hips down…" |
| **Hips sagging** | Hip below shoulder–ankle line | "Engage your core and lift them up…" |
| **Head up** | Nose significantly above shoulder level | "Lower your head, keep your neck neutral…" |
| **Head down** | Nose significantly below shoulder level | "Lift your head slightly…" |
| **Not in plank** | Body angle > 30° from horizontal | "Get into plank position…" |
| **Good form** | No issues for a sustained period | "Great form! Keep it up." |

---

## Sensitivity presets

| Preset | Hip threshold | Head-up threshold | Head-down threshold | Consecutive frames | Cooldown |
|---|---|---|---|---|---|
| Low | 0.04 | 0.05 | 0.18 | 12 | 6 s |
| Medium | 0.025 | 0.035 | 0.14 | 8 | 4 s |
| High | 0.015 | 0.02 | 0.10 | 4 | 2.5 s |

---

## Running locally

### Prerequisites
- Python 3.10+
- A camera positioned to your **side** at torso height
- (Optional) A **Gradium API key** from [gradium.ai](https://gradium.ai) for premium TTS

### 1. Clone / download
```bash
git clone <your-repo>
cd plank_coach
```

### 2. Create virtual environment
```bash
python3 -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate
```

### 3. Install dependencies
```bash
pip install -r requirements.txt
```

### 4. (Optional) Set Gradium API key
```bash
export GRADIUM_API_KEY=your-key-here
```

### 5. Run
```bash
bash run.sh
# or directly:
python3 main.py
```

> The MediaPipe pose model (~7 MB) downloads automatically on first run.  
> On macOS, grant camera access when prompted.

---

## Keyboard controls
*(preview window must be focused)*

| Key | Action |
|---|---|
| `q` / `ESC` | Quit |
| `d` | Toggle skeleton + debug overlay |
| `p` | Pause / resume |
| `1` | Sensitivity: low |
| `2` | Sensitivity: medium (default) |
| `3` | Sensitivity: high |

---

## Session log

On exit, a summary is appended to `session_log.json`:

```json
{
  "date": "2026-04-23T09:30:00",
  "duration_seconds": 120.5,
  "sensitivity": "medium",
  "total_corrections": 14,
  "corrections_by_type": {
    "hip_low": 9,
    "head_up": 5
  },
  "compliments": 2
}
```

---

## File structure

```
main.py              – camera loop, key handling, visual overlay
pose_detector.py     – MediaPipe Pose wrapper and landmark helpers
posture_analyzer.py  – geometric plank checks, issue list construction
voice_coach.py       – background thread, per-issue cooldowns, Gradium TTS
session_logger.py    – session stats, JSON persistence
config.py            – sensitivity presets, thresholds, voice messages
run.sh               – launcher: sets SSL_CERT_FILE for Gradium, runs main.py
requirements.txt     – Python dependencies
```
