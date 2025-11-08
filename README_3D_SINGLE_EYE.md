# 🔮 MANTRAEYE - 3D Single Eye Tracking System

Advanced eye tracking system using **only one eye** (right eye) for precise cursor control and gesture recognition, designed for ESP32-CAM IoT devices.

## 🚀 Features

- **Single Eye Tracking**: Uses only the right eye for tracking (as per your hardware setup)
- **3D Gaze Estimation**: Combines head pose and eye movement for accurate 3D gaze tracking
- **Precise Cursor Control**: Maps gaze to screen coordinates with pinpoint accuracy
- **ESP32-CAM Support**: Connects to ESP32-CAM stream over WiFi
- **Gesture Recognition**: Blink, wink, and gaze gestures for system control
- **Calibration System**: Calibrate gaze-to-screen mapping for improved accuracy
- **Real-time Performance**: Optimized for smooth, real-time tracking

## 📋 Requirements

- Python 3.10.14 (as specified)
- ESP32-CAM module connected to same WiFi network
- All dependencies from `requirements.txt`

## 🛠️ Installation

1. **Activate virtual environment**:
   ```bash
   source ossg_env/bin/activate
   ```

2. **Install dependencies** (if not already installed):
   ```bash
   pip install -r requirements.txt
   ```

3. **Verify ESP32-CAM connection**:
   ```bash
   python test_esp32_connection.py
   ```

## 🎯 Usage

### Basic Usage

Run the main application:
```bash
python mantraeye_3d_single_eye.py
```

Or specify custom ESP32-CAM URL:
```bash
python mantraeye_3d_single_eye.py http://10.79.92.209
```

### Controls

- **'q'** - Quit application
- **'c'** - Toggle cursor control (enable/disable)
- **'r'** - Reset statistics
- **'s'** - Save calibration point (look at cursor position, press 's')

### Gesture Controls

| Gesture | Action |
|---------|--------|
| **BLINK** | Take screenshot |
| **LOOK LEFT** | Volume Down |
| **LOOK RIGHT** | Volume Up |
| **LOOK UP** | Scroll Up |
| **LOOK DOWN** | Scroll Down |
| **LEFT WINK** | Copy (Ctrl+C) |
| **RIGHT WINK** | Paste (Ctrl+V) |

## 🎨 Calibration

For best cursor accuracy, calibrate the system:

1. Run the application
2. Look at a specific point on your screen
3. Move your mouse cursor to that point
4. Press **'s'** to save calibration point
5. Repeat for 4-9 points (corners and center work well)
6. Calibration is automatically saved to `mantraeye_3d_calibration.json`

## 🔧 Configuration

### ESP32-CAM Setup

1. Ensure ESP32-CAM is powered on and connected to WiFi
2. Note the IP address (default: `10.79.92.209`)
3. Verify stream is accessible at `http://10.79.92.209/stream`

### Cursor Control Settings

Edit `mantraeye_3d_single_eye.py` to adjust:

- `cursor_smoothing`: Smoothing factor (0.0-1.0), default: 0.7
- `cursor_enabled`: Enable/disable cursor control by default
- `history_length`: Gaze smoothing history length, default: 5

### Gesture Thresholds

Adjust in `GestureDetector` class:

- `BLINK_THRESHOLD`: Blink detection sensitivity (default: 0.22)
- `WINK_THRESHOLD`: Wink detection sensitivity (default: 0.19)
- `GAZE_THRESHOLD`: Gaze gesture sensitivity (default: 0.4)

## 📊 How It Works

### Single Eye Tracking

The system uses **only the right eye** for tracking:
- Extracts right eye landmarks using MediaPipe
- Tracks iris position within the eye
- Calculates eye aspect ratio (EAR) for blink/wink detection

### 3D Gaze Estimation

1. **Head Pose Estimation**: Uses 6 facial landmarks to estimate 3D head rotation (pitch, yaw, roll)
2. **Eye Movement**: Tracks iris position relative to eye center
3. **Combined Gaze**: Combines head pose and eye movement for accurate 3D gaze direction
4. **Screen Mapping**: Maps 3D gaze to 2D screen coordinates

### Cursor Control

- Real-time gaze-to-screen coordinate mapping
- Smooth cursor movement with configurable smoothing
- Automatic screen boundary clamping
- Confidence-based activation (only moves cursor when tracking is confident)

## 🐛 Troubleshooting

### ESP32-CAM Connection Issues

1. **Test connection first**:
   ```bash
   python test_esp32_connection.py
   ```

2. **Check IP address**: Verify ESP32-CAM IP is correct
3. **Check WiFi**: Ensure both devices are on same network
4. **Check stream URL**: Verify `/stream` endpoint is accessible

### Cursor Not Moving

1. **Check confidence**: Cursor only moves when confidence > 0.3
2. **Toggle cursor**: Press 'c' to enable/disable
3. **Check calibration**: Calibrate for better accuracy
4. **Check lighting**: Ensure good lighting for face detection

### Poor Tracking Accuracy

1. **Calibrate**: Use calibration points for better accuracy
2. **Lighting**: Ensure consistent, good lighting
3. **Distance**: Maintain 50-70cm distance from camera
4. **Position**: Keep face centered in frame

### Gestures Not Detected

1. **Adjust thresholds**: Modify gesture thresholds in code
2. **Check cooldown**: Gestures have 1.5s cooldown between detections
3. **Practice**: Some gestures need deliberate execution
4. **Lighting**: Ensure good lighting for reliable detection

## 📈 Performance Tips

1. **Lower resolution**: If FPS is low, reduce ESP32-CAM resolution
2. **Close other apps**: Free up system resources
3. **Good WiFi**: Ensure stable WiFi connection for stream
4. **Optimize lighting**: Consistent lighting improves tracking

## 🔮 Future Enhancements

- [ ] Machine learning-based gaze prediction
- [ ] Multi-point calibration with polynomial mapping
- [ ] Click detection (dwell time or gesture)
- [ ] Scroll wheel control via gaze
- [ ] Keyboard shortcuts via gestures
- [ ] Multiple user profiles
- [ ] Real-time calibration adjustment

## 📝 Technical Details

### Architecture

- **ESP32CameraStream**: Handles ESP32-CAM video stream over HTTP
- **SingleEye3DTracker**: 3D gaze estimation using single eye
- **GestureDetector**: Detects eye gestures (blink, wink, gaze)
- **ActionHandler**: Executes system actions based on gestures
- **MantraEye3DApp**: Main application orchestrating all components

### 3D Gaze Calculation

1. Extract right eye landmarks and iris position
2. Estimate 3D head pose using solvePnP
3. Calculate iris position relative to eye center
4. Combine head rotation (yaw, pitch) with eye movement
5. Map to screen coordinates using calibration or default mapping

### Coordinate Systems

- **Camera Space**: Frame coordinates (0,0 at top-left)
- **Eye Space**: Relative to eye center
- **Head Space**: 3D head pose (pitch, yaw, roll)
- **Screen Space**: Desktop screen coordinates

## 📧 Support

For issues or questions:
1. Check troubleshooting section
2. Test ESP32 connection first
3. Verify all dependencies are installed
4. Check logs for error messages

---

**Happy Eye Tracking! 👁️**

