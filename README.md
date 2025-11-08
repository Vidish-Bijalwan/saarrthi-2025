# 🔮 MANTRAEYE - Open Source Smart Glasses Eye Tracking

A comprehensive eye tracking solution using MediaPipe and OpenCV for smart glasses applications.

## 🚀 Features

- **Real-time Eye Tracking**: Uses MediaPipe Face Mesh for accurate eye and iris detection
- **Gaze Direction Calculation**: Estimates gaze direction based on iris position
- **WebSocket Streaming**: Real-time data streaming to web interfaces
- **Web Visualization**: Beautiful web interface for monitoring eye tracking data
- **Cross-platform**: Works on Linux, Windows, and macOS
- **Lightweight**: Optimized for embedded systems and smart glasses

## 📋 Requirements

- Python 3.8+
- Webcam or camera module
- All dependencies listed in `requirements.txt`

## 🛠️ Installation

1. **Clone or navigate to the project directory**:
   ```bash
   cd /home/zerosirus/Projects/HACKTHON/MANTRAEYE
   ```

2. **Activate the virtual environment**:
   ```bash
   source ossg_env/bin/activate
   ```

3. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

4. **Test the installation**:
   ```bash
   python test_dependencies.py
   ```

## 🎯 Usage

### Basic Eye Tracking

1. **Run the main application**:
   ```bash
   python mantraeye.py
   ```

2. **Controls**:
   - `q` - Quit application
   - `c` - Calibrate (future feature)
   - `s` - Save current gaze data

### Web Interface

1. **Start the eye tracking application** (it includes a WebSocket server)
2. **Open the web viewer** in your browser:
   ```bash
   # Open web_viewer.html in your browser
   firefox web_viewer.html
   # or
   google-chrome web_viewer.html
   ```

3. **The web interface will automatically connect** and display:
   - Real-time gaze visualization
   - Live data metrics
   - Gaze trail history
   - Export functionality

## 📊 Output Data Format

The eye tracker outputs JSON data with the following structure:

```json
{
  "gaze_x": 0.15,          // Horizontal gaze direction (-1 to 1)
  "gaze_y": -0.23,         // Vertical gaze direction (-1 to 1)
  "left_iris": [320, 240], // Left iris center coordinates
  "right_iris": [380, 245], // Right iris center coordinates
  "timestamp": 1699123456.789 // Unix timestamp
}
```

## 🔧 Configuration

### Camera Settings
- Default resolution: 640x480
- Default FPS: 30
- Camera index: 0 (change in code if needed)

### WebSocket Server
- Default host: localhost
- Default port: 8765
- Configurable in the code

## 🧪 Testing

Run the dependency test to ensure everything is working:

```bash
python test_dependencies.py
```

Expected output:
```
🔍 Testing MANTRAEYE Dependencies
==================================================
✅ WebSockets      - Version: 11.0.3
✅ PyAudio         - Version: 0.2.11
✅ NumPy           - Version: 1.24.3
✅ OpenCV          - Version: 4.8.1
✅ MediaPipe       - Version: 0.10.7
✅ TensorFlow      - Version: 2.13.0
✅ SciPy           - Version: 1.10.1
✅ Matplotlib      - Version: 3.7.2
✅ Pillow          - Version: 10.0.1

==================================================
🎉 All dependencies are successfully installed!
✨ Your MANTRAEYE environment is ready for eye tracking!
```

## 🎨 Web Interface Features

- **Real-time Visualization**: Live gaze point tracking on canvas
- **Data Metrics**: FPS, connection status, data count
- **Gaze Trail**: Visual history of eye movements
- **Export Function**: Save tracking data as JSON
- **Responsive Design**: Works on desktop and mobile

## 🔮 Future Enhancements

- [ ] Calibration system for improved accuracy
- [ ] Machine learning models for better gaze prediction
- [ ] Support for multiple users
- [ ] Integration with AR/VR frameworks
- [ ] Mobile app companion
- [ ] Advanced analytics and heatmaps

## 🐛 Troubleshooting

### Camera Issues
- Ensure camera is not being used by another application
- Try different camera indices (0, 1, 2, etc.)
- Check camera permissions

### WebSocket Connection Issues
- Ensure port 8765 is not blocked by firewall
- Check if another application is using the port
- Try different port numbers in the code

### Performance Issues
- Lower camera resolution in the code
- Reduce FPS if needed
- Close other resource-intensive applications

## 📝 License

This project is open source and available under the MIT License.

## 🤝 Contributing

Contributions are welcome! Please feel free to submit pull requests or open issues for bugs and feature requests.

## 📧 Support

For support and questions, please open an issue in the project repository.

---

**Happy Eye Tracking! 👁️**
