# Neon Hand Frame

A real-time hand tracking application that displays futuristic neon frames around your hands using your webcam. Optimized for low-end hardware (2-core CPU, 4GB RAM).

## Features

- Real-time detection of up to 2 hands using MediaPipe
- **Realistic neon human face** using MediaPipe Face Mesh
  - Accurate facial features based on 468 face landmarks
  - Face outline with cyan-green neon glow
  - Pink neon eyebrows
  - Blue neon eyes with white eye whites and black pupils
  - Light blue neon nose structure
  - Red-pink neon lips with inner and outer layers
  - Multiple glow effects for realistic appearance
- Futuristic neon frames with different colors for each hand
  - First hand: Cyan and blue neon
  - Second hand: Purple and green neon
- **Interactive neon ball** that appears when both hands are shown
- **Ball control gestures**:
  - Ball appears exactly in the middle between your two hands (using accurate palm center calculation)
  - Move hands apart: Ball grows larger
  - Move hands close: Ball shrinks
  - Pinch hands together (hold close): Changes ball color (cycles through 5 colors)
- Enhanced glow effects with multiple blur layers
- Fast and smooth hand tracking with optimized EMA (alpha=0.6 for rapid response)
- Dark background with vibrant glowing neon effects
- White center dots on landmarks for extra glow
- 3D-style ball with highlight and rim effects
- Lightweight processing optimized for low-end hardware
- Live FPS display
- Press ESC to exit

## Tech Stack

- Python 3.10+
- OpenCV (video capture and display)
- MediaPipe 0.10.13 (hand landmark detection)
- NumPy (array operations)

## System Requirements

- Webcam
- Python 3.10 or higher
- 2-core CPU, 4GB RAM minimum
- No GPU required

## Installation

### Windows Commands

```bash
# Navigate to project directory
cd neon_hand_frame

# Create virtual environment
python -m venv venv

# Activate virtual environment
venv\Scripts\activate

# Install required libraries
pip install -r requirements.txt

# Run the application
python main.py
```

### Linux Commands

```bash
# Navigate to project directory
cd neon_hand_frame

# Create virtual environment
python3 -m venv venv

# Activate virtual environment
source venv/bin/activate

# Install required libraries
pip install -r requirements.txt

# Run the application
python main.py
```

**Note for Linux users:** If you encounter GUI errors with OpenCV, the application is configured to save frames to disk instead of displaying them. This works without requiring system GUI dependencies. To enable display mode, install the required packages:

```bash
sudo apt-get install -y libgtk2.0-dev pkg-config libgl1-mesa-glx libglib2.0-0
```

Then change `self.output_mode = 'save'` to `self.output_mode = 'display'` in `main.py` line 44.

## How It Works

### 1. Hand Tracking (MediaPipe)

MediaPipe Hands detects 21 landmarks on your hand:
- Wrist (landmark 0)
- Thumb (landmarks 1-4)
- Index finger (landmarks 5-8)
- Middle finger (landmarks 9-12)
- Ring finger (landmarks 13-16)
- Pinky finger (landmarks 17-20)

The model is configured with:
- `max_num_hands=1`: Detects only one hand for better performance
- `model_complexity=0`: Uses the simplest model for faster processing
- 640x480 resolution: Reduced resolution for low-end hardware

### 2. Smoothing (Exponential Moving Average)

To prevent the neon frame from shaking, we apply EMA smoothing:

```
smoothed_value = alpha * current_value + (1 - alpha) * previous_value
```

Where:
- `alpha = 0.3`: Controls smoothness (lower = smoother but more lag)
- This creates a weighted average between current and previous positions
- The result is smooth hand tracking without jitter

### 3. Neon Effect

The neon effect is created using:

1. **Hand Contour**: We draw a polygon connecting hand landmarks following the hand's perimeter
2. **Neon Colors**: Cyan (0, 255, 255) and blue (255, 100, 0) for a futuristic look
3. **Semi-transparent Fill**: A dark blue fill inside the hand shape
4. **Glow Effect**: A lightweight Gaussian blur (3x3 kernel) applied to the neon lines
5. **Dark Background**: Black background to make the neon pop

The glow is achieved by:
- Creating a separate layer with thicker neon lines
- Applying slight blur to this layer
- Blending it back into the main frame with reduced opacity

## Performance Optimizations

- 640x480 webcam resolution (reduced from default)
- Single hand detection only
- Simplest MediaPipe model (complexity 0)
- Minimal blur kernel (3x3)
- Efficient NumPy array operations
- No unnecessary calculations
- Lightweight glow processing

## Expected Performance

On your specified hardware (AMD 2-core, 4GB RAM):
- Target: 25-30 FPS
- The application is optimized to maintain smooth performance

## Controls

- **ESC**: Exit the application (in display mode)
- **Face**: Automatically appears as realistic neon human face
- **Show 1 hand**: Neon frame around your hand
- **Show 2 hands**: Neon frames around both hands + glowing ball between them
- **Move hands apart**: Ball grows larger
- **Move hands close**: Ball shrinks
- **Pinch hands together (hold close)**: Changes ball color (cycles through orange, pink, cyan, green, purple)

## Output Modes

The application supports two output modes (configured in `main.py` line 44):

1. **Display mode** (`self.output_mode = 'display'`): Shows the neon effects in a real-time window. Requires GUI support.
2. **Save mode** (`self.output_mode = 'save'`): Saves frames to disk as PNG files (default on Linux). No GUI required.

In save mode, the application saves 100 frames (configurable with `self.max_frames`) before exiting. Output files are named `output_frame_XXXX.png`.

## Troubleshooting

- If FPS is low, ensure no other applications are using CPU
- If webcam doesn't open, check if another application is using it
- If libraries fail to install, ensure Python 3.10+ is installed
