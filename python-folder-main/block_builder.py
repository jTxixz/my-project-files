import cv2  # Imports OpenCV, used for webcam input, drawing shapes, text, and showing the app window.
import os  # Imports operating-system tools, used here to set an environment variable.
import tempfile  # Imports temporary-folder tools, used to find a safe folder for config files.
import random  # Imports random number tools, used for particle directions, speeds, and sizes.
import json  # Imports JSON tools, used to save and load the canvas as a .json file.
from collections import deque  # Imports deque, a fixed-length list used to remember recent wrist positions.

os.environ.setdefault("MPLCONFIGDIR", tempfile.gettempdir())  # Tells libraries to store Matplotlib config in a temp folder if no folder is already set.

import mediapipe as mp  # Imports MediaPipe, the library that detects hands and landmarks.
import numpy as np  # Imports NumPy, used for arrays such as the triangle pointer in the color palette.
import math  # Imports math functions, used for distance, sine, cosine, and pi.
import ssl  # Imports SSL tools, used for secure model downloads.
import urllib.request  # Imports URL download tools, used to download the hand model if missing.
from urllib.error import URLError  # Imports the network error type so download failures can be handled.
from pathlib import Path  # Imports Path, a cleaner way to build file paths.
from mediapipe.tasks import python  # Imports MediaPipe task helpers used to configure the model.
from mediapipe.tasks.python import vision  # Imports MediaPipe vision tools, including the hand landmarker.

HAND_CONNECTIONS = [  # Starts a list of landmark pairs that form the hand skeleton lines.
    (0, 1), (1, 2), (2, 3), (3, 4),  # Connects the wrist through the thumb landmarks.
    (0, 5), (5, 6), (6, 7), (7, 8),  # Connects the wrist through the index finger landmarks.
    (5, 9), (9, 10), (10, 11), (11, 12),  # Connects from the palm to the middle finger landmarks.
    (9, 13), (13, 14), (14, 15), (15, 16),  # Connects from the palm to the ring finger landmarks.
    (13, 17), (17, 18), (18, 19), (19, 20),  # Connects from the palm to the pinky finger landmarks.
    (0, 17)  # Connects the wrist to the pinky side of the palm.
]  # Ends the hand skeleton connection list.

THUMB_TIP     = 4  # Landmark ID for the thumb tip.
INDEX_TIP     = 8  # Landmark ID for the index fingertip.
INDEX_PIP     = 6  # Landmark ID for the middle joint of the index finger.
MIDDLE_TIP    = 12  # Landmark ID for the middle fingertip.
MIDDLE_PIP    = 10  # Landmark ID for the middle joint of the middle finger.
RING_TIP      = 16  # Landmark ID for the ring fingertip.
RING_PIP      = 14  # Landmark ID for the middle joint of the ring finger.
PINKY_TIP     = 20  # Landmark ID for the pinky fingertip.
PINKY_PIP     = 18  # Landmark ID for the middle joint of the pinky finger.
WRIST         = 0  # Landmark ID for the wrist.

BLOCK_SIZE      = 40  # Sets each drawing block to 40 pixels wide and tall.
GRID_COLS       = 16  # Sets the default number of grid columns.
GRID_ROWS       = 12  # Sets the default number of grid rows.
PINCH_THRESHOLD = 0.06  # Sets how close thumb and index finger must be to count as a pinch.
UI_COLOR        = (255, 255, 255)  # Sets the main UI color to white in BGR format.

MODEL_URL  = ("https://storage.googleapis.com/mediapipe-models/"  # Starts the URL for the MediaPipe hand model.
            "hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task")  # Finishes the model download URL.
MODEL_PATH = Path(__file__).with_name("hand_landmarker.task")  # Stores the model file beside this Python file.
SAVE_PATH = Path(__file__).with_name("canvas.json")  # Stores the save file beside this Python file.

# Wave-to-erase (right hand swipes right)
WAVE_HISTORY    = 18  # Stores up to 18 recent wrist positions for swipe detection.
WAVE_SWIPE_DIST = 0.30  # Requires the wrist to move at least 0.30 normalized units to count as a swipe.

# Rainbow colour palette (BGR)
COLORS = [  # Starts the list of available drawing colors in OpenCV BGR order.
    (0,   0,   255),   # Red color.
    (0,   120, 255),   # Orange color.
    (0,   255, 255),   # Yellow color.
    (0,   255, 0  ),   # Green color.
    (255, 255, 0  ),   # Cyan color.
    (255, 0,   0  ),   # Blue color.
    (200, 0,   150),   # Indigo color.
    (255, 0,   200),   # Violet color.
    (255, 255, 255),   # White color.
    (80,  80,  80 ),   # Gray color.
]  # Ends the color list.
COLOR_NAMES = [  # Starts the list of display names that match the COLORS list.
    "Red", "Orange", "Yellow", "Green",  # Names for the first four colors.
    "Cyan", "Blue", "Indigo", "Violet", "White", "Gray",  # Names for the remaining colors.
]  # Ends the color-name list.


