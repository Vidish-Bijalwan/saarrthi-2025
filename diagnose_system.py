#!/usr/bin/env python3
"""
MANTRAEYE System Diagnostic Tool
Comprehensive diagnosis of camera, eye tracking, and gesture issues.
"""

import cv2
import numpy as np
import sys
import os
import subprocess
import time
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class SystemDiagnostic:
    """Comprehensive system diagnostic tool."""
    
    def __init__(self):
        """Initialize diagnostic tool."""
        self.issues_found = []
        self.fixes_applied = []
        
    def check_camera_permissions(self):
        """Check camera permissions and access."""
        logger.info("🔍 Checking camera permissions...")
        
        try:
            # Check if camera device exists
            camera_devices = []
            for i in range(5):  # Check first 5 camera indices
                device_path = f"/dev/video{i}"
                if os.path.exists(device_path):
                    camera_devices.append(i)
            
            if not camera_devices:
                self.issues_found.append("No camera devices found in /dev/video*")
                logger.error("❌ No camera devices detected")
                return False
            
            logger.info(f"✅ Found camera devices: {camera_devices}")
            
            # Test camera access
            for device_id in camera_devices:
                try:
                    cap = cv2.VideoCapture(device_id)
                    if cap.isOpened():
                        ret, frame = cap.read()
                        if ret and frame is not None:
                            logger.info(f"✅ Camera {device_id} working: {frame.shape}")
                            cap.release()
                            return True
                        else:
                            logger.warning(f"⚠️ Camera {device_id} opened but no frame")
                    cap.release()
                except Exception as e:
                    logger.warning(f"⚠️ Camera {device_id} error: {e}")
            
            self.issues_found.append("Camera devices found but not accessible")
            return False
            
        except Exception as e:
            self.issues_found.append(f"Camera permission check failed: {e}")
            logger.error(f"❌ Camera permission check failed: {e}")
            return False
    
    def check_opencv_installation(self):
        """Check OpenCV installation and camera backends."""
        logger.info("🔍 Checking OpenCV installation...")
        
        try:
            import cv2
            logger.info(f"✅ OpenCV version: {cv2.__version__}")
            
            # Check available backends
            backends = []
            backend_names = {
                cv2.CAP_V4L2: "V4L2",
                cv2.CAP_GSTREAMER: "GStreamer", 
                cv2.CAP_FFMPEG: "FFmpeg"
            }
            
            for backend_id, name in backend_names.items():
                try:
                    cap = cv2.VideoCapture(0, backend_id)
                    if cap.isOpened():
                        backends.append(name)
                        cap.release()
                except:
                    pass
            
            if backends:
                logger.info(f"✅ Available backends: {backends}")
                return True
            else:
                self.issues_found.append("No working OpenCV backends found")
                logger.error("❌ No working OpenCV backends")
                return False
                
        except ImportError as e:
            self.issues_found.append(f"OpenCV import failed: {e}")
            logger.error(f"❌ OpenCV import failed: {e}")
            return False
    
    def check_mediapipe_installation(self):
        """Check MediaPipe installation."""
        logger.info("🔍 Checking MediaPipe installation...")
        
        try:
            import mediapipe as mp
            logger.info(f"✅ MediaPipe version: {mp.__version__}")
            
            # Test face mesh initialization
            face_mesh = mp.solutions.face_mesh.FaceMesh(
                max_num_faces=1,
                refine_landmarks=True,
                min_detection_confidence=0.5,
                min_tracking_confidence=0.5
            )
            logger.info("✅ MediaPipe FaceMesh initialized successfully")
            return True
            
        except ImportError as e:
            self.issues_found.append(f"MediaPipe import failed: {e}")
            logger.error(f"❌ MediaPipe import failed: {e}")
            return False
        except Exception as e:
            self.issues_found.append(f"MediaPipe initialization failed: {e}")
            logger.error(f"❌ MediaPipe initialization failed: {e}")
            return False
    
    def test_basic_camera_capture(self):
        """Test basic camera capture functionality."""
        logger.info("🔍 Testing basic camera capture...")
        
        try:
            # Try different camera indices and backends
            for camera_id in range(3):
                for backend in [cv2.CAP_V4L2, cv2.CAP_ANY]:
                    try:
                        logger.info(f"Testing camera {camera_id} with backend {backend}")
                        cap = cv2.VideoCapture(camera_id, backend)
                        
                        if not cap.isOpened():
                            continue
                        
                        # Set basic properties
                        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
                        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
                        cap.set(cv2.CAP_PROP_FPS, 30)
                        
                        # Try to read a frame
                        ret, frame = cap.read()
                        
                        if ret and frame is not None:
                            logger.info(f"✅ Camera {camera_id} capture successful: {frame.shape}")
                            
                            # Test multiple frames
                            for i in range(5):
                                ret, frame = cap.read()
                                if not ret:
                                    logger.warning(f"⚠️ Frame {i} read failed")
                                    break
                            
                            cap.release()
                            return True, camera_id, backend
                        
                        cap.release()
                        
                    except Exception as e:
                        logger.warning(f"⚠️ Camera {camera_id} backend {backend} error: {e}")
                        continue
            
            self.issues_found.append("No working camera configuration found")
            logger.error("❌ No working camera configuration found")
            return False, None, None
            
        except Exception as e:
            self.issues_found.append(f"Camera capture test failed: {e}")
            logger.error(f"❌ Camera capture test failed: {e}")
            return False, None, None
    
    def test_face_detection(self, camera_id=0, backend=cv2.CAP_ANY):
        """Test face detection with MediaPipe."""
        logger.info("🔍 Testing face detection...")
        
        try:
            import mediapipe as mp
            
            # Initialize MediaPipe
            mp_face_mesh = mp.solutions.face_mesh
            face_mesh = mp_face_mesh.FaceMesh(
                max_num_faces=1,
                refine_landmarks=True,
                min_detection_confidence=0.5,
                min_tracking_confidence=0.5
            )
            
            # Initialize camera
            cap = cv2.VideoCapture(camera_id, backend)
            if not cap.isOpened():
                self.issues_found.append("Camera not accessible for face detection test")
                return False
            
            cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
            cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
            
            logger.info("Testing face detection for 5 seconds...")
            logger.info("Please look at the camera...")
            
            start_time = time.time()
            face_detected = False
            frames_processed = 0
            
            while time.time() - start_time < 5.0:  # Test for 5 seconds
                ret, frame = cap.read()
                if not ret:
                    continue
                
                frames_processed += 1
                
                # Convert to RGB
                rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                results = face_mesh.process(rgb_frame)
                
                if results.multi_face_landmarks:
                    face_detected = True
                    logger.info(f"✅ Face detected! Landmarks: {len(results.multi_face_landmarks[0].landmark)}")
                    break
            
            cap.release()
            
            if face_detected:
                logger.info(f"✅ Face detection successful after {frames_processed} frames")
                return True
            else:
                self.issues_found.append("No face detected during test period")
                logger.error(f"❌ No face detected in {frames_processed} frames")
                return False
                
        except Exception as e:
            self.issues_found.append(f"Face detection test failed: {e}")
            logger.error(f"❌ Face detection test failed: {e}")
            return False
    
    def check_system_dependencies(self):
        """Check system-level dependencies."""
        logger.info("🔍 Checking system dependencies...")
        
        dependencies = {
            'v4l-utils': 'v4l2-ctl --version',
            'ffmpeg': 'ffmpeg -version',
        }
        
        missing_deps = []
        
        for dep, check_cmd in dependencies.items():
            try:
                result = subprocess.run(check_cmd.split(), 
                                      capture_output=True, text=True, timeout=5)
                if result.returncode == 0:
                    logger.info(f"✅ {dep} is installed")
                else:
                    missing_deps.append(dep)
                    logger.warning(f"⚠️ {dep} not found or not working")
            except (subprocess.TimeoutExpired, FileNotFoundError):
                missing_deps.append(dep)
                logger.warning(f"⚠️ {dep} not found")
        
        if missing_deps:
            self.issues_found.append(f"Missing system dependencies: {missing_deps}")
            return False
        
        return True
    
    def suggest_fixes(self):
        """Suggest fixes for identified issues."""
        logger.info("\n🔧 SUGGESTED FIXES:")
        logger.info("=" * 50)
        
        fixes = []
        
        if any("camera" in issue.lower() for issue in self.issues_found):
            fixes.extend([
                "1. Install camera drivers: sudo apt install v4l-utils",
                "2. Check camera permissions: sudo usermod -a -G video $USER",
                "3. Restart system after adding to video group",
                "4. Try different camera index (0, 1, 2) in the code",
                "5. Check if camera is being used by another application"
            ])
        
        if any("opencv" in issue.lower() for issue in self.issues_found):
            fixes.extend([
                "6. Reinstall OpenCV: pip uninstall opencv-python && pip install opencv-python",
                "7. Install OpenCV with contrib: pip install opencv-contrib-python"
            ])
        
        if any("mediapipe" in issue.lower() for issue in self.issues_found):
            fixes.extend([
                "8. Reinstall MediaPipe: pip uninstall mediapipe && pip install mediapipe",
                "9. Check Python version compatibility (3.8-3.11 recommended)"
            ])
        
        if any("permission" in issue.lower() for issue in self.issues_found):
            fixes.extend([
                "10. Grant camera permissions: sudo chmod 666 /dev/video*",
                "11. Check AppArmor/SELinux restrictions"
            ])
        
        for fix in fixes:
            logger.info(f"  {fix}")
    
    def create_working_test_app(self, camera_id=0, backend=cv2.CAP_ANY):
        """Create a simplified working test application."""
        logger.info("🔧 Creating simplified test application...")
        
        test_code = f'''#!/usr/bin/env python3
"""
Simplified MANTRAEYE Test Application
Basic camera and face detection test.
"""

import cv2
import mediapipe as mp
import numpy as np
import time

def main():
    print("🔮 MANTRAEYE - Simplified Test")
    print("=" * 40)
    
    # Initialize MediaPipe
    mp_face_mesh = mp.solutions.face_mesh
    mp_drawing = mp.solutions.drawing_utils
    
    face_mesh = mp_face_mesh.FaceMesh(
        max_num_faces=1,
        refine_landmarks=True,
        min_detection_confidence=0.7,
        min_tracking_confidence=0.7
    )
    
    # Initialize camera with working configuration
    cap = cv2.VideoCapture({camera_id}, {backend})
    
    if not cap.isOpened():
        print("❌ Cannot open camera")
        return
    
    # Set camera properties
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    cap.set(cv2.CAP_PROP_FPS, 30)
    
    print("✅ Camera initialized successfully")
    print("📹 Press 'q' to quit, 's' to save frame")
    
    frame_count = 0
    face_count = 0
    
    while True:
        ret, frame = cap.read()
        if not ret:
            print("❌ Failed to read frame")
            break
        
        frame_count += 1
        
        # Convert to RGB for MediaPipe
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = face_mesh.process(rgb_frame)
        
        # Draw face landmarks if detected
        if results.multi_face_landmarks:
            face_count += 1
            for face_landmarks in results.multi_face_landmarks:
                # Draw face mesh
                mp_drawing.draw_landmarks(
                    frame, face_landmarks, mp_face_mesh.FACEMESH_CONTOURS,
                    None, mp_drawing.DrawingSpec(color=(0, 255, 0), thickness=1)
                )
                
                # Draw eye regions (simplified)
                h, w, _ = frame.shape
                
                # Left eye landmarks (approximate)
                left_eye_points = [33, 160, 158, 133, 153, 144]
                right_eye_points = [362, 385, 387, 263, 373, 380]
                
                for point_idx in left_eye_points + right_eye_points:
                    if point_idx < len(face_landmarks.landmark):
                        landmark = face_landmarks.landmark[point_idx]
                        x = int(landmark.x * w)
                        y = int(landmark.y * h)
                        cv2.circle(frame, (x, y), 2, (255, 0, 0), -1)
        
        # Display status
        status_text = f"Frames: {{frame_count}} | Faces: {{face_count}}"
        cv2.putText(frame, status_text, (10, 30), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
        
        if results.multi_face_landmarks:
            cv2.putText(frame, "FACE DETECTED", (10, 60), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
        else:
            cv2.putText(frame, "No face detected", (10, 60), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
        
        # Show frame
        cv2.imshow('MANTRAEYE - Test', frame)
        
        # Handle key presses
        key = cv2.waitKey(1) & 0xFF
        if key == ord('q'):
            break
        elif key == ord('s'):
            filename = f"test_frame_{{int(time.time())}}.jpg"
            cv2.imwrite(filename, frame)
            print(f"📸 Saved frame: {{filename}}")
    
    # Cleanup
    cap.release()
    cv2.destroyAllWindows()
    
    print(f"\\n📊 Test Results:")
    print(f"  Total frames: {{frame_count}}")
    print(f"  Faces detected: {{face_count}}")
    if frame_count > 0:
        detection_rate = (face_count / frame_count) * 100
        print(f"  Detection rate: {{detection_rate:.1f}}%")

if __name__ == "__main__":
    main()
'''
        
        with open('/home/zerosirus/Projects/HACKTHON/MANTRAEYE/test_simple.py', 'w') as f:
            f.write(test_code)
        
        logger.info("✅ Created test_simple.py - run this to test basic functionality")
        return True
    
    def run_comprehensive_diagnosis(self):
        """Run complete system diagnosis."""
        logger.info("🔮 MANTRAEYE System Diagnosis")
        logger.info("=" * 60)
        
        tests = [
            ("System Dependencies", self.check_system_dependencies),
            ("OpenCV Installation", self.check_opencv_installation),
            ("MediaPipe Installation", self.check_mediapipe_installation),
            ("Camera Permissions", self.check_camera_permissions),
            ("Basic Camera Capture", lambda: self.test_basic_camera_capture()[0]),
        ]
        
        results = {}
        working_camera = None
        working_backend = None
        
        for test_name, test_func in tests:
            logger.info(f"\\n📋 Running: {test_name}")
            logger.info("-" * 40)
            
            try:
                if test_name == "Basic Camera Capture":
                    success, camera_id, backend = self.test_basic_camera_capture()
                    results[test_name] = success
                    if success:
                        working_camera = camera_id
                        working_backend = backend
                else:
                    results[test_name] = test_func()
            except Exception as e:
                results[test_name] = False
                self.issues_found.append(f"{test_name} failed: {e}")
                logger.error(f"❌ {test_name} failed: {e}")
        
        # Test face detection if camera is working
        if working_camera is not None:
            logger.info(f"\\n📋 Running: Face Detection Test")
            logger.info("-" * 40)
            results["Face Detection"] = self.test_face_detection(working_camera, working_backend)
        
        # Print summary
        logger.info("\\n" + "=" * 60)
        logger.info("📊 DIAGNOSIS SUMMARY")
        logger.info("=" * 60)
        
        passed = sum(results.values())
        total = len(results)
        
        for test_name, result in results.items():
            status = "✅ PASS" if result else "❌ FAIL"
            logger.info(f"  {test_name:<25} {status}")
        
        logger.info(f"\\n📈 Overall: {passed}/{total} tests passed")
        
        if self.issues_found:
            logger.info(f"\\n🚨 ISSUES FOUND ({len(self.issues_found)}):")
            for i, issue in enumerate(self.issues_found, 1):
                logger.info(f"  {i}. {issue}")
            
            self.suggest_fixes()
        
        # Create working test app if possible
        if working_camera is not None:
            logger.info(f"\\n🔧 Creating simplified test application...")
            self.create_working_test_app(working_camera, working_backend)
        
        return results

def main():
    """Main diagnostic function."""
    diagnostic = SystemDiagnostic()
    results = diagnostic.run_comprehensive_diagnosis()
    
    # Return appropriate exit code
    if all(results.values()):
        logger.info("\\n🎉 All systems working! You can run the main application.")
        return 0
    else:
        logger.info("\\n⚠️ Issues found. Please address the problems above.")
        return 1

if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)
