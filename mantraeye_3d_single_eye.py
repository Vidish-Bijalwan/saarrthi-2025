#!/usr/bin/env python3
"""
MANTRAEYE - 3D Single Eye Tracking with ESP32-CAM
Advanced eye tracking system using only one eye for precise cursor control.
"""

import cv2
import numpy as np
import mediapipe as mp
import time
import logging
import json
import os
import pyautogui
import subprocess
import re
from typing import Dict, List, Tuple, Optional, Any
from urllib.request import urlopen
from urllib.parse import urljoin
from threading import Thread
import queue

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Disable pyautogui failsafe for smooth operation
pyautogui.FAILSAFE = False


class ESP32CameraStream:
    """Handle ESP32-CAM video stream."""
    
    def __init__(self, url: str = "http://10.79.92.209"):
        self.url = url
        self.stream_url = None
        self.frame_queue = queue.Queue(maxsize=5)  # Increased queue size
        self.is_running = False
        self.thread = None
        
        # Common ESP32-CAM stream endpoints
        self.possible_endpoints = [
            "/stream",
            "/mjpeg/1",
            "/cam.mjpeg",
            "/video",
            "/mjpeg",
            "/stream.mjpeg",
            "/cam.jpg",
            "/capture"
        ]
    
    def _find_stream_endpoint(self) -> Optional[str]:
        """Try to find the correct stream endpoint."""
        logger.info("🔍 Searching for stream endpoint...")
        
        # First, try to get the main page and parse for stream URL
        try:
            response = urlopen(self.url, timeout=5)
            html = response.read().decode('utf-8', errors='ignore')
            
            # Look for common stream URL patterns in HTML
            patterns = [
                r'src=["\']([^"\']*stream[^"\']*)["\']',
                r'src=["\']([^"\']*mjpeg[^"\']*)["\']',
                r'src=["\']([^"\']*video[^"\']*)["\']',
                r'url\(["\']?([^"\')]*stream[^"\')]*)["\']?\)',
            ]
            
            for pattern in patterns:
                matches = re.findall(pattern, html, re.IGNORECASE)
                for match in matches:
                    if match.startswith('http'):
                        test_url = match
                    else:
                        test_url = urljoin(self.url, match)
                    
                    if self._test_endpoint(test_url):
                        logger.info(f"✅ Found stream endpoint in HTML: {test_url}")
                        return test_url
        except Exception as e:
            logger.debug(f"HTML parsing failed: {e}")
        
        # Try common endpoints
        for endpoint in self.possible_endpoints:
            test_url = f"{self.url}{endpoint}"
            if self._test_endpoint(test_url):
                logger.info(f"✅ Found stream endpoint: {test_url}")
                return test_url
        
        logger.error("❌ Could not find valid stream endpoint")
        return None
    
    def _test_endpoint(self, url: str) -> bool:
        """Test if an endpoint returns a valid stream."""
        try:
            stream = urlopen(url, timeout=3)
            # Read a small chunk to check if it's a valid stream
            data = stream.read(1024)
            # Check for JPEG header
            if data.startswith(b'\xff\xd8'):
                return True
            # Check for MJPEG boundary
            if b'Content-Type: image/jpeg' in data or b'--boundary' in data:
                return True
        except:
            pass
        return False
        
    def _fetch_frame(self):
        """Fetch frame from ESP32-CAM stream."""
        if not self.stream_url:
            logger.error("❌ No stream URL found")
            self.is_running = False
            return
        
        # Check if this is a single-image endpoint (like /capture)
        is_single_image = '/capture' in self.stream_url or '/cam.jpg' in self.stream_url
        
        try:
            if is_single_image:
                # Poll single-image endpoint repeatedly - OPTIMIZED
                logger.info("📸 Using single-image polling mode (optimized)")
                while self.is_running:
                    try:
                        start_fetch = time.time()
                        response = urlopen(self.stream_url, timeout=2)  # Reduced timeout
                        jpg_data = response.read()
                        
                        if jpg_data.startswith(b'\xff\xd8'):
                            frame = cv2.imdecode(np.frombuffer(jpg_data, dtype=np.uint8), cv2.IMREAD_COLOR)
                            if frame is not None:
                                # Non-blocking put - drop old frames if queue is full
                                try:
                                    self.frame_queue.put_nowait(frame)
                                except queue.Full:
                                    # Queue full, remove oldest and add new
                                    try:
                                        self.frame_queue.get_nowait()
                                        self.frame_queue.put_nowait(frame)
                                    except queue.Empty:
                                        pass
                        
                        # Adaptive sleep - adjust based on fetch time (OPTIMIZED for higher FPS)
                        fetch_time = time.time() - start_fetch
                        sleep_time = max(0.005, 0.03 - fetch_time)  # Target ~30 FPS, minimum 5ms
                        time.sleep(sleep_time)
                    except Exception as e:
                        logger.debug(f"Frame fetch error: {e}")
                        time.sleep(0.05)  # Reduced error sleep time
            else:
                # Continuous stream mode
                stream = urlopen(self.stream_url, timeout=5)
                bytes_data = bytes()
                boundary = None
                
                while self.is_running:
                    chunk = stream.read(1024)
                    if not chunk:
                        break
                    
                    bytes_data += chunk
                    
                    # Handle MJPEG stream with boundary
                    if boundary is None:
                        # Try to find boundary in first chunk
                        if b'Content-Type: multipart' in bytes_data or b'boundary=' in bytes_data:
                            # Extract boundary
                            match = re.search(rb'boundary=([^\r\n]+)', bytes_data)
                            if match:
                                boundary = b'--' + match.group(1).strip()
                                logger.info(f"📹 MJPEG stream detected with boundary")
                    
                    # Extract JPEG frames
                    a = bytes_data.find(b'\xff\xd8')
                    if a != -1:
                        # Find end of JPEG
                        b = bytes_data.find(b'\xff\xd9', a)
                        if b != -1:
                            jpg = bytes_data[a:b+2]
                            bytes_data = bytes_data[b+2:]
                            frame = cv2.imdecode(np.frombuffer(jpg, dtype=np.uint8), cv2.IMREAD_COLOR)
                            if frame is not None:
                                if not self.frame_queue.full():
                                    self.frame_queue.put(frame)
                        else:
                            # Need more data
                            continue
                    else:
                        # No JPEG header found, might be MJPEG boundary
                        if boundary and boundary in bytes_data:
                            # Skip to after boundary
                            idx = bytes_data.find(boundary)
                            if idx != -1:
                                bytes_data = bytes_data[idx+len(boundary):]
                                # Skip headers until JPEG start
                                jpeg_start = bytes_data.find(b'\xff\xd8')
                                if jpeg_start != -1:
                                    bytes_data = bytes_data[jpeg_start:]
                    
                    # Limit buffer size
                    if len(bytes_data) > 100000:
                        bytes_data = bytes_data[-50000:]
                    
        except Exception as e:
            logger.error(f"Stream error: {e}")
            self.is_running = False
    
    def start(self):
        """Start streaming thread."""
        # Find the correct stream endpoint
        self.stream_url = self._find_stream_endpoint()
        if not self.stream_url:
            logger.error("❌ Could not find stream endpoint. Please check ESP32-CAM configuration.")
            return False
        
        self.is_running = True
        self.thread = Thread(target=self._fetch_frame, daemon=True)
        self.thread.start()
        logger.info(f"✅ ESP32-CAM stream started: {self.stream_url}")
        return True
    
    def read(self):
        """Read frame from queue - non-blocking for better performance."""
        try:
            return True, self.frame_queue.get_nowait()
        except queue.Empty:
            return False, None
    
    def stop(self):
        """Stop streaming."""
        self.is_running = False
        if self.thread:
            self.thread.join(timeout=2)
        logger.info("✅ ESP32-CAM stream stopped")