# ---------------------------------------------------------------------------
class HandLandmark:  # Defines a small class to store one hand landmark point.
    def __init__(self, x, y, z=0):  # Runs when a new HandLandmark is created.
        self.x = x  # Stores the horizontal position of the landmark.
        self.y = y  # Stores the vertical position of the landmark.
        self.z = z  # Stores the depth position of the landmark.


# ---------------------------------------------------------------------------
class BlockBuilder:  # Defines the main app class that handles drawing, gestures, UI, and hand detection.
    def __init__(self):  # Runs once when the BlockBuilder object is created.
        self.blocks          = {}          # Stores placed blocks as (column, row) -> BGR color.
        self.strokes         = []          # Stores finished strokes so undo can remove them.
        self.current_stroke  = []          # Stores blocks placed during the stroke currently being drawn.
        self.current_color_idx = 0  # Starts with the first color in the COLORS list.
        self.color_cooldown  = 0  # Keeps a color cooldown value, although it is not currently used.
        self.mirror_mode     = False  # Starts mirror drawing turned off.
        self.wave_flash      = 0  # Starts the clear-screen flash animation turned off.
        self.frame_num       = 0  # Counts how many camera frames have been processed.
        self.particles       = []  # Stores active particle effects.
        self.prev_positions  = {}          # Stores each drawing hand's previous grid position.
        self._right_wrist_hist = deque(maxlen=WAVE_HISTORY)  # Remembers recent right-wrist x positions for swipe detection.

        model_path = self.ensure_model()  # Finds or downloads the MediaPipe hand model file.
        options = vision.HandLandmarkerOptions(  # Starts creating settings for the hand landmark detector.
            base_options=python.BaseOptions(  # Starts the basic model settings.
                model_asset_path=str(model_path),  # Gives MediaPipe the path to the hand model file.
                delegate=python.BaseOptions.Delegate.CPU,  # Runs the model on the CPU.
            ),  # Ends the basic model settings.
            running_mode=vision.RunningMode.IMAGE,  # Processes each webcam frame like a separate image.
            num_hands=2,  # Allows detection of up to two hands.
            min_hand_detection_confidence=0.7,  # Requires 70 percent confidence to detect a hand.
            min_tracking_confidence=0.5,  # Requires 50 percent confidence to track landmarks.
        )  # Ends the hand detector settings.
        self.detector = vision.HandLandmarker.create_from_options(options)  # Creates the actual hand detector.
        print(f"Using MediaPipe hand detection model: {model_path}")  # Prints which model file is being used.

    # ------------------------------------------------------------------
    # Model download helpers
    # ------------------------------------------------------------------
    def ensure_model(self):  # Checks whether the hand model file exists, and downloads it if needed.
        if MODEL_PATH.exists():  # Checks if the model file is already saved locally.
            return MODEL_PATH  # Uses the existing model file.
        print("Downloading MediaPipe hand model…")  # Tells the user the model is being downloaded.
        try:  # Starts the normal download attempt.
            urllib.request.urlretrieve(MODEL_URL, MODEL_PATH)  # Downloads the model from Google and saves it locally.
        except URLError as exc:  # Handles URL or network related download errors.
            if not self._download_with_certifi():  # Tries a backup download method with certifi certificates.
                reason = getattr(exc, "reason", exc)  # Gets the detailed error reason if it exists.
                detail = (  # Starts building a helpful error message.
                    "because Python could not verify the HTTPS certificate.\n"  # Explains certificate problems.
                    "  /Applications/Python\\ 3.14/Install\\ Certificates.command"  # Suggests the macOS certificate fix command.
                    if isinstance(reason, ssl.SSLCertVerificationError)  # Uses this message only for SSL certificate errors.
                    else f"because of a network error: {reason}"  # Uses this message for other network errors.
                )  # Ends the detail message.
                raise RuntimeError(  # Raises a clear error if both download methods failed.
                    f"Could not download {MODEL_PATH.name} {detail}\n"  # Explains which file could not download and why.
                    f"Or get it from {MODEL_URL}"  # Shows the direct URL so the model can be downloaded manually.
                ) from exc  # Keeps the original error attached for debugging.
        except Exception as exc:  # Handles any other unexpected download error.
            raise RuntimeError(  # Raises a simpler error for unexpected failures.
                f"Could not download {MODEL_PATH.name}. "  # Says the model file could not be downloaded.
                f"Get it from {MODEL_URL}"  # Shows the manual download URL.
            ) from exc  # Keeps the original exception attached.
        return MODEL_PATH  # Returns the path to the model file after it exists.

    def _download_with_certifi(self):  # Backup download method using certifi's trusted certificates.
        try:  # Starts the backup download attempt.
            import certifi  # Imports certifi, which provides a trusted certificate bundle.
            ctx = ssl.create_default_context(cafile=certifi.where())  # Creates an SSL context using certifi certificates.
            with urllib.request.urlopen(MODEL_URL, context=ctx) as r:  # Opens the model URL securely.
                MODEL_PATH.write_bytes(r.read())  # Reads the downloaded data and writes it to the model file.
            return True  # Reports that the backup download worked.
        except Exception:  # Catches any backup download failure.
            return False  # Reports that the backup download did not work.

    # ------------------------------------------------------------------
    # Colour helpers
    # ------------------------------------------------------------------
    def get_color(self):  # Gets the currently selected BGR color.
        return COLORS[self.current_color_idx]  # Returns the color at the current color index.

    def get_color_name(self):  # Gets the name of the currently selected color.
        return COLOR_NAMES[self.current_color_idx]  # Returns the color name at the current color index.

    def cycle_color(self, direction=1):  # Moves through the color palette.
        self.current_color_idx = (self.current_color_idx + direction) % len(COLORS)  # Updates the color index and wraps around at the end.

    # ------------------------------------------------------------------
    # Canvas operations
    # ------------------------------------------------------------------
    def clear_all(self):  # Clears the entire canvas and drawing history.
        self.blocks.clear()  # Removes every block from the canvas.
        self.strokes.clear()  # Removes all saved strokes.
        self.current_stroke.clear()  # Clears the stroke currently being drawn.
        self.prev_positions.clear()  # Clears previous hand positions so drawing starts fresh.

    def undo_last_stroke(self):  # Removes the most recent completed stroke.
        if self.strokes:  # Checks that there is at least one stroke to undo.
            last = self.strokes.pop()  # Removes and returns the newest stroke.
            for (c, r, _) in last["cells"]:  # Loops through every cell in that stroke.
                self.blocks.pop((c, r), None)  # Removes that block if it still exists.

    def save_canvas(self, filename=SAVE_PATH):  # Saves the current canvas blocks into a JSON file.
        data = []  # Creates an empty list that will hold all saved blocks.
        for (col, row), color in self.blocks.items():  # Loops through every block position and color on the canvas.
            data.append({  # Adds one block record to the save data.
                "col": col,  # Saves the block column number.
                "row": row,  # Saves the block row number.
                "color": list(color),  # Converts the BGR color tuple into a JSON-friendly list.
            })  # Ends this saved block record.
        with open(filename, "w", encoding="utf-8") as f:  # Opens the save file in write mode.
            json.dump(data, f, indent=2)  # Writes the block data into the file as nicely formatted JSON.
        print(f"Canvas saved to {filename}")  # Prints where the canvas was saved.

    def load_canvas(self, filename=SAVE_PATH):  # Loads canvas blocks from a JSON file.
        try:  # Starts a safe load attempt so missing or bad files do not crash the app.
            with open(filename, "r", encoding="utf-8") as f:  # Opens the save file in read mode.
                data = json.load(f)  # Reads the JSON data from the file.
            self.blocks.clear()  # Clears the current canvas before loading saved blocks.
            self.strokes.clear()  # Clears undo history because loaded blocks are now the starting canvas.
            self.current_stroke.clear()  # Clears any unfinished stroke before loading.
            self.prev_positions.clear()  # Clears active hand positions so drawing resumes cleanly.
            for item in data:  # Loops through every saved block record.
                col = int(item["col"])  # Reads the saved column and converts it to an integer.
                row = int(item["row"])  # Reads the saved row and converts it to an integer.
                color = tuple(item["color"])  # Converts the saved color list back into a tuple.
                self.blocks[(col, row)] = color  # Restores the block onto the canvas.
            print(f"Canvas loaded from {filename}")  # Prints where the canvas was loaded from.
        except FileNotFoundError:  # Runs if the save file does not exist yet.
            print(f"No save file found at {filename}")  # Tells the user there is nothing to load.
        except (KeyError, TypeError, ValueError, json.JSONDecodeError) as exc:  # Runs if the JSON file is broken or has the wrong shape.
            print(f"Could not load canvas: {exc}")  # Prints the load error without closing the app.

    def place_block(self, col, row):  # Places one block at a grid column and row.
        color = self.get_color()  # Gets the currently selected drawing color.
        self.blocks[(col, row)] = color  # Saves the block color at this grid position.
        self.current_stroke.append((col, row, color))  # Adds this block to the active stroke for undo.
        if self.mirror_mode:  # Checks whether mirror mode is turned on.
            mc = (GRID_COLS - 1) - col  # Calculates the mirrored column on the opposite side of the grid.
            self.blocks[(mc, row)] = color  # Places the mirrored block.
            self.current_stroke.append((mc, row, color))  # Adds the mirrored block to the active stroke too.

    def place_line_of_blocks(self, c1, r1, c2, r2):  # Places a solid line of blocks between two grid cells.
        """Bresenham line between two grid cells so dragging leaves no gaps."""  # Explains the line algorithm purpose.
        dx, dy = abs(c2 - c1), abs(r2 - r1)  # Calculates horizontal and vertical distance between the two cells.
        sx = 1 if c2 > c1 else -1  # Chooses whether columns move right or left.
        sy = 1 if r2 > r1 else -1  # Chooses whether rows move down or up.
        err = dx - dy  # Starts Bresenham's error value.
        c, r = c1, r1  # Starts drawing at the first cell.
        while True:  # Loops until the line reaches the ending cell.
            self.place_block(c, r)  # Places a block at the current line cell.
            if c == c2 and r == r2:  # Checks whether the line has reached the end cell.
                break  # Stops the loop when the end cell is reached.
            e2 = 2 * err  # Doubles the error value for Bresenham comparisons.
            if e2 > -dy:  # Checks if the line should step in the column direction.
                err -= dy  # Adjusts the error after stepping horizontally.
                c += sx  # Moves one column toward the ending cell.
            if e2 < dx:  # Checks if the line should step in the row direction.
                err += dx  # Adjusts the error after stepping vertically.
                r += sy  # Moves one row toward the ending cell.

    def commit_stroke(self):  # Saves the current stroke as a completed stroke.
        if self.current_stroke:  # Checks whether the active stroke has any blocks.
            self.strokes.append({"cells": list(self.current_stroke)})  # Copies the active stroke into the undo history.
            self.current_stroke.clear()  # Clears active stroke data for the next drawing action.

    # ------------------------------------------------------------------
    # Particles
    # ------------------------------------------------------------------
    def spawn_particles(self, px, py, frame_w, frame_h):  # Creates a burst of particles at a pinch position.
        cx, cy = int(px * frame_w), int(py * frame_h)  # Converts normalized pinch coordinates into pixel coordinates.
        color = self.get_color()  # Uses the current drawing color for the particles.
        for _ in range(14):  # Creates 14 particles.
            angle = random.uniform(0, 2 * math.pi)  # Chooses a random direction in radians.
            speed = random.uniform(2.5, 7.0)  # Chooses a random particle speed.
            self.particles.append({  # Adds one particle dictionary to the particle list.
                "x": cx, "y": cy,  # Stores the particle starting position.
                "vx": math.cos(angle) * speed,  # Stores horizontal velocity.
                "vy": math.sin(angle) * speed,  # Stores vertical velocity.
                "life": random.randint(10, 22),  # Stores how many frames the particle will live.
                "color": color,  # Stores the particle color.
                "radius": random.randint(3, 6),  # Stores the particle size.
            })  # Ends the particle dictionary.

    def update_particles(self, frame):  # Updates and draws all active particles.
        alive = []  # Stores particles that should remain alive after this frame.
        for p in self.particles:  # Loops through every active particle.
            p["x"]  += p["vx"]  # Moves the particle horizontally.
            p["y"]  += p["vy"]  # Moves the particle vertically.
            p["vy"] += 0.35          # Adds gravity by increasing downward velocity.
            p["life"] -= 1  # Reduces the particle's remaining life.
            alpha = p["life"] / 22.0  # Calculates fade strength from remaining life.
            c = tuple(int(ch * alpha) for ch in p["color"])  # Darkens the particle color as it fades.
            cv2.circle(frame, (int(p["x"]), int(p["y"])), p["radius"], c, -1)  # Draws the particle as a filled circle.
            if p["life"] > 0:  # Checks if the particle still has life remaining.
                alive.append(p)  # Keeps the particle for the next frame.
        self.particles = alive  # Replaces the particle list with only still-alive particles.

    # ------------------------------------------------------------------
    # Wave / swipe detection
    # ------------------------------------------------------------------
    def update_right_wrist(self, x):  # Saves the current right-wrist horizontal position.
        self._right_wrist_hist.append(x)  # Adds the wrist x value to the recent-position history.

    def detect_right_swipe(self):  # Detects whether the right hand swiped to the right.
        xs = list(self._right_wrist_hist)  # Converts wrist history to a normal list for checking values.
        if len(xs) < 3:  # Requires at least three positions before detecting a swipe.
            return False  # Says no swipe if there is not enough history yet.
        return (xs[-1] - min(xs)) >= WAVE_SWIPE_DIST and xs[-1] > xs[0]  # Returns True if the wrist moved far enough right.

    # ------------------------------------------------------------------
    # Gesture: index finger pointing (only index extended)
    # ------------------------------------------------------------------
    def detect_index_pointing(self, landmarks):  # Checks whether only the index finger is pointing.
        """  # Starts the function docstring.
        Returns True when only the index finger is extended upward.
        Logic: index tip Y < index PIP Y (finger up),
            middle/ring/pinky tip Y > their PIP Y (fingers curled).
        Y increases downward, so smaller Y = higher on screen.
        """  # Ends the function docstring.
        if len(landmarks) < 21:  # Checks that all 21 hand landmarks are available.
            return False  # Returns False if the hand data is incomplete.
        index_up  = landmarks[INDEX_TIP].y  < landmarks[INDEX_PIP].y  - 0.02  # True when the index fingertip is above its middle joint.
        middle_dn = landmarks[MIDDLE_TIP].y > landmarks[MIDDLE_PIP].y - 0.01  # True when the middle finger is curled down.
        ring_dn   = landmarks[RING_TIP].y   > landmarks[RING_PIP].y   - 0.01  # True when the ring finger is curled down.
        pinky_dn  = landmarks[PINKY_TIP].y  > landmarks[PINKY_PIP].y  - 0.01  # True when the pinky finger is curled down.
        return index_up and middle_dn and ring_dn and pinky_dn  # Returns True only if index is up and the other fingers are down.

    # ------------------------------------------------------------------
    # Hand detection & drawing
    # ------------------------------------------------------------------
    def detect_hands(self, frame):  # Runs hand detection on one video frame.
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)  # Converts OpenCV's BGR image into RGB for MediaPipe.
        return self.detector.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb))  # Wraps the frame as a MediaPipe image and detects hands.

    def draw_hand(self, frame, hand_landmarks):  # Draws the detected hand skeleton on the frame.
        h, w = frame.shape[:2]  # Gets frame height and width for converting normalized coordinates to pixels.
        for s, e in HAND_CONNECTIONS:  # Loops through each pair of landmarks that should be connected.
            if s < len(hand_landmarks) and e < len(hand_landmarks):  # Makes sure both landmark indexes exist.
                p1 = (int(hand_landmarks[s].x * w), int(hand_landmarks[s].y * h))  # Converts the start landmark to pixel coordinates.
                p2 = (int(hand_landmarks[e].x * w), int(hand_landmarks[e].y * h))  # Converts the end landmark to pixel coordinates.
                cv2.line(frame, p1, p2, (50, 255, 50), 2)  # Draws a green line between the two landmarks.
        for lm in hand_landmarks:  # Loops through each landmark point.
            cv2.circle(frame, (int(lm.x * w), int(lm.y * h)), 3, (100, 255, 100), -1)  # Draws a small green dot at the landmark.

    def get_pinch_point(self, hand_landmarks):  # Finds the center point and distance between thumb tip and index tip.
        if len(hand_landmarks) < max(THUMB_TIP, INDEX_TIP) + 1:  # Checks whether the needed thumb and index landmarks exist.
            return 0.5, 0.5, 1.0  # Returns screen center and a large distance when pinch data is missing.
        t = hand_landmarks[THUMB_TIP]  # Gets the thumb tip landmark.
        i = hand_landmarks[INDEX_TIP]  # Gets the index tip landmark.
        dist = math.hypot(t.x - i.x, t.y - i.y)  # Calculates the distance between thumb and index tips.
        return (t.x + i.x) / 2, (t.y + i.y) / 2, dist  # Returns midpoint x, midpoint y, and pinch distance.

    def screen_to_grid(self, x, y, fw, fh):  # Converts a normalized screen position into a grid cell.
        return int(x * fw) // BLOCK_SIZE, int(y * fh) // BLOCK_SIZE  # Converts normalized coordinates to pixels, then to grid column and row.

    # ------------------------------------------------------------------
    # UI: colour palette strip
    # ------------------------------------------------------------------
    def draw_palette(self, frame, fw, fh):  # Draws the color palette at the bottom of the window.
        sw, gap = 36, 4  # Sets each swatch size and the gap between swatches.
        total_w = len(COLORS) * (sw + gap) - gap  # Calculates the total width of the whole palette.
        sx0 = (fw - total_w) // 2  # Centers the palette horizontally.
        y   = fh - sw - 8  # Places the palette near the bottom of the frame.
        for i, color in enumerate(COLORS):  # Loops through every color and its index.
            x = sx0 + i * (sw + gap)  # Calculates this swatch's x-position.
            cv2.rectangle(frame, (x, y), (x + sw, y + sw), color, -1)  # Draws the filled color square.
            if i == self.current_color_idx:  # Checks if this swatch is the selected color.
                cv2.rectangle(frame, (x - 3, y - 3), (x + sw + 3, y + sw + 3), (255, 255, 255), 2)  # Draws a white border around the selected color.
                pts = np.array([  # Starts an array of triangle points for the selected-color marker.
                    [x + sw // 2, y - 6],  # Sets the bottom point of the triangle.
                    [x + sw // 2 - 6, y - 14],  # Sets the upper-left point of the triangle.
                    [x + sw // 2 + 6, y - 14],  # Sets the upper-right point of the triangle.
                ], np.int32)  # Stores the triangle points as 32-bit integers for OpenCV.
                cv2.fillPoly(frame, [pts], (255, 255, 255))  # Draws the filled white triangle marker.
            else:  # Runs for colors that are not selected.
                cv2.rectangle(frame, (x, y), (x + sw, y + sw), (60, 60, 60), 1)  # Draws a thin gray border around unselected colors.

    def close(self):  # Cleans up resources used by the builder.
        self.detector.close()  # Closes the MediaPipe hand detector.


# ---------------------------------------------------------------------------
def main():
    builder = BlockBuilder()  # Creates the main drawing object that stores blocks, strokes, colors, and hand detection tools.
    cap = cv2.VideoCapture(0)  # Opens the default webcam; 0 means the first camera on the computer.

    if not cap.isOpened():  # Checks whether the webcam opened successfully.
        print("Error: Could not open camera")  # Prints an error message if the camera cannot be used.
        return  # Stops the program early because the app needs a camera.

    print("=" * 56)  # Prints a divider line in the terminal.
    print("  HAND BLOCK BUILDER  –  Creative Edition")  # Prints the app title in the terminal.
    print("=" * 56)  # Prints another divider line.
    print("  Both hands pinch + drag  = Draw")  # Explains that pinching and moving draws blocks.
    print("  C key                    = Cycle colour")  # Explains that C changes the current color.
    print("  Right hand swipe RIGHT   = Clear canvas")  # Explains that a right-hand swipe clears the drawing.
    print("  M key                    = Toggle Mirror mode")  # Explains that M turns mirror mode on or off.
    print("  Z key                    = Undo last stroke")  # Explains that Z removes the most recent stroke.
    print("  S key                    = Save canvas")  # Explains that S saves the drawing to a JSON file.
    print("  L key                    = Load canvas")  # Explains that L loads the drawing from a JSON file.
    print("  Space                    = Clear all")  # Explains that Space clears the whole canvas.
    print("  Q / Esc                  = Quit")  # Explains that Q or Esc closes the app.
    print("=" * 56)  # Prints the final divider line.

    was_pinching_any = False  # Keeps an old pinch-state flag; this variable is not currently used later.

    while cap.isOpened():  # Keeps the app running while the camera is still open.
        ret, frame = cap.read()  # Reads one frame from the webcam; ret says whether the read worked.
        if not ret:  # Checks if the camera failed to give a frame.
            break  # Leaves the loop if no frame was received.

        frame    = cv2.flip(frame, 1)  # Mirrors the camera image so movement feels natural like a mirror.
        fh, fw   = frame.shape[:2]  # Gets the frame height and width.
        builder.frame_num += 1  # Counts this new frame, useful for timing and animations.

        any_pinched    = False  # Tracks whether any hand is pinching during this frame.
        right_pinched  = False  # Tracks whether the right hand is pinching, so swipe erase does not trigger while drawing.
        active_hand_ids = set()  # Stores the IDs of hands detected in this frame.
        display_hands  = []  # Stores hand landmarks so they can be drawn later.
        pinch_feedback = []  # Stores pinch positions and distances for drawing feedback circles.

        detection_result = builder.detect_hands(frame)  # Runs MediaPipe hand detection on the current camera frame.

        if detection_result.hand_landmarks:  # Continues only if at least one hand was detected.
            for hand_idx, hand_landmarks in enumerate(detection_result.hand_landmarks):  # Loops through every detected hand.
                landmarks = [HandLandmark(lm.x, lm.y, lm.z) for lm in hand_landmarks]  # Converts MediaPipe landmarks into the app's small HandLandmark class.
                display_hands.append(landmarks)  # Saves this hand so the skeleton can be drawn on the display.
                active_hand_ids.add(hand_idx)  # Marks this hand as still visible in the current frame.

                hand_label = (  # Starts choosing whether MediaPipe thinks this hand is Left or Right.
                    detection_result.handedness[hand_idx][0].category_name  # Gets the detected hand label, such as "Right".
                    if hand_idx < len(detection_result.handedness)  # Makes sure the handedness list has an entry for this hand.
                    and detection_result.handedness[hand_idx]  # Makes sure the handedness entry is not empty.
                    else ""  # Uses an empty label if MediaPipe did not provide one.
                )  # Finishes the hand label expression.

                # Track right wrist for swipe-erase
                if hand_label == "Right":  # Checks if this detected hand is the right hand.
                    builder.update_right_wrist(landmarks[WRIST].x)  # Saves the right wrist x-position to detect a swipe later.

                px, py, dist = builder.get_pinch_point(landmarks)  # Gets the pinch midpoint and distance between thumb and index finger.
                pinch_feedback.append((px, py, dist))  # Stores pinch data so the app can draw the pinch indicator.

                if dist < PINCH_THRESHOLD:  # Checks if thumb and index finger are close enough to count as drawing.
                    any_pinched = True  # Records that at least one hand is pinching.
                    if hand_label == "Right":  # Checks if the pinching hand is the right hand.
                        right_pinched = True  # Blocks swipe erase while the right hand is being used to draw.
                    col, row = builder.screen_to_grid(px, py, fw, fh)  # Converts the pinch screen position into a block grid position.
                    prev = builder.prev_positions.get(hand_idx)  # Gets this hand's previous grid position, if it was drawing before.
                    if prev is None:  # Checks if this is the first block of a new stroke.
                        builder.place_block(col, row)  # Places one block at the current grid cell.
                        builder.spawn_particles(px, py, fw, fh)  # Creates small particle effects at the pinch point.
                    else:  # Runs when the hand was already drawing in the previous frame.
                        builder.place_line_of_blocks(prev[0], prev[1], col, row)  # Fills blocks between old and new positions so there are no gaps.
                    builder.prev_positions[hand_idx] = (col, row)  # Saves the current grid position for the next frame.
                else:  # Runs when the hand is not pinching.
                    # Hand released — commit stroke if it was drawing
                    if hand_idx in builder.prev_positions:  # Checks whether this hand had an unfinished stroke.
                        del builder.prev_positions[hand_idx]  # Removes this hand from the active drawing positions.
                        builder.commit_stroke()  # Saves the finished stroke so undo can remove it later.

        # Clear prev positions for hands that disappeared
        gone = set(builder.prev_positions) - active_hand_ids  # Finds hands that were drawing before but are no longer detected.
        for idx in gone:  # Loops through every disappeared hand.
            del builder.prev_positions[idx]  # Removes the missing hand from active drawing positions.
            builder.commit_stroke()  # Saves the stroke that ended when the hand disappeared.

        # ── Right swipe → erase ──────────────────────────────────────────
        if not right_pinched and builder.detect_right_swipe():  # Clears only if the right hand swiped and is not currently pinching.
            builder.clear_all()  # Removes all blocks and stroke history from the canvas.
            builder._right_wrist_hist.clear()  # Clears old wrist positions so the same swipe does not trigger again.
            builder.wave_flash = 30  # Starts a 30-frame flash animation that says the canvas was cleared.

        # ── Render canvas ────────────────────────────────────────────────
        display_frame = np.zeros_like(frame)  # Creates a black image the same size as the camera frame for the drawing canvas.

        for (c, r), color in builder.blocks.items():  # Loops through every saved block and its color.
            x1, y1 = c * BLOCK_SIZE, r * BLOCK_SIZE  # Converts the block grid position into pixel coordinates.
            cv2.rectangle(display_frame, (x1, y1),  # Starts drawing a filled rectangle for this block.
                        (x1 + BLOCK_SIZE, y1 + BLOCK_SIZE), color, -1, cv2.LINE_AA)  # Finishes drawing the block with anti-aliased edges.

        # Particles
        builder.update_particles(display_frame)  # Moves, fades, and draws all active particle effects.

        # Hand skeletons
        for lms in display_hands:  # Loops through each hand saved for display.
            builder.draw_hand(display_frame, lms)  # Draws the green hand skeleton and landmark dots.

        # Pinch indicators
        for px, py, dist in pinch_feedback:  # Loops through every detected pinch point.
            ring = (0, 255, 255) if dist < PINCH_THRESHOLD else (100, 100, 255)  # Chooses yellow for drawing and pinkish color when not drawing.
            cv2.circle(display_frame, (int(px * fw), int(py * fh)), 10, ring, 2)  # Draws a circle around the pinch midpoint.
            if dist < PINCH_THRESHOLD:  # Checks if the pinch is close enough to draw.
                cv2.putText(display_frame, "DRAW",  # Starts drawing the word DRAW near the pinch point.
                            (int(px * fw) - 20, int(py * fh) - 16),  # Places the text slightly above the pinch circle.
                            cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 255, 255), 1)  # Sets the font, size, color, and thickness for the DRAW label.

        # Cursor outlines for every actively-drawing hand
        for (hi, (cc, cr)) in builder.prev_positions.items():  # Loops through each hand that is currently drawing.
            cv2.rectangle(display_frame,  # Starts drawing an outline around the current drawing cell.
                          (cc * BLOCK_SIZE, cr * BLOCK_SIZE),  # Sets the top-left corner of the outline.
                          ((cc + 1) * BLOCK_SIZE, (cr + 1) * BLOCK_SIZE),  # Sets the bottom-right corner of the outline.
                        builder.get_color(), 2)  # Uses the current color and a thickness of 2 pixels.

        # Wave flash overlay
        if builder.wave_flash > 0:  # Checks whether the clear-canvas flash animation is active.
            builder.wave_flash -= 1  # Counts the flash down by one frame.
            alpha   = builder.wave_flash / 30.0  # Converts remaining flash time into a transparency value.
            overlay = display_frame.copy()  # Copies the current display so a colored overlay can be blended on top.
            cv2.rectangle(overlay, (0, 0), (fw, fh), (0, 0, 160), -1)  # Fills the overlay with a dark red color.
            cv2.addWeighted(overlay, alpha * 0.5, display_frame, 1 - alpha * 0.5, 0, display_frame)  # Blends the red overlay with the canvas.
            cv2.putText(display_frame, "CLEARED!",  # Starts drawing the clear message.
                        (fw // 2 - 90, fh // 2),  # Places the message near the center of the screen.
                        cv2.FONT_HERSHEY_DUPLEX, 1.4, (255, 255, 255), 2)  # Sets the message font, size, color, and thickness.

        # Colour palette strip at the bottom
        builder.draw_palette(display_frame, fw, fh)  # Draws the row of color swatches at the bottom of the screen.

        # PiP camera (top-left)
        cam_h, cam_w = fh // 4, fw // 4  # Sets the small camera preview to one quarter of the main frame size.
        display_frame[0:cam_h, 0:cam_w] = cv2.resize(frame, (cam_w, cam_h))  # Resizes the live camera image and places it in the top-left corner.
        cv2.rectangle(display_frame, (0, 0), (cam_w, cam_h), UI_COLOR, 1)  # Draws a border around the small camera preview.

        frame = display_frame  # Replaces the raw camera frame with the finished display frame.

        # ── HUD text ──────────────────────────────────────────────────────
        title = "Block Builder" + ("  [MIRROR ON]" if builder.mirror_mode else "")  # Builds the title text and adds mirror status if enabled.
        cv2.putText(frame, title, (cam_w + 10, 28),  # Starts drawing the title beside the camera preview.
                    cv2.FONT_HERSHEY_SIMPLEX, 0.75, UI_COLOR, 2)  # Sets the title font, size, color, and thickness.

        # Colour dot + name
        dot_x = cam_w + 18  # Sets the x-position for the current color dot.
        cv2.circle(frame, (dot_x, 52), 8, builder.get_color(), -1)  # Draws a filled circle showing the selected color.
        cv2.circle(frame, (dot_x, 52), 8, (200, 200, 200), 1)  # Draws a light outline around the color dot.
        cv2.putText(frame, builder.get_color_name(), (dot_x + 14, 57),  # Starts drawing the selected color name.
                    cv2.FONT_HERSHEY_SIMPLEX, 0.55, builder.get_color(), 2)  # Sets the color-name font, size, color, and thickness.

        cv2.putText(frame,  # Starts drawing block and stroke counts on the HUD.
                    f"Blocks: {len(builder.blocks)}   Strokes: {len(builder.strokes)}",  # Shows how many blocks and saved strokes exist.
                    (cam_w + 10, 78), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (180, 180, 180), 1)  # Sets text position, font, color, and thickness.
        cv2.putText(frame, "C=color  M=mirror  Z=undo  S=save  L=load",  # Starts drawing the keyboard shortcut help text.
                    (cam_w + 10, 96), cv2.FONT_HERSHEY_SIMPLEX, 0.36, (120, 120, 120), 1)  # Sets shortcut text position, font, color, and thickness.
        cv2.putText(frame, "R-swipe=erase  Space=clear",  # Starts drawing the second shortcut help line.
                    (cam_w + 10, 114), cv2.FONT_HERSHEY_SIMPLEX, 0.36, (120, 120, 120), 1)  # Sets second shortcut text position, font, color, and thickness.

        cv2.imshow("Hand Block Builder", frame)  # Shows the finished frame in an OpenCV window.

        key = cv2.waitKey(1) & 0xFF  # Waits 1 millisecond for a key press and keeps only the key code.
        if key in (ord('q'), 27):  # Checks if the user pressed Q or Esc.
            break  # Leaves the camera loop and starts closing the app.
        elif key == ord(' '):  # Checks if the user pressed Space.
            builder.clear_all()  # Clears every block and stroke from the canvas.
        elif key in (ord('c'), ord('C')):  # Checks if the user pressed C or Shift+C.
            builder.cycle_color()  # Changes to the next drawing color.
        elif key in (ord('m'), ord('M')):  # Checks if the user pressed M or Shift+M.
            builder.mirror_mode = not builder.mirror_mode  # Toggles mirror mode on or off.
            print(f"Mirror mode: {'ON' if builder.mirror_mode else 'OFF'}")  # Prints the new mirror mode state in the terminal.
        elif key in (ord('z'), ord('Z')):  # Checks if the user pressed Z or Shift+Z.
            builder.undo_last_stroke()  # Removes the most recent saved stroke.
        elif key in (ord('s'), ord('S')):  # Checks if the user pressed S or Shift+S.
            builder.save_canvas()  # Saves the current drawing into canvas.json.
        elif key in (ord('l'), ord('L')):  # Checks if the user pressed L or Shift+L.
            builder.load_canvas()  # Loads the saved drawing from canvas.json.

    cap.release()  # Releases the webcam so other apps can use it again.
    builder.close()  # Closes the MediaPipe hand detector.
    cv2.destroyAllWindows()  # Closes all OpenCV windows.


if __name__ == "__main__":  # Runs this block only when the file is started directly.
    main()  # Starts the Hand Block Builder app.
