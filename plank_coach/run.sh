#!/usr/bin/env bash
# ── run.sh ───────────────────────────────────────────────────────────────────
# Launcher for AI Plank Coach.
# Handles SSL cert path for Gradium TTS on macOS.
# ─────────────────────────────────────────────────────────────────────────────

set -e

# ── Check for Gradium key (warn only — app still works with system TTS) ──────
if [ -z "$GRADIUM_API_KEY" ]; then
  echo "⚠  GRADIUM_API_KEY is not set."
  echo "   Voice coaching will use system TTS (macOS say / espeak / pyttsx3)."
  echo "   For Gradium TTS: export GRADIUM_API_KEY=your-key-here"
  echo ""
fi

# ── Fix SSL certs on macOS (needed for Gradium API calls) ────────────────────
if [[ "$OSTYPE" == "darwin"* ]]; then
  CERT=$(python3 -c "import certifi; print(certifi.where())" 2>/dev/null || true)
  if [ -n "$CERT" ]; then
    export SSL_CERT_FILE="$CERT"
    export REQUESTS_CA_BUNDLE="$CERT"
  fi
fi

# ── Run ──────────────────────────────────────────────────────────────────────
python3 main.py "$@"
