#!/usr/bin/env python3
"""
Test script for MANTRAEYE eye tracking functionality without requiring a camera.
This creates a synthetic test to verify the eye tracking pipeline works.
"""

import cv2
import numpy as np
import time
from mantraeye import EyeTracker, MantraEyeApp
import logging

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def create_test_frame_with_face():
    """Create a synthetic test frame with a simple face-like pattern."""
    # Create a blank frame
    frame = np.zeros((480, 640, 3), dtype=np.uint8)
    frame.fill(50)  # Dark gray background
    
    # Draw a simple face outline (oval)
    center = (320, 240)
    axes = (80, 100)
    cv2.ellipse(frame, center, axes, 0, 0, 360, (200, 180, 160), -1)
    
    # Draw eyes (simple circles)
    left_eye_center = (280, 220)
    right_eye_center = (360, 220)
    
    # Eye whites
    cv2.circle(frame, left_eye_center, 15, (255, 255, 255), -1)
    cv2.circle(frame, right_eye_center, 15, (255, 255, 255), -1)
    
    # Iris (pupils)
    cv2.circle(frame, left_eye_center, 8, (100, 50, 50), -1)
    cv2.circle(frame, right_eye_center, 8, (100, 50, 50), -1)
    
    # Pupils
    cv2.circle(frame, left_eye_center, 4, (0, 0, 0), -1)
    cv2.circle(frame, right_eye_center, 4, (0, 0, 0), -1)
    
    return frame

def test_eye_tracker_initialization():
    """Test if EyeTracker can be initialized properly."""
    logger.info("🧪 Testing EyeTracker initialization...")
    
    try:
        tracker = EyeTracker()
        logger.info("✅ EyeTracker initialized successfully")
        return True
    except Exception as e:
        logger.error(f"❌ Failed to initialize EyeTracker: {e}")
        return False

def test_frame_processing():
    """Test frame processing with a synthetic frame."""
    logger.info("🧪 Testing frame processing...")
    
    try:
        tracker = EyeTracker()
        test_frame = create_test_frame_with_face()
        
        # Process the frame
        processed_frame, gaze_data = tracker.process_frame(test_frame)
        
        if processed_frame is not None:
            logger.info("✅ Frame processing successful")
            logger.info(f"   Processed frame shape: {processed_frame.shape}")
            
            if gaze_data:
                logger.info("✅ Gaze data extracted successfully")
                logger.info(f"   Gaze data: {gaze_data}")
            else:
                logger.info("ℹ️  No gaze data extracted (expected with synthetic frame)")
            
            return True
        else:
            logger.error("❌ Frame processing returned None")
            return False
            
    except Exception as e:
        logger.error(f"❌ Frame processing failed: {e}")
        return False

def test_app_initialization():
    """Test MantraEyeApp initialization."""
    logger.info("🧪 Testing MantraEyeApp initialization...")
    
    try:
        app = MantraEyeApp()
        logger.info("✅ MantraEyeApp initialized successfully")
        return True
    except Exception as e:
        logger.error(f"❌ Failed to initialize MantraEyeApp: {e}")
        return False

def test_camera_detection():
    """Test camera detection (non-blocking)."""
    logger.info("🧪 Testing camera detection...")
    
    try:
        # Try to detect available cameras
        available_cameras = []
        for i in range(3):  # Check first 3 camera indices
            cap = cv2.VideoCapture(i)
            if cap.isOpened():
                available_cameras.append(i)
                cap.release()
        
        if available_cameras:
            logger.info(f"✅ Found cameras at indices: {available_cameras}")
        else:
            logger.info("ℹ️  No cameras detected (this is okay for testing)")
        
        return True
    except Exception as e:
        logger.error(f"❌ Camera detection failed: {e}")
        return False

def run_performance_test():
    """Run a performance test with multiple frames."""
    logger.info("🧪 Running performance test...")
    
    try:
        tracker = EyeTracker()
        test_frame = create_test_frame_with_face()
        
        num_frames = 10
        start_time = time.time()
        
        for i in range(num_frames):
            processed_frame, gaze_data = tracker.process_frame(test_frame)
        
        end_time = time.time()
        total_time = end_time - start_time
        fps = num_frames / total_time
        
        logger.info(f"✅ Performance test completed")
        logger.info(f"   Processed {num_frames} frames in {total_time:.2f}s")
        logger.info(f"   Average FPS: {fps:.1f}")
        
        return True
    except Exception as e:
        logger.error(f"❌ Performance test failed: {e}")
        return False

def main():
    """Run all tests."""
    print("🔮 MANTRAEYE - Eye Tracking Test Suite")
    print("=" * 60)
    
    tests = [
        ("EyeTracker Initialization", test_eye_tracker_initialization),
        ("Frame Processing", test_frame_processing),
        ("App Initialization", test_app_initialization),
        ("Camera Detection", test_camera_detection),
        ("Performance Test", run_performance_test)
    ]
    
    passed = 0
    total = len(tests)
    
    for test_name, test_func in tests:
        print(f"\n📋 Running: {test_name}")
        print("-" * 40)
        
        if test_func():
            passed += 1
        else:
            logger.error(f"Test '{test_name}' failed!")
    
    print("\n" + "=" * 60)
    print(f"📊 Test Results: {passed}/{total} tests passed")
    
    if passed == total:
        print("🎉 All tests passed! MANTRAEYE is ready to use.")
        print("\n💡 Next steps:")
        print("   1. Run 'python mantraeye.py' to start eye tracking")
        print("   2. Open 'web_viewer.html' in your browser for visualization")
        print("   3. Make sure you have a camera connected for live tracking")
    else:
        print("⚠️  Some tests failed. Please check the error messages above.")
    
    return passed == total

if __name__ == "__main__":
    success = main()
    exit(0 if success else 1)
