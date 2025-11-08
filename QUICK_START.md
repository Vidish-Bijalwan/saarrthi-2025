# 🚀 Quick Start Guide - MANTRAEYE 3D Single Eye Tracking

## Prerequisites

1. ✅ Python 3.10.14 installed
2. ✅ ESP32-CAM powered on and connected to WiFi
3. ✅ ESP32-CAM IP address: `10.79.92.209` (or your custom IP)
4. ✅ Both devices on same WiFi network

## Step 1: Test ESP32-CAM Connection

```bash
# Activate virtual environment
source ossg_env/bin/activate

# Test connection
python test_esp32_connection.py
```

**Expected**: You should see video stream from ESP32-CAM. Press 'q' to quit.

## Step 2: Run the Application

### Option A: Using the launcher script
```bash
./run_mantraeye_3d.sh
```

### Option B: Direct Python execution
```bash
# Activate virtual environment
source ossg_env/bin/activate

# Run application
python mantraeye_3d_single_eye.py
```

### Option C: Custom ESP32 URL
```bash
python mantraeye_3d_single_eye.py http://YOUR_ESP32_IP
```

## Step 3: Calibrate (Optional but Recommended)

For best cursor accuracy:

1. Run the application
2. Look at a corner of your screen
3. Move mouse cursor to that corner
4. Press **'s'** to save calibration point
5. Repeat for 4-9 points (corners + center work well)
6. Calibration is automatically saved

## Step 4: Use Gestures

| Gesture | Action |
|---------|--------|
| **BLINK** | Screenshot |
| **LOOK LEFT** | Volume Down |
| **LOOK RIGHT** | Volume Up |
| **LOOK UP** | Scroll Up |
| **LOOK DOWN** | Scroll Down |
| **LEFT WINK** | Copy |
| **RIGHT WINK** | Paste |

## Controls

- **'q'** - Quit
- **'c'** - Toggle cursor control
- **'r'** - Reset statistics
- **'s'** - Save calibration point

## Troubleshooting

### No video stream?
1. Check ESP32-CAM is powered on
2. Verify IP address: `http://10.79.92.209`
3. Test connection: `python test_esp32_connection.py`
4. Check both devices on same WiFi

### Cursor not moving?
1. Press **'c'** to enable cursor
2. Ensure good lighting
3. Keep face 50-70cm from camera
4. Calibrate for better accuracy

### Gestures not working?
1. Make gestures more deliberate
2. Ensure good lighting
3. Wait 1.5s between gestures (cooldown)
4. Check confidence value on screen

## Tips for Best Results

1. **Lighting**: Consistent, good lighting
2. **Distance**: 50-70cm from camera
3. **Position**: Face centered in frame
4. **Calibration**: Calibrate for accuracy
5. **Stability**: Keep head relatively still

## Next Steps

- Read full documentation: `README_3D_SINGLE_EYE.md`
- Adjust thresholds in code for your preferences
- Customize gesture actions in `ActionHandler` class
- Experiment with cursor smoothing settings

---

**Enjoy your eye-controlled system! 👁️**

