#!/usr/bin/env python3
"""
MANTRAEYE - Fixed Eye Tracking with Gesture Recognition
Robust implementation with comprehensive error handling and debugging.
"""

import cv2
import numpy as np
import mediapipe as mp
import time
import json
import threading
import queue
import websockets
import asyncio
import logging
from typing import Dict, List, Tuple, Optional
import sys
import os

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class RobustEyeTracker:
    """Robust eye tracker with comprehensive error handling."""
    
    def __init__(self):
        """Initialize the robust eye tracker."""
        self.mp_face_mesh = mp.solutions.face_mesh
        self.mp_drawing = mp.solutions.drawing_utils
        self.mp_drawing_styles = mp.solutions.drawing_styles
        
        # Initialize MediaPipe with error handling
        try:
            self.face_mesh = self.mp_face_mesh.FaceMesh(
                max_num_faces=1,
                refine_landmarks=True,
                min_detection_confidence=0.7,
                min_tracking_confidence=0.7
            )
            logger.info("✅ MediaPipe FaceMesh initialized successfully")
        except Exception as e:
            logger.error(f"❌ Failed to initialize MediaPipe: {e}")
            raise
        
        # Eye landmark indices
        self.LEFT_EYE_INDICES = [33, 7, 163, 144, 145, 153, 154, 155, 133, 173, 157, 158, 159, 160, 161, 246]
        self.RIGHT_EYE_INDICES = [362, 382, 381, 380, 374, 373, 390, 249, 263, 466, 388, 387, 386, 385, 384, 398]
        self.LEFT_IRIS_INDICES = [474, 475, 476, 477]
        self.RIGHT_IRIS_INDICES = [469, 470, 471, 472]
        
        # Tracking metrics
        self.frame_count = 0
        self.face_detection_count = 0
        self.last_fps_time = time.time()
        self.fps = 0
        
        # Gesture detection (simplified)
        self.blink_threshold = 0.25
        self.last_blink_time = 0
        self.blink_cooldown = 1.0
        
        # Gaze tracking
        self.gaze_history = []
        self.max_gaze_history = 10
        
    def calculate_eye_aspect_ratio(self, eye_landmarks: np.ndarray) -> float:
        """Calculate Eye Aspect Ratio for blink detection."""
        if len(eye_landmarks) < 6:
            return 0.3
        
        try:
            # Vertical distances
            A = np.linalg.norm(eye_landmarks[1] - eye_landmarks[5])
            B = np.linalg.norm(eye_landmarks[2] - eye_landmarks[4])
            
            # Horizontal distance
            C = np.linalg.norm(eye_landmarks[0] - eye_landmarks[3])
            
            # Calculate EAR
            if C > 0:
                ear = (A + B) / (2.0 * C)
                return ear
        except Exception as e:
            logger.debug(f"EAR calculation error: {e}")
        
        return 0.3
    
    def get_landmarks(self, landmarks, indices: List[int], frame_shape: Tuple[int, int]) -> np.ndarray:
        """Extract landmarks with error handling."""
        height, width = frame_shape[:2]
        points = []
        
        try:
            for idx in indices:
                if idx < len(landmarks.landmark):
                    landmark = landmarks.landmark[idx]
                    x = int(landmark.x * width)
                    y = int(landmark.y * height)
                    # Clamp coordinates to frame bounds
                    x = max(0, min(x, width - 1))
                    y = max(0, min(y, height - 1))
                    points.append([x, y])
        except Exception as e:
            logger.debug(f"Landmark extraction error: {e}")
        
        return np.array(points, dtype=np.int32) if points else np.array([])
    
    def get_iris_center(self, landmarks, iris_indices: List[int], frame_shape: Tuple[int, int]) -> Tuple[int, int]:
        """Calculate iris center with error handling."""
        iris_points = self.get_landmarks(landmarks, iris_indices, frame_shape)
        
        if len(iris_points) > 0:
            try:
                center = np.mean(iris_points, axis=0).astype(int)
                return tuple(center)
            except Exception as e:
                logger.debug(f"Iris center calculation error: {e}")
        
        return (0, 0)
    
    def calculate_gaze_direction(self, left_iris: Tuple[int, int], right_iris: Tuple[int, int], 
                               left_eye: np.ndarray, right_eye: np.ndarray) -> Dict:
        """Calculate gaze direction with error handling."""
        try:
            if len(left_eye) == 0 or len(right_eye) == 0:
                return self._default_gaze_data(left_iris, right_iris)
            
            # Calculate eye centers
            left_center = np.mean(left_eye, axis=0)
            right_center = np.mean(right_eye, axis=0)
            
            # Calculate relative iris positions
            left_rel = np.array(left_iris) - left_center
            right_rel = np.array(right_iris) - right_center
            
            # Average the positions
            avg_rel = (left_rel + right_rel) / 2
            
            # Normalize to -1 to 1 range
            gaze_x = np.clip(avg_rel[0] / 20.0, -1, 1)
            gaze_y = np.clip(avg_rel[1] / 15.0, -1, 1)
            
            # Calculate confidence based on eye detection quality
            eye_distance = np.linalg.norm(left_center - right_center)
            confidence = min(1.0, eye_distance / 50.0)
            
            gaze_data = {
                'gaze_x': float(gaze_x),
                'gaze_y': float(gaze_y),
                'left_iris': left_iris,
                'right_iris': right_iris,
                'confidence': float(confidence),
                'timestamp': time.time()
            }
            
            # Add to history
            self.gaze_history.append(gaze_data)
            if len(self.gaze_history) > self.max_gaze_history:
                self.gaze_history.pop(0)
            
            return gaze_data
            
        except Exception as e:
            logger.debug(f"Gaze calculation error: {e}")
            return self._default_gaze_data(left_iris, right_iris)
    
    def _default_gaze_data(self, left_iris: Tuple[int, int], right_iris: Tuple[int, int]) -> Dict:
        """Return default gaze data when calculation fails."""
        return {
            'gaze_x': 0.0,
            'gaze_y': 0.0,
            'left_iris': left_iris,
            'right_iris': right_iris,
            'confidence': 0.0,
            'timestamp': time.time()
        }
    
    def detect_simple_gestures(self, left_ear: float, right_ear: float, gaze_data: Dict) -> List[str]:
        """Detect simple gestures with high reliability."""
        gestures = []
        current_time = time.time()
        
        try:
            # Blink detection
            avg_ear = (left_ear + right_ear) / 2.0
            if avg_ear < self.blink_threshold:
                if current_time - self.last_blink_time > self.blink_cooldown:
                    gestures.append("blink")
                    self.last_blink_time = current_time
                    logger.info(f"👁️ Blink detected! EAR: {avg_ear:.3f}")
            
            # Simple gaze gestures
            gaze_x = gaze_data.get('gaze_x', 0.0)
            gaze_y = gaze_data.get('gaze_y', 0.0)
            confidence = gaze_data.get('confidence', 0.0)
            
            if confidence > 0.5:  # Only detect if confident
                if abs(gaze_x) > 0.4:
                    direction = "look_left" if gaze_x < -0.4 else "look_right"
                    gestures.append(direction)
                
                if abs(gaze_y) > 0.4:
                    direction = "look_up" if gaze_y < -0.4 else "look_down"
                    gestures.append(direction)
            
        except Exception as e:
            logger.debug(f"Gesture detection error: {e}")
        
        return gestures
    
    def process_frame(self, frame: np.ndarray) -> Tuple[np.ndarray, Optional[Dict], List[str]]:
        """Process frame with comprehensive error handling."""
        self.frame_count += 1
        
        try:
            # Convert to RGB
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            
            # Process with MediaPipe
            results = self.face_mesh.process(rgb_frame)
            
            gaze_data = None
            gestures = []
            
            if results.multi_face_landmarks:
                self.face_detection_count += 1
                face_landmarks = results.multi_face_landmarks[0]
                
                # Extract eye regions
                left_eye = self.get_landmarks(face_landmarks, self.LEFT_EYE_INDICES, frame.shape)
                right_eye = self.get_landmarks(face_landmarks, self.RIGHT_EYE_INDICES, frame.shape)
                
                # Get iris centers
                left_iris = self.get_iris_center(face_landmarks, self.LEFT_IRIS_INDICES, frame.shape)
                right_iris = self.get_iris_center(face_landmarks, self.RIGHT_IRIS_INDICES, frame.shape)
                
                # Calculate metrics
                left_ear = self.calculate_eye_aspect_ratio(left_eye) if len(left_eye) > 5 else 0.3
                right_ear = self.calculate_eye_aspect_ratio(right_eye) if len(right_eye) > 5 else 0.3
                
                # Calculate gaze
                gaze_data = self.calculate_gaze_direction(left_iris, right_iris, left_eye, right_eye)
                
                # Detect gestures
                gestures = self.detect_simple_gestures(left_ear, right_ear, gaze_data)
                
                # Draw visualizations
                self.draw_eye_tracking(frame, left_eye, right_eye, left_iris, right_iris, gaze_data, gestures)
            
            # Draw status information
            self.draw_status_info(frame)
            
            return frame, gaze_data, gestures
            
        except Exception as e:
            logger.error(f"Frame processing error: {e}")
            # Return original frame with error message
            cv2.putText(frame, f"Processing Error: {str(e)[:50]}", (10, 30), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)
            return frame, None, []
    
    def draw_eye_tracking(self, frame: np.ndarray, left_eye: np.ndarray, right_eye: np.ndarray,
                         left_iris: Tuple[int, int], right_iris: Tuple[int, int],
                         gaze_data: Dict, gestures: List[str]):
        """Draw eye tracking visualizations."""
        try:
            # Draw eye contours
            if len(left_eye) > 0:
                cv2.polylines(frame, [left_eye], True, (0, 255, 0), 2)
            if len(right_eye) > 0:
                cv2.polylines(frame, [right_eye], True, (0, 255, 0), 2)
            
            # Draw iris centers
            if left_iris != (0, 0):
                cv2.circle(frame, left_iris, 4, (255, 0, 0), -1)
            if right_iris != (0, 0):
                cv2.circle(frame, right_iris, 4, (255, 0, 0), -1)
            
            # Draw gaze direction
            if gaze_data and gaze_data.get('confidence', 0) > 0.3:
                center_x, center_y = frame.shape[1] // 2, frame.shape[0] // 2
                gaze_x = gaze_data['gaze_x'] * 100
                gaze_y = gaze_data['gaze_y'] * 80
                
                end_x = int(center_x + gaze_x)
                end_y = int(center_y + gaze_y)
                
                cv2.arrowedLine(frame, (center_x, center_y), (end_x, end_y), (0, 0, 255), 3)
            
            # Display detected gestures
            if gestures:
                y_offset = 120
                for gesture in gestures[-3:]:  # Show last 3 gestures
                    cv2.putText(frame, f"Gesture: {gesture}", (10, y_offset), 
                               cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
                    y_offset += 30
                    
        except Exception as e:
            logger.debug(f"Drawing error: {e}")
    
    def draw_status_info(self, frame: np.ndarray):
        """Draw status information on frame."""
        try:
            # Calculate FPS
            current_time = time.time()
            if current_time - self.last_fps_time > 1.0:
                self.fps = self.frame_count / (current_time - self.last_fps_time)
                self.frame_count = 0
                self.last_fps_time = current_time
            
            # Detection rate
            detection_rate = 0
            if self.frame_count > 0:
                detection_rate = (self.face_detection_count / (self.frame_count + self.face_detection_count)) * 100
            
            # Status text
            status_lines = [
                f"FPS: {self.fps:.1f}",
                f"Faces: {self.face_detection_count}",
                f"Detection: {detection_rate:.1f}%"
            ]
            
            for i, line in enumerate(status_lines):
                y_pos = 30 + (i * 25)
                cv2.putText(frame, line, (10, y_pos), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
                           
        except Exception as e:
            logger.debug(f"Status drawing error: {e}")

class MantraEyeApp:
    """Main application with robust error handling."""
    
    def __init__(self):
        """Initialize the application."""
        self.eye_tracker = RobustEyeTracker()
        self.camera = None
        self.is_running = False
        self.camera_id = 0
        self.camera_backend = cv2.CAP_V4L2
        
    def find_working_camera(self) -> Tuple[bool, int, int]:
        """Find a working camera configuration."""
        logger.info("🔍 Searching for working camera...")
        
        # Try different camera indices and backends
        for camera_id in range(3):
            for backend in [cv2.CAP_V4L2, cv2.CAP_ANY]:
                try:
                    logger.info(f"Testing camera {camera_id} with backend {backend}")
                    cap = cv2.VideoCapture(camera_id, backend)
                    
                    if not cap.isOpened():
                        cap.release()
                        continue
                    
                    # Test frame capture
                    ret, frame = cap.read()
                    if ret and frame is not None:
                        logger.info(f"✅ Found working camera: {camera_id}, backend: {backend}")
                        cap.release()
                        return True, camera_id, backend
                    
                    cap.release()
                    
                except Exception as e:
                    logger.debug(f"Camera {camera_id} backend {backend} error: {e}")
                    continue
        
        logger.error("❌ No working camera found")
        return False, 0, cv2.CAP_ANY
    
    def initialize_camera(self) -> bool:
        """Initialize camera with robust error handling."""
        # Find working camera first
        success, camera_id, backend = self.find_working_camera()
        if not success:
            return False
        
        self.camera_id = camera_id
        self.camera_backend = backend
        
        try:
            self.camera = cv2.VideoCapture(camera_id, backend)
            
            if not self.camera.isOpened():
                logger.error(f"❌ Failed to open camera {camera_id}")
                return False
            
            # Set camera properties with error handling
            try:
                self.camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
                self.camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
                self.camera.set(cv2.CAP_PROP_FPS, 30)
                self.camera.set(cv2.CAP_PROP_BUFFERSIZE, 1)  # Reduce buffer for lower latency
            except Exception as e:
                logger.warning(f"⚠️ Could not set camera properties: {e}")
            
            # Test frame capture
            ret, test_frame = self.camera.read()
            if not ret or test_frame is None:
                logger.error("❌ Camera opened but cannot read frames")
                self.camera.release()
                return False
            
            logger.info(f"✅ Camera {camera_id} initialized successfully: {test_frame.shape}")
            return True
            
        except Exception as e:
            logger.error(f"❌ Camera initialization error: {e}")
            return False
    
    def run_camera_loop(self):
        """Main camera processing loop with error recovery."""
        if not self.initialize_camera():
            logger.error("❌ Cannot initialize camera. Exiting.")
            return
        
        logger.info("🚀 Starting camera loop...")
        logger.info("Controls: 'q' = quit, 's' = save frame, 'r' = reset stats")
        
        consecutive_failures = 0
        max_failures = 10
        
        while self.is_running:
            try:
                ret, frame = self.camera.read()
                
                if not ret or frame is None:
                    consecutive_failures += 1
                    logger.warning(f"⚠️ Frame read failed ({consecutive_failures}/{max_failures})")
                    
                    if consecutive_failures >= max_failures:
                        logger.error("❌ Too many consecutive frame failures. Attempting camera restart...")
                        self.camera.release()
                        time.sleep(1)
                        if not self.initialize_camera():
                            logger.error("❌ Camera restart failed. Exiting.")
                            break
                        consecutive_failures = 0
                    continue
                
                consecutive_failures = 0  # Reset on successful frame
                
                # Process frame
                processed_frame, gaze_data, gestures = self.eye_tracker.process_frame(frame)
                
                # Display frame
                cv2.imshow('MANTRAEYE - Fixed Eye Tracking', processed_frame)
                
                # Handle key presses
                key = cv2.waitKey(1) & 0xFF
                if key == ord('q'):
                    logger.info("👋 Quit requested by user")
                    break
                elif key == ord('s'):
                    filename = f"mantraeye_frame_{int(time.time())}.jpg"
                    cv2.imwrite(filename, processed_frame)
                    logger.info(f"📸 Saved frame: {filename}")
                elif key == ord('r'):
                    self.eye_tracker.face_detection_count = 0
                    self.eye_tracker.frame_count = 0
                    logger.info("🔄 Statistics reset")
                
            except KeyboardInterrupt:
                logger.info("👋 Interrupted by user")
                break
            except Exception as e:
                logger.error(f"❌ Loop error: {e}")
                time.sleep(0.1)  # Brief pause before continuing
        
        self.cleanup()
    
    def cleanup(self):
        """Clean up resources."""
        logger.info("🧹 Cleaning up...")
        self.is_running = False
        
        if self.camera:
            self.camera.release()
        
        cv2.destroyAllWindows()
        logger.info("✅ Cleanup completed")
    
    def run(self):
        """Run the application."""
        logger.info("🔮 Starting MANTRAEYE - Fixed Eye Tracking System")
        logger.info("=" * 60)
        
        self.is_running = True
        
        try:
            self.run_camera_loop()
        except KeyboardInterrupt:
            logger.info("👋 Application interrupted by user")
        except Exception as e:
            logger.error(f"❌ Application error: {e}")
        finally:
            self.cleanup()

def main():
    """Main entry point."""
    print("🔮 MANTRAEYE - Fixed Eye Tracking with Gesture Recognition")
    print("=" * 70)
    print("🎯 This version includes:")
    print("  • Robust camera detection and initialization")
    print("  • Comprehensive error handling and recovery")
    print("  • Real-time eye tracking and basic gesture detection")
    print("  • Performance monitoring and debugging info")
    print("=" * 70)
    print("📋 Controls:")
    print("  'q' - Quit application")
    print("  's' - Save current frame")
    print("  'r' - Reset statistics")
    print("=" * 70)
    
    app = MantraEyeApp()
    app.run()

if __name__ == "__main__":
    main()
