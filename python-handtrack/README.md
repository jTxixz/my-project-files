# Retrolens - Hand Tracking Filter & Portal

An interactive camera-filter app that uses hand-tracking gestures with MediaPipe and OpenCV. Create a "portal" with your fingers to apply a range of effects: Mono, Dual-Tone, Pixelate, Invert, Sepia, Blur, Thermal, Sketch, Glitch, Neon, and Galaxy.

## System Requirements

- Python 3.7 or later
- Webcam

## Installation and Setup

### 1. Clone the Repository

Clone this repository to your computer and enter its folder (replace the placeholders with your GitHub repository URL and folder name):
```bash
git clone <YOUR_GITHUB_URL>
cd <REPOSITORY_FOLDER_NAME>
```

### 2. Create a Virtual Environment (Optional but Strongly Recommended)

Use a virtual environment to prevent the dependencies from conflicting with other Python projects on your computer.
```bash
# Windows
python -m venv venv
venv\Scripts\activate

# macOS / Linux
python3 -m venv venv
source venv/bin/activate
```

### 3. Install Dependencies

Install the required Python libraries:
```bash
pip install -r requirements.txt
```

Alternatively, install them individually:
```bash
pip install opencv-python mediapipe numpy
```

### 4. Ensure the MediaPipe Models Are Available

The app requires two MediaPipe model files, which should already be included in this repository:

1. `hand_landmarker.task` (detects hand landmarks)
2. `selfie_segmenter.tflite` (used by the Galaxy filter to separate the background)

If either file is missing, place it in the same folder as `main.py`.

### 5. Run the App

Run the main script:
```bash
python main.py
```
*(Use `python3 main.py` on macOS/Linux if you are not using a virtual environment.)*

## How to Use the Features

- **Open a portal:** Hold the tips of your index finger and thumb from **both** hands in front of the camera (four fingertips total). A quadrilateral portal appears between them and shows the selected filter effect.
- **Change the filter:** Either bring your thumb and pinky fingertips together, or bring the index fingertips of both hands together.
- **Show a 3D square:** Hold one hand fully open, with all four fingers extended. A rotating holographic 3D wireframe cube, orbiting particles, and a neon glow float above your palm. The effect disappears when you close your hand.
- **Close the app:** Make sure the camera/Retrolens window is active, then press **`q`** on your keyboard.

---
**Note:** Use adequate lighting so the camera can detect your hands reliably.
