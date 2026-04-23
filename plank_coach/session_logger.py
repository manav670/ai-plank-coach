# ── session_logger.py ────────────────────────────────────────────────────────
# Tracks per-session stats and appends a summary to session_log.json on exit.
# ─────────────────────────────────────────────────────────────────────────────

import json
import os
import time
from datetime import datetime
from collections import defaultdict

from config import SESSION_LOG_PATH


class SessionLogger:

    def __init__(self, sensitivity: str):
        self.sensitivity      = sensitivity
        self.start_time       = time.time()
        self.total_corrections = 0
        self.corrections_by_type = defaultdict(int)
        self.compliments      = 0

    # ── event recording ──────────────────────────────────────────────────────

    def log_issue(self, issue_key: str):
        if issue_key == "good_form":
            self.compliments += 1
        elif issue_key != "not_in_plank":
            self.total_corrections += 1
            self.corrections_by_type[issue_key] += 1

    # ── persistence ──────────────────────────────────────────────────────────

    def save(self):
        duration = round(time.time() - self.start_time, 1)
        entry = {
            "date":               datetime.now().isoformat(timespec="seconds"),
            "duration_seconds":   duration,
            "sensitivity":        self.sensitivity,
            "total_corrections":  self.total_corrections,
            "corrections_by_type": dict(self.corrections_by_type),
            "compliments":        self.compliments,
        }

        history = []
        if os.path.exists(SESSION_LOG_PATH):
            try:
                with open(SESSION_LOG_PATH) as f:
                    history = json.load(f)
                if not isinstance(history, list):
                    history = [history]
            except (json.JSONDecodeError, IOError):
                history = []

        history.append(entry)
        with open(SESSION_LOG_PATH, "w") as f:
            json.dump(history, f, indent=2)

        print(f"\n{'─'*50}")
        print("SESSION SUMMARY")
        print(f"  Duration:         {duration:.1f}s")
        print(f"  Sensitivity:      {self.sensitivity}")
        print(f"  Total corrections:{self.total_corrections}")
        for k, v in self.corrections_by_type.items():
            print(f"    {k:20s}: {v}")
        print(f"  Compliments:      {self.compliments}")
        print(f"  Log saved → {SESSION_LOG_PATH}")
        print('─'*50)
        return entry
