#!/bin/bash
# MANTRAEYE 3D Single Eye Tracking Launcher
# Verifies Python version and launches the application

echo "🔮 MANTRAEYE - 3D Single Eye Tracking Launcher"
echo "================================================"

# Check Python version
PYTHON_VERSION=$(python3 --version 2>&1 | awk '{print $2}')
REQUIRED_VERSION="3.10.14"

echo "📋 Checking Python version..."
echo "   Current: $PYTHON_VERSION"
echo "   Required: $REQUIRED_VERSION"

# Extract major.minor.patch
CURRENT_MAJOR=$(echo $PYTHON_VERSION | cut -d. -f1)
CURRENT_MINOR=$(echo $PYTHON_VERSION | cut -d. -f2)
CURRENT_PATCH=$(echo $PYTHON_VERSION | cut -d. -f3)

REQUIRED_MAJOR=$(echo $REQUIRED_VERSION | cut -d. -f1)
REQUIRED_MINOR=$(echo $REQUIRED_VERSION | cut -d. -f2)
REQUIRED_PATCH=$(echo $REQUIRED_VERSION | cut -d. -f3)

# Check if version is compatible (3.10.x)
if [ "$CURRENT_MAJOR" -eq 3 ] && [ "$CURRENT_MINOR" -eq 10 ]; then
    echo "✅ Python version compatible"
else
    echo "⚠️  Warning: Python 3.10.x recommended, but continuing anyway..."
fi

# Check if virtual environment exists
if [ -d "ossg_env" ]; then
    echo "📦 Activating virtual environment..."
    source ossg_env/bin/activate
else
    echo "⚠️  Virtual environment not found, using system Python"
fi

# Check for ESP32 URL argument
ESP32_URL="${1:-http://10.79.92.209}"

echo ""
echo "🚀 Starting MANTRAEYE 3D Single Eye Tracking..."
echo "📹 ESP32-CAM URL: $ESP32_URL"
echo ""

# Run the application
python3 mantraeye_3d_single_eye.py "$ESP32_URL"

