import cv2
import numpy as np
import mediapipe as mp
import datetime

# --- Mediapipe Hand Tracking Setup ---
# Initialize the Mediapipe Hands solution for hand detection.
mp_hands = mp.solutions.hands
# Configure the Hands model: detect only one hand with a minimum confidence of 0.7.
hands = mp_hands.Hands(max_num_hands=1, min_detection_confidence=0.7)
# Initialize the drawing utility to draw landmarks on the frame.
mp_draw = mp.solutions.drawing_utils

def _warmup_and_check(cap, attempts: int = 10):
    """
    Reads a few frames from the camera to allow it to initialize properly.
    This helps avoid issues with black or corrupted frames on startup.
    Returns the first valid frame found.
    """
    ok_frame = None
    for _ in range(attempts):
        ret, f = cap.read()
        if not ret or f is None:
            continue
        # A valid frame should have some brightness; a mean > 2.0 filters out mostly black frames.
        if f.mean() > 2.0:
            ok_frame = f
            break
    return ok_frame

def _open_camera_auto(max_indices: int = 5):
    """
    Tries to open a camera by iterating through different device indices and OpenCV backends.
    This is useful for systems with multiple cameras (e.g., built-in, virtual, external).
    Returns the camera capture object, the first valid frame, backend name, and index if successful.
    """
    candidates = []
    backends = []
    # On macOS, AVFOUNDATION is the modern backend. We also try the default.
    if hasattr(cv2, 'CAP_AVFOUNDATION'):
        backends.append((cv2.CAP_AVFOUNDATION, 'AVFOUNDATION'))
    backends.append((cv2.CAP_ANY, 'DEFAULT'))

    # Create a list of all possible camera index and backend combinations to try.
    for be, be_name in backends:
        for idx in range(max_indices + 1):
            candidates.append((be, be_name, idx))

    # Attempt to open each candidate until a working one is found.
    for be, be_name, idx in candidates:
        cap = cv2.VideoCapture(idx, be)
        if not cap.isOpened():
            cap.release()
            continue
        # Set a common resolution to ensure consistency.
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
        # Warm up the camera and check for a valid frame.
        frame = _warmup_and_check(cap)
        if frame is not None:
            print(f"Camera ready: index={idx}, backend={be_name}, shape={frame.shape}")
            return cap, frame, be_name, idx
        cap.release()

    # Return None if no working camera was found.
    return None, None, None, None

# --- Camera Initialization ---
# Attempt to automatically find and open a working camera.
cap, frame, _backend_name, _cam_index = _open_camera_auto()
if cap is None:
    # If no camera is found, print an error message and exit.
    print("ERROR: No working camera found.")
    print("Troubleshooting:")
    print("- On macOS, grant Camera access to your terminal/IDE in System Settings.")
    print("- Close other applications that might be using the camera (e.g., Zoom, FaceTime).")
    print("- If an iPhone Continuity Camera prompt appears, try disabling it or using another index.")
    cv2.destroyAllWindows()
    exit(2)

# --- Canvas and Brush Setup ---
# Create a black canvas with the same dimensions as the camera frame.
canvas = np.zeros_like(frame)

# Define default settings for the drawing brush.
brush_color = (255, 0, 0)  # Default color is Blue (BGR format).
brush_thickness = 5
eraser_mode = False

# Store the previous coordinates to draw a continuous line.
prev_x, prev_y = 0, 0

def count_fingers(hand_landmarks, width, height):
    """
    Counts the number of extended fingers based on landmark positions.
    Returns a list of booleans (1 for up, 0 for down) for [thumb, index, middle, ring, pinky].
    """
    # Landmark IDs for the tips of the fingers.
    tips = [4, 8, 12, 16, 20]
    fingers = []

    # Thumb: Check if the thumb tip is to the left (for a right hand) of the landmark below it.
    # This logic assumes a horizontally flipped image of a right hand.
    if hand_landmarks.landmark[tips[0]].x < hand_landmarks.landmark[tips[0] - 1].x:
        fingers.append(1)
    else:
        fingers.append(0)

    # Other four fingers: Check if the finger tip is above the joint landmark two points below it.
    for i in range(1, 5):
        if hand_landmarks.landmark[tips[i]].y < hand_landmarks.landmark[tips[i] - 2].y:
            fingers.append(1)
        else:
            fingers.append(0)

    return fingers