class SingleEye3DTracker:
    """3D eye tracking using only one eye (right eye)."""
    
    def __init__(self):
        self.mp_face_mesh = mp.solutions.face_mesh
        # OPTIMIZED: Disable refine_landmarks, lower confidence for faster processing
        self.face_mesh = self.mp_face_mesh.FaceMesh(
            max_num_faces=1,
            refine_landmarks=False,  # Disabled for speed
            min_detection_confidence=0.5,  # Lowered for faster detection
            min_tracking_confidence=0.5  # Lowered for faster tracking
        )
        
        # Processing resolution (downscale for faster processing)
        self.process_width = 320  # Process at lower resolution
        self.process_height = 240
        self.scale_factor = None  # Will be calculated
        
        # Use only RIGHT EYE (as per user's requirement)
        self.RIGHT_EYE_INDICES = [362, 382, 381, 380, 374, 373, 390, 249, 263, 466, 388, 387, 386, 385, 384, 398]
        self.RIGHT_IRIS_INDICES = [469, 470, 471, 472]
        
        # Face landmarks for 3D pose estimation
        self.FACE_3D_POINTS = np.array([
            [0.0, 0.0, 0.0],           # Nose tip
            [0.0, -330.0, -65.0],      # Chin
            [-225.0, 170.0, -135.0],   # Left eye left corner
            [225.0, 170.0, -135.0],    # Right eye right corner
            [-150.0, -150.0, -125.0],  # Left mouth corner
            [150.0, -150.0, -125.0]    # Right mouth corner
        ], dtype=np.float32)
        
        # Camera calibration (will be calibrated)
        self.camera_matrix = None
        self.dist_coeffs = None
        self.screen_width, self.screen_height = pyautogui.size()
        
        # Calibration data
        self.calibration_points = []
        self.calibration_file = 'mantraeye_3d_calibration.json'
        self.load_calibration()
        
        # Gaze smoothing
        self.gaze_history = []
        self.history_length = 5
        
        # 3D gaze estimation
        self.head_pose_history = []
        self.eye_center_3d = None
        
        logger.info("✅ Single Eye 3D Tracker initialized (RIGHT EYE ONLY)")
    
    def load_calibration(self):
        """Load calibration data."""
        if os.path.exists(self.calibration_file):
            try:
                with open(self.calibration_file, 'r') as f:
                    data = json.load(f)
                    self.calibration_points = data.get('calibration_points', [])
                    if len(self.calibration_points) >= 4:
                        logger.info(f"✅ Loaded calibration with {len(self.calibration_points)} points")
            except Exception as e:
                logger.warning(f"⚠️ Could not load calibration: {e}")
    
    def save_calibration(self):
        """Save calibration data."""
        try:
            with open(self.calibration_file, 'w') as f:
                json.dump({
                    'calibration_points': self.calibration_points,
                    'timestamp': time.time()
                }, f, indent=2)
            logger.info("✅ Calibration saved")
        except Exception as e:
            logger.error(f"❌ Could not save calibration: {e}")
    
    def get_landmarks(self, landmarks, indices: List[int], frame_shape: Tuple[int, int]) -> np.ndarray:
        """Extract landmarks."""
        h, w = frame_shape[:2]
        points = []
        for idx in indices:
            if idx < len(landmarks.landmark):
                landmark = landmarks.landmark[idx]
                x = int(landmark.x * w)
                y = int(landmark.y * h)
                points.append([x, y])
        return np.array(points, dtype=np.int32) if points else np.array([])
    
    def estimate_head_pose(self, landmarks, frame_shape: Tuple[int, int]) -> Dict:
        """Estimate 3D head pose."""
        h, w = frame_shape[:2]
        
        # Initialize camera matrix if not set
        if self.camera_matrix is None:
            focal_length = w
            center = (w/2, h/2)
            self.camera_matrix = np.array([
                [focal_length, 0, center[0]],
                [0, focal_length, center[1]],
                [0, 0, 1]
            ], dtype=np.float32)
            self.dist_coeffs = np.zeros((4, 1))
        
        # Get 2D image points
        image_points = np.array([
            [landmarks.landmark[1].x * w, landmarks.landmark[1].y * h],      # Nose tip
            [landmarks.landmark[175].x * w, landmarks.landmark[175].y * h],  # Chin
            [landmarks.landmark[33].x * w, landmarks.landmark[33].y * h],   # Left eye
            [landmarks.landmark[263].x * w, landmarks.landmark[263].y * h],  # Right eye
            [landmarks.landmark[61].x * w, landmarks.landmark[61].y * h],   # Left mouth
            [landmarks.landmark[291].x * w, landmarks.landmark[291].y * h]   # Right mouth
        ], dtype=np.float32)
        
        # Solve PnP
        success, rotation_vector, translation_vector = cv2.solvePnP(
            self.FACE_3D_POINTS,
            image_points,
            self.camera_matrix,
            self.dist_coeffs
        )
        
        if success:
            # Convert rotation vector to rotation matrix
            rotation_matrix, _ = cv2.Rodrigues(rotation_vector)
            
            # Calculate euler angles
            euler_angles = self.rotation_matrix_to_euler(rotation_matrix)
            
            return {
                'rotation_vector': rotation_vector,
                'translation_vector': translation_vector,
                'rotation_matrix': rotation_matrix,
                'euler_angles': euler_angles,
                'image_points': image_points
            }
        
        return None
    
    def rotation_matrix_to_euler(self, R: np.ndarray) -> Tuple[float, float, float]:
        """Convert rotation matrix to Euler angles."""
        sy = np.sqrt(R[0, 0] * R[0, 0] + R[1, 0] * R[1, 0])
        singular = sy < 1e-6
        
        if not singular:
            x = np.arctan2(R[2, 1], R[2, 2])
            y = np.arctan2(-R[2, 0], sy)
            z = np.arctan2(R[1, 0], R[0, 0])
        else:
            x = np.arctan2(-R[1, 2], R[1, 1])
            y = np.arctan2(-R[2, 0], sy)
            z = 0
        
        return np.degrees([x, y, z])
    
    def calculate_3d_gaze(self, right_eye: np.ndarray, right_iris: Tuple[int, int], 
                         head_pose: Dict, frame_shape: Tuple[int, int]) -> Dict:
        """Calculate 3D gaze direction for cursor control."""
        if len(right_eye) < 6 or right_iris == (0, 0) or head_pose is None:
            return {'gaze_x': 0.0, 'gaze_y': 0.0, 'confidence': 0.0, 'screen_x': 0, 'screen_y': 0}
        
        h, w = frame_shape[:2]
        
        # Calculate eye center
        eye_center = np.mean(right_eye, axis=0)
        
        # Calculate iris position relative to eye center
        iris_rel = np.array(right_iris) - eye_center
        
        # Normalize by eye size
        eye_width = np.linalg.norm(right_eye[0] - right_eye[3]) if len(right_eye) > 3 else 1.0
        if eye_width > 0:
            iris_rel_normalized = iris_rel / eye_width
        else:
            iris_rel_normalized = iris_rel / 30.0
        
        # Get head rotation angles
        euler = head_pose['euler_angles']
        pitch, yaw, roll = euler[1], euler[2], euler[0]
        
        # Combine head pose and eye movement for 3D gaze
        # Horizontal gaze (yaw + iris horizontal)
        gaze_x = (yaw / 45.0) + (iris_rel_normalized[0] * 2.0)
        gaze_x = max(-1.0, min(1.0, gaze_x))
        
        # Vertical gaze (pitch + iris vertical)
        gaze_y = (pitch / 30.0) + (iris_rel_normalized[1] * 2.0)
        gaze_y = max(-1.0, min(1.0, gaze_y))
        
        # Map to screen coordinates
        if len(self.calibration_points) >= 4:
            # Use calibrated mapping
            screen_x, screen_y = self.map_gaze_to_screen_calibrated(gaze_x, gaze_y)
        else:
            # Use default mapping
            screen_x = int((gaze_x + 1.0) / 2.0 * self.screen_width)
            screen_y = int((gaze_y + 1.0) / 2.0 * self.screen_height)
        
        # Calculate confidence
        eye_size = np.linalg.norm(right_eye[0] - right_eye[3]) if len(right_eye) > 3 else 0
        confidence = min(1.0, eye_size / 50.0)
        
        gaze_data = {
            'gaze_x': float(gaze_x),
            'gaze_y': float(gaze_y),
            'confidence': float(confidence),
            'screen_x': int(screen_x),
            'screen_y': int(screen_y),
            'head_yaw': float(yaw),
            'head_pitch': float(pitch),
            'iris_rel': iris_rel_normalized.tolist()
        }
        
        # Smooth gaze
        self.gaze_history.append(gaze_data)
        if len(self.gaze_history) > self.history_length:
            self.gaze_history.pop(0)
        
        return self.smooth_gaze()
    
    def smooth_gaze(self) -> Dict:
        """Smooth gaze using history."""
        if len(self.gaze_history) == 0:
            return {'gaze_x': 0.0, 'gaze_y': 0.0, 'confidence': 0.0, 'screen_x': 0, 'screen_y': 0}
        
        # Weighted average (more weight to recent)
        weights = np.linspace(0.5, 1.0, len(self.gaze_history))
        weights = weights / weights.sum()
        
        gaze_x = sum(g['gaze_x'] * w for g, w in zip(self.gaze_history, weights))
        gaze_y = sum(g['gaze_y'] * w for g, w in zip(self.gaze_history, weights))
        screen_x = int(sum(g['screen_x'] * w for g, w in zip(self.gaze_history, weights)))
        screen_y = int(sum(g['screen_y'] * w for g, w in zip(self.gaze_history, weights)))
        confidence = sum(g['confidence'] * w for g, w in zip(self.gaze_history, weights))
        
        return {
            'gaze_x': float(gaze_x),
            'gaze_y': float(gaze_y),
            'confidence': float(confidence),
            'screen_x': screen_x,
            'screen_y': screen_y
        }
    
    def map_gaze_to_screen_calibrated(self, gaze_x: float, gaze_y: float) -> Tuple[int, int]:
        """Map gaze to screen using calibration points."""
        # Simple bilinear interpolation between calibration points
        # For now, use default mapping (can be improved with polynomial mapping)
        screen_x = int((gaze_x + 1.0) / 2.0 * self.screen_width)
        screen_y = int((gaze_y + 1.0) / 2.0 * self.screen_height)
        return screen_x, screen_y
    
    def add_calibration_point(self, gaze_x: float, gaze_y: float, screen_x: int, screen_y: int):
        """Add calibration point."""
        self.calibration_points.append({
            'gaze_x': gaze_x,
            'gaze_y': gaze_y,
            'screen_x': screen_x,
            'screen_y': screen_y,
            'timestamp': time.time()
        })
        logger.info(f"✅ Calibration point added: ({gaze_x:.2f}, {gaze_y:.2f}) -> ({screen_x}, {screen_y})")
    
    def process_frame(self, frame: np.ndarray, results=None) -> Tuple[np.ndarray, Dict, Optional[Any]]:
        """Process frame and extract 3D gaze - OPTIMIZED for speed. Returns (frame, gaze_data, landmarks)."""
        # OPTIMIZATION: Downscale frame for faster processing
        original_shape = frame.shape
        if self.scale_factor is None:
            h, w = frame.shape[:2]
            self.scale_factor = (w / self.process_width, h / self.process_height)
        
        # Resize for processing (much faster)
        small_frame = cv2.resize(frame, (self.process_width, self.process_height), interpolation=cv2.INTER_LINEAR)
        
        if results is None:
            rgb_frame = cv2.cvtColor(small_frame, cv2.COLOR_BGR2RGB)
            results = self.face_mesh.process(rgb_frame)
        
        gaze_data = {'gaze_x': 0.0, 'gaze_y': 0.0, 'confidence': 0.0, 'screen_x': 0, 'screen_y': 0}
        landmarks = None
        
        if results.multi_face_landmarks:
            landmarks = results.multi_face_landmarks[0]
            
            # Extract RIGHT EYE only (using small frame shape)
            right_eye = self.get_landmarks(landmarks, self.RIGHT_EYE_INDICES, small_frame.shape)
            
            if len(right_eye) > 5:
                # Get iris center
                right_iris_points = self.get_landmarks(landmarks, self.RIGHT_IRIS_INDICES, small_frame.shape)
                if len(right_iris_points) > 0:
                    right_iris = tuple(np.mean(right_iris_points, axis=0).astype(int))
                else:
                    right_iris = (0, 0)
                
                # Estimate head pose (using small frame)
                head_pose = self.estimate_head_pose(landmarks, small_frame.shape)
                
                # Calculate 3D gaze (using small frame)
                gaze_data = self.calculate_3d_gaze(right_eye, right_iris, head_pose, small_frame.shape)
                
                # Scale landmarks back to original size for visualization
                right_eye_scaled = (right_eye * np.array([self.scale_factor[0], self.scale_factor[1]])).astype(int)
                right_iris_scaled = (int(right_iris[0] * self.scale_factor[0]), int(right_iris[1] * self.scale_factor[1]))
                
                # Draw visualization on original frame
                self.draw_visualization(frame, right_eye_scaled, right_iris_scaled, head_pose, gaze_data)
        
        return frame, gaze_data, landmarks
    
    def draw_visualization(self, frame: np.ndarray, right_eye: np.ndarray, 
                        right_iris: Tuple[int, int], head_pose: Dict, gaze_data: Dict):
        """Draw visualization for single eye tracking - OPTIMIZED."""
        # Draw right eye contour (green) - simplified
        if len(right_eye) > 0:
            cv2.polylines(frame, [right_eye], True, (0, 255, 0), 1)  # Thinner line
        
        # Draw iris center (blue) - simplified
        if right_iris != (0, 0):
            cv2.circle(frame, right_iris, 3, (255, 0, 0), -1)  # Smaller circle
        
        # OPTIMIZATION: Skip expensive head pose axes drawing for better FPS
        # Uncomment if needed:
        # if head_pose is not None:
        #     image_points = head_pose['image_points']
        #     nose_tip = tuple(image_points[0].astype(int))
        #     # ... (head pose drawing code)
        
        # Draw gaze direction arrow (simplified)
        if gaze_data['confidence'] > 0.3:
            center_x, center_y = frame.shape[1] // 2, frame.shape[0] // 2
            gaze_x = gaze_data['gaze_x'] * 100
            gaze_y = gaze_data['gaze_y'] * 80
            
            end_x = int(center_x + gaze_x)
            end_y = int(center_y + gaze_y)
            
            cv2.arrowedLine(frame, (center_x, center_y), (end_x, end_y), (0, 255, 255), 2)  # Thinner
        
        # Draw screen coordinates (simplified)
        if gaze_data['confidence'] > 0.3:
            cv2.putText(frame, f"Screen: ({gaze_data['screen_x']}, {gaze_data['screen_y']})", 
                       (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 255), 1)  # Smaller font
            cv2.putText(frame, f"Gaze: ({gaze_data['gaze_x']:.2f}, {gaze_data['gaze_y']:.2f})", 
                       (10, 50), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)


