# Air Canvas (Hand‑gesture Drawing)

Draw in the air with your index finger using your Mac’s webcam. Powered by OpenCV and MediaPipe Hands. The app auto‑detects a working camera and recovers from initial black frames.

## Features
- Hand tracking with MediaPipe (single hand)
- Draw with index finger, erase with two fingers, clear with five
- Saves drawings to PNG
- Robust camera auto‑detection (tries multiple indices/backends on macOS)

## Requirements
- macOS (tested on Apple Silicon); Windows/Linux should also work
- Python 3.9+ (Homebrew Python recommended on macOS)

## Setup
```bash
# 1) Create a virtual environment (recommended)
python3 -m venv .venv
source .venv/bin/activate

# 2) Install dependencies
pip install -r requirements.txt
```

## Run
```bash
python main.py
```

## Controls
- Gestures
  - One finger (index): draw
  - Two fingers (index + middle): eraser
  - Five fingers (open hand): clear canvas
  - Fist (0 fingers): pause
- Keyboard
  - s: save drawing as PNG (timestamped)
  - q: quit

## How it works
- Camera bootstrap
  - Tries AVFoundation (macOS) and default backend across indices 0..5
  - “Warms up” the stream and rejects nearly‑black frames before starting
- Hand tracking
  - MediaPipe Hands locates landmarks; a simple heuristic counts raised fingers
- Drawing
  - Index finger coordinates are mapped to the canvas; lines are drawn between frames
  - The live frame and canvas are blended for display

## Troubleshooting
- Black/blank window or no camera
  - System Settings → Privacy & Security → Camera → allow Terminal/VS Code
  - Close apps using the camera (Zoom/Meet/FaceTime/Photo Booth)
  - If you see an iPhone Continuity prompt, unplug/disable it, then relaunch
  - The app already tries multiple indices/backends; if it still fails, reboot or try another user account
- Import errors (cv2/mediapipe/numpy)
  - Ensure your virtual environment is active and packages are installed: `pip install -r requirements.txt`
- Performance
  - Reduce resolution by removing the 1280x720 hints or resizing frames before processing

## Customization
- Brush color/thickness: edit `brush_color` and `brush_thickness` near the top
- Save path/naming: update the save block where the PNG is written
- Gesture logic: tune `count_fingers(...)` thresholds/heuristics

## Notes (macOS)
- AVFoundation is preferred; falls back to default if unavailable
- If multiple virtual cameras are present, the app skips ones that only give black frames

---
If you hit issues not covered here, share the console output and a short description of your setup (macOS version, Python version), and we can iterate.