# --- Instructions ---
print("Gesture Controls:")
print("  One finger (Index) : Draw on the canvas.")
print("  Two fingers (Peace)  : Activate the eraser.")
print("  Five fingers (Open)  : Clear the entire canvas.")
print("  Fist (No fingers)    : Pause drawing/erasing.")
print("\nKeyboard Controls:")
print("  's' : Save the current drawing to a file.")
print("  'q' : Quit the application.")

# --- Main Application Loop ---
while True:
    # Read a frame from the camera.
    ret, frame = cap.read()
    if not ret:
        print("Error: Failed to grab a frame.")
        break

    # Flip the frame horizontally for a mirror-like effect.
    frame = cv2.flip(frame, 1)
    # Convert the frame from BGR to RGB for Mediapipe processing.
    rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    # Process the frame to detect hands.
    result = hands.process(rgb)

    # If a hand is detected, process its landmarks.
    if result.multi_hand_landmarks:
        for hand_landmarks in result.multi_hand_landmarks:
            h, w, _ = frame.shape

            # Determine the state of each finger (up or down).
            finger_states = count_fingers(hand_landmarks, w, h)
            total_fingers = finger_states.count(1)

            # --- Gesture-based Actions ---

            # 1. Draw Mode: One finger (index) is up.
            if total_fingers == 1 and finger_states[1] == 1:
                eraser_mode = False # Ensure eraser is off
                # Get the coordinates of the index finger tip.
                x = int(hand_landmarks.landmark[8].x * w)
                y = int(hand_landmarks.landmark[8].y * h)
                # Draw a circle on the live frame to indicate the cursor position.
                cv2.circle(frame, (x, y), 10, (0, 255, 0), -1)

                # If this is the first point in a stroke, just store it.
                if prev_x == 0 and prev_y == 0:
                    prev_x, prev_y = x, y
                else:
                    # Draw a line from the previous point to the current point on the canvas.
                    cv2.line(canvas, (prev_x, prev_y), (x, y), brush_color, brush_thickness)
                    # Update the previous point to the current one.
                    prev_x, prev_y = x, y

            # 2. Eraser Mode: Two fingers (index and middle) are up.
            elif total_fingers == 2 and finger_states[1] == 1 and finger_states[2] == 1:
                # Get the coordinates of the index finger tip for the eraser cursor.
                x = int(hand_landmarks.landmark[8].x * w)
                y = int(hand_landmarks.landmark[8].y * h)
                # Draw a larger circle to represent the eraser.
                cv2.circle(frame, (x, y), 20, (0, 0, 255), -1)

                # If this is the first point, store it.
                if prev_x == 0 and prev_y == 0:
                    prev_x, prev_y = x, y
                else:
                    # Draw a black line on the canvas to "erase".
                    cv2.line(canvas, (prev_x, prev_y), (x, y), (0, 0, 0), brush_thickness + 20)
                    prev_x, prev_y = x, y

            # 3. Clear Canvas: Five fingers are up.
            elif total_fingers == 5:
                canvas = np.zeros_like(frame)
                cv2.putText(frame, "Canvas Cleared", (10, 40),
                            cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)
                # Reset previous coordinates.
                prev_x, prev_y = 0, 0

            # 4. Pause Mode: Fist (zero fingers up).
            elif total_fingers == 0:
                # Reset previous coordinates to stop drawing a continuous line.
                prev_x, prev_y = 0, 0
                cv2.putText(frame, "Paused", (10, 40),
                            cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 0), 2)

            # Any other gesture also pauses drawing.
            else:
                prev_x, prev_y = 0, 0

    # Combine the drawing canvas with the live camera frame.
    combined = cv2.add(frame, canvas)

    # --- Display Windows ---
    cv2.imshow("Air Canvas - Live", combined)
    cv2.imshow("Drawing Only", canvas)

    # --- Keyboard Input Handling ---
    key = cv2.waitKey(1) & 0xFF
    # Quit the application if 'q' is pressed.
    if key == ord("q"):
        break
    # Save the canvas to a PNG file if 's' is pressed.
    elif key == ord("s"):
        filename = f"drawing_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
        cv2.imwrite(filename, canvas)
        print(f"Drawing saved as {filename}")

# --- Cleanup ---
# Release the camera resource.
cap.release()
# Close all OpenCV windows.
cv2.destroyAllWindows()
# Add a small delay to ensure windows are closed properly on all systems.
cv2.waitKey(1)