class GestureDetector:
    """Detect eye gestures (blink, wink, etc.) using single eye."""
    
    def __init__(self):
        self.RIGHT_EYE_INDICES = [362, 382, 381, 380, 374, 373, 390, 249, 263, 466, 388, 387, 386, 385, 384, 398]
        self.LEFT_EYE_INDICES = [33, 7, 163, 144, 145, 153, 154, 155, 133, 173, 157, 158, 159, 160, 161, 246]
        
        self.BLINK_THRESHOLD = 0.22
        self.WINK_THRESHOLD = 0.19
        self.GAZE_THRESHOLD = 0.4
        
        self.ear_history = []
        self.left_ear_history = []
        self.right_ear_history = []
        self.history_length = 3  # Smoothing history
        self.last_gesture_time = {}
        self.gesture_cooldown = 1.0  # Reduced cooldown for better responsiveness
        
        # Gesture state tracking
        self.eye_closed_state = {'left': False, 'right': False}
        self.blink_detected = False
        
        self.total_gestures = 0
        self.blink_count = 0
        self.wink_count = 0
        self.gaze_count = 0
        
        logger.info("✅ Gesture Detector initialized")
    
    def calculate_ear(self, eye_points: np.ndarray) -> float:
        """Calculate Eye Aspect Ratio."""
        if len(eye_points) < 6:
            return 0.3
        
        try:
            A = np.linalg.norm(eye_points[1] - eye_points[5])
            B = np.linalg.norm(eye_points[2] - eye_points[4])
            C = np.linalg.norm(eye_points[0] - eye_points[3])
            if C > 0:
                return (A + B) / (2.0 * C)
        except:
            pass
        return 0.3
    
    def detect_gestures(self, landmarks, frame_shape: Tuple[int, int], gaze_data: Dict) -> List[str]:
        """Detect gestures with improved state tracking."""
        current_time = time.time()
        detected = []
        
        # Get both eyes for wink detection
        right_eye = self.get_landmarks(landmarks, self.RIGHT_EYE_INDICES, frame_shape)
        left_eye = self.get_landmarks(landmarks, self.LEFT_EYE_INDICES, frame_shape)
        
        if len(right_eye) > 5 and len(left_eye) > 5:
            right_ear = self.calculate_ear(right_eye)
            left_ear = self.calculate_ear(left_eye)
            
            # Smooth EAR values
            self.left_ear_history.append(left_ear)
            self.right_ear_history.append(right_ear)
            if len(self.left_ear_history) > self.history_length:
                self.left_ear_history.pop(0)
            if len(self.right_ear_history) > self.history_length:
                self.right_ear_history.pop(0)
            
            smooth_left_ear = np.mean(self.left_ear_history)
            smooth_right_ear = np.mean(self.right_ear_history)
            avg_ear = (smooth_left_ear + smooth_right_ear) / 2.0
            
            # Blink detection with state tracking
            both_eyes_closed = avg_ear < self.BLINK_THRESHOLD
            if both_eyes_closed and not self.blink_detected:
                # Eye just closed
                self.blink_detected = True
            elif not both_eyes_closed and self.blink_detected:
                # Eye just opened - blink completed
                if self.is_allowed("blink", current_time):
                    detected.append("blink")
                    self.blink_count += 1
                    self.total_gestures += 1
                    logger.info("🎯 BLINK detected!")
                self.blink_detected = False
            
            # Wink detection with state tracking
            ear_diff = abs(smooth_left_ear - smooth_right_ear)
            left_closed = smooth_left_ear < self.WINK_THRESHOLD
            right_closed = smooth_right_ear < self.WINK_THRESHOLD
            
            if ear_diff > 0.08:
                if left_closed and not right_closed and not self.eye_closed_state['left']:
                    # Left eye just closed
                    if self.is_allowed("left_wink", current_time):
                        detected.append("left_wink")
                        self.wink_count += 1
                        self.total_gestures += 1
                        logger.info("🎯 LEFT WINK detected!")
                    self.eye_closed_state['left'] = True
                elif not left_closed:
                    self.eye_closed_state['left'] = False
                
                if right_closed and not left_closed and not self.eye_closed_state['right']:
                    # Right eye just closed
                    if self.is_allowed("right_wink", current_time):
                        detected.append("right_wink")
                        self.wink_count += 1
                        self.total_gestures += 1
                        logger.info("🎯 RIGHT WINK detected!")
                    self.eye_closed_state['right'] = True
                elif not right_closed:
                    self.eye_closed_state['right'] = False
            
            # Gaze gestures - improved with smoothing
            if gaze_data['confidence'] > 0.3:  # Lowered confidence threshold
                gaze_x = gaze_data['gaze_x']
                gaze_y = gaze_data['gaze_y']
                
                # Use stronger threshold for horizontal gaze
                if abs(gaze_x) > self.GAZE_THRESHOLD:
                    gesture = "look_left" if gaze_x < -self.GAZE_THRESHOLD else "look_right"
                    if self.is_allowed(gesture, current_time):
                        detected.append(gesture)
                        self.gaze_count += 1
                        self.total_gestures += 1
                        logger.info(f"🎯 GAZE {gesture.upper()} detected!")
                
                # Use stronger threshold for vertical gaze
                if abs(gaze_y) > self.GAZE_THRESHOLD:
                    gesture = "look_up" if gaze_y < -self.GAZE_THRESHOLD else "look_down"
                    if self.is_allowed(gesture, current_time):
                        detected.append(gesture)
                        self.gaze_count += 1
                        self.total_gestures += 1
                        logger.info(f"🎯 GAZE {gesture.upper()} detected!")
        
        return detected
    
    def get_landmarks(self, landmarks, indices: List[int], frame_shape: Tuple[int, int]) -> np.ndarray:
        """Extract landmarks."""
        h, w = frame_shape[:2]
        points = []
        for idx in indices:
            if idx < len(landmarks.landmark):
                landmark = landmarks.landmark[idx]
                x = int(landmark.x * w)
                y = int(landmark.y * h)
                points.append([x, y])
        return np.array(points, dtype=np.int32) if points else np.array([])
    
    def is_allowed(self, gesture: str, current_time: float) -> bool:
        """Check if gesture is allowed (cooldown)."""
        last_time = self.last_gesture_time.get(gesture, 0)
        if current_time - last_time > self.gesture_cooldown:
            self.last_gesture_time[gesture] = current_time
            return True
        return False


class ActionHandler:
    """Handle system actions based on gestures."""
    
    def __init__(self):
        self.action_count = 0
        self.gesture_actions = {
            "blink": "screenshot",
            "look_left": "volume_down",
            "look_right": "volume_up",
            "look_up": "scroll_up",
            "look_down": "scroll_down",
            "left_wink": "copy",
            "right_wink": "paste"
        }
        logger.info("✅ Action Handler initialized")
    
    def execute_action(self, action_name: str) -> bool:
        """Execute system action."""
        try:
            if action_name == "screenshot":
                filename = f"gesture_screenshot_{int(time.time())}.png"
                pyautogui.screenshot(filename)
                logger.info(f"📸 Screenshot: {filename}")
                return True
            
            elif action_name == "volume_up":
                try:
                    subprocess.run(['pactl', 'set-sink-volume', '@DEFAULT_SINK@', '+10%'], 
                                 check=True, timeout=2)
                except:
                    try:
                        subprocess.run(['amixer', 'set', 'Master', '10%+'], check=True, timeout=2)
                    except:
                        pyautogui.press('volumeup')
                logger.info("🔊 Volume Up")
                return True
            
            elif action_name == "volume_down":
                try:
                    subprocess.run(['pactl', 'set-sink-volume', '@DEFAULT_SINK@', '-10%'], 
                                 check=True, timeout=2)
                except:
                    try:
                        subprocess.run(['amixer', 'set', 'Master', '10%-'], check=True, timeout=2)
                    except:
                        pyautogui.press('volumedown')
                logger.info("🔉 Volume Down")
                return True
            
            elif action_name == "scroll_up":
                pyautogui.scroll(3)
                logger.info("⬆️ Scroll Up")
                return True
            
            elif action_name == "scroll_down":
                pyautogui.scroll(-3)
                logger.info("⬇️ Scroll Down")
                return True
            
            elif action_name == "copy":
                pyautogui.hotkey('ctrl', 'c')
                logger.info("📋 Copy")
                return True
            
            elif action_name == "paste":
                pyautogui.hotkey('ctrl', 'v')
                logger.info("📄 Paste")
                return True
            
            self.action_count += 1
            return True
        except Exception as e:
            logger.error(f"❌ Action failed: {action_name} - {e}")
            return False


class MantraEye3DApp:
    """Main application for 3D single eye tracking."""
    
    def __init__(self, esp32_url: str = "http://10.79.92.209"):
        self.esp32_stream = ESP32CameraStream(esp32_url)
        self.tracker = SingleEye3DTracker()
        self.gesture_detector = GestureDetector()
        self.action_handler = ActionHandler()
        
        self.cursor_enabled = True
        self.cursor_smoothing = 0.7
        self.last_cursor_pos = None
        
        # Frame skipping for processing (process every Nth frame)
        self.frame_skip = 0  # Process every frame initially
        self.frame_skip_counter = 0
        
        # Cursor update throttling
        self.cursor_update_counter = 0
        self.cursor_update_interval = 2  # Update cursor every Nth frame
        
        self.frame_count = 0
        self.last_fps_time = time.time()
        self.current_fps = 0.0
        
        # Last processed results for frame skipping
        self.last_results = None
        self.last_gaze_data = {'gaze_x': 0.0, 'gaze_y': 0.0, 'confidence': 0.0, 'screen_x': 0, 'screen_y': 0}
        self.last_landmarks = None
        
        logger.info("✅ MANTRAEYE 3D Application initialized (OPTIMIZED)")
    
    def update_cursor(self, gaze_data: Dict):
        """Update cursor position based on gaze."""
        if not self.cursor_enabled or gaze_data['confidence'] < 0.3:
            return
        
        screen_x = gaze_data['screen_x']
        screen_y = gaze_data['screen_y']
        
        # Smooth cursor movement
        if self.last_cursor_pos:
            screen_x = int(self.cursor_smoothing * screen_x + (1 - self.cursor_smoothing) * self.last_cursor_pos[0])
            screen_y = int(self.cursor_smoothing * screen_y + (1 - self.cursor_smoothing) * self.last_cursor_pos[1])
        
        # Clamp to screen bounds
        screen_x = max(0, min(screen_x, self.tracker.screen_width - 1))
        screen_y = max(0, min(screen_y, self.tracker.screen_height - 1))
        
        # Move cursor
        pyautogui.moveTo(screen_x, screen_y, duration=0.05)
        self.last_cursor_pos = (screen_x, screen_y)
    
    def run(self):
        """Run the application."""
        print("🔮 MANTRAEYE - 3D Single Eye Tracking")
        print("=" * 60)
        print("📹 Connecting to ESP32-CAM...")
        print("👁️ Using RIGHT EYE ONLY for tracking")
        print("🖱️ Cursor control enabled")
        print("=" * 60)
        
        # Start ESP32 stream
        if not self.esp32_stream.start():
            print("❌ Failed to start ESP32-CAM stream")
            print("💡 Please check:")
            print("   1. ESP32-CAM is powered on")
            print("   2. IP address is correct")
            print("   3. Both devices on same WiFi")
            print("   4. Try: python test_esp32_connection.py")
            return
        
        time.sleep(2)  # Wait for stream to initialize
        
        print("✅ Stream connected!")
        print("🎮 Controls:")
        print("  'q' - Quit")
        print("  'c' - Toggle cursor control")
        print("  'r' - Reset statistics")
        print("  's' - Save calibration point (look at cursor, press 's')")
        print("=" * 60)
        
        try:
            while True:
                ret, frame = self.esp32_stream.read()
                if not ret or frame is None:
                    time.sleep(0.005)  # Very short sleep for faster retry
                    continue
                
                # OPTIMIZATION: Skip MediaPipe processing every other frame for 2x speed
                self.frame_skip_counter += 1
                should_process = (self.frame_skip_counter % 2 == 0) or (self.last_results is None)
                
                if should_process:
                    # Process frame - get gaze data and landmarks together
                    rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                    results = self.tracker.face_mesh.process(rgb_frame)
                    processed_frame, gaze_data, landmarks = self.tracker.process_frame(frame, results)
                    
                    # Store results for skipping
                    self.last_results = results
                    self.last_gaze_data = gaze_data
                    self.last_landmarks = landmarks
                else:
                    # Reuse last results - just update visualization without processing
                    processed_frame = frame.copy()
                    gaze_data = self.last_gaze_data
                    landmarks = self.last_landmarks
                    
                    # Draw visualization with last known data (simplified)
                    # Just show the frame without expensive processing
                
                # Detect gestures using landmarks (only when we have fresh data)
                if landmarks is not None and should_process:
                    gestures = self.gesture_detector.detect_gestures(landmarks, frame.shape, gaze_data)
                    
                    # Execute actions
                    for gesture in gestures:
                        action = self.action_handler.gesture_actions.get(gesture)
                        if action:
                            self.action_handler.execute_action(action)
                
                # Update cursor (throttled for performance)
                if self.cursor_enabled:
                    self.cursor_update_counter += 1
                    if self.cursor_update_counter >= self.cursor_update_interval:
                        self.update_cursor(gaze_data)
                        self.cursor_update_counter = 0
                
                # Draw status
                self.draw_status(processed_frame, gaze_data)
                
                # Calculate FPS
                self.frame_count += 1
                current_time = time.time()
                if current_time - self.last_fps_time > 1.0:
                    self.current_fps = self.frame_count / (current_time - self.last_fps_time)
                    self.frame_count = 0
                    self.last_fps_time = current_time
                
                # Display (use waitKey(1) for non-blocking)
                cv2.imshow('MANTRAEYE - 3D Single Eye Tracking', processed_frame)
                
                # Handle keys
                key = cv2.waitKey(1) & 0xFF
                if key == ord('q'):
                    break
                elif key == ord('c'):
                    self.cursor_enabled = not self.cursor_enabled
                    logger.info(f"🖱️ Cursor control: {'ENABLED' if self.cursor_enabled else 'DISABLED'}")
                elif key == ord('r'):
                    self.gesture_detector.total_gestures = 0
                    self.gesture_detector.blink_count = 0
                    self.gesture_detector.wink_count = 0
                    self.gesture_detector.gaze_count = 0
                    self.action_handler.action_count = 0
                    logger.info("🔄 Statistics reset")
                elif key == ord('s'):
                    # Save calibration point
                    if gaze_data['confidence'] > 0.3:
                        mouse_x, mouse_y = pyautogui.position()
                        self.tracker.add_calibration_point(
                            gaze_data['gaze_x'], gaze_data['gaze_y'],
                            mouse_x, mouse_y
                        )
                        self.tracker.save_calibration()
        
        except KeyboardInterrupt:
            logger.info("👋 Interrupted by user")
        finally:
            self.cleanup()
    
    def draw_status(self, frame: np.ndarray, gaze_data: Dict):
        """Draw status information."""
        # FPS
        cv2.putText(frame, f"FPS: {self.current_fps:.1f}", 
                   (frame.shape[1] - 150, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
        
        # Statistics
        stats = [
            f"TOTAL GESTURES: {self.gesture_detector.total_gestures}",
            f"TOTAL ACTIONS: {self.action_handler.action_count}",
            f"BLINKS: {self.gesture_detector.blink_count}",
            f"GAZES: {self.gesture_detector.gaze_count}",
            f"WINKS: {self.gesture_detector.wink_count}"
        ]
        
        y_offset = 60
        for stat in stats:
            color = (0, 255, 255) if "TOTAL" in stat else (255, 255, 255)
            cv2.putText(frame, stat, (frame.shape[1] - 250, y_offset), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 2)
            y_offset += 20
        
        # Cursor status
        cursor_status = "ENABLED" if self.cursor_enabled else "DISABLED"
        color = (0, 255, 0) if self.cursor_enabled else (0, 0, 255)
        cv2.putText(frame, f"CURSOR: {cursor_status}", 
                   (10, frame.shape[0] - 20), cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)
        
        # Instructions
        instructions = [
            "GESTURE CONTROLS:",
            "BLINK -> Screenshot",
            "LOOK LEFT -> Volume Down",
            "LOOK RIGHT -> Volume Up",
            "LOOK UP -> Scroll Up",
            "LOOK DOWN -> Scroll Down",
            "LEFT WINK -> Copy",
            "RIGHT WINK -> Paste",
            "Press 'q' to quit, 'c' to toggle cursor"
        ]
        
        y_start = frame.shape[0] - 200
        for i, instruction in enumerate(instructions):
            color = (255, 255, 0) if i == 0 else (200, 200, 200)
            weight = 2 if i == 0 else 1
            cv2.putText(frame, instruction, (10, y_start + i * 18), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.4, color, weight)
    
    def cleanup(self):
        """Clean up resources."""
        self.esp32_stream.stop()
        cv2.destroyAllWindows()
        logger.info("✅ Cleanup completed")


def main():
    """Main entry point."""
    import sys
    
    esp32_url = "http://10.79.92.209"
    if len(sys.argv) > 1:
        esp32_url = sys.argv[1]
    
    app = MantraEye3DApp(esp32_url)
    app.run()


if __name__ == "__main__":
    main()

