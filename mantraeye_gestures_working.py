#!/usr/bin/env python3
"""
MANTRAEYE - Enhanced Gesture Recognition
Focus on making gestures work reliably with clear visual feedback.
"""

import cv2
import numpy as np
import mediapipe as mp
import time
import logging
from typing import Dict, List, Tuple, Optional
import math

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class EnhancedGestureTracker:
    """Enhanced gesture tracker with reliable detection."""
    
    def __init__(self):
        """Initialize the enhanced gesture tracker."""
        self.mp_face_mesh = mp.solutions.face_mesh
        self.mp_drawing = mp.solutions.drawing_utils
        
        # Initialize MediaPipe
        self.face_mesh = self.mp_face_mesh.FaceMesh(
            max_num_faces=1,
            refine_landmarks=True,
            min_detection_confidence=0.7,
            min_tracking_confidence=0.7
        )
        
        # Eye landmark indices (key points for reliable detection)
        self.LEFT_EYE_INDICES = [33, 7, 163, 144, 145, 153, 154, 155, 133, 173, 157, 158, 159, 160, 161, 246]
        self.RIGHT_EYE_INDICES = [362, 382, 381, 380, 374, 373, 390, 249, 263, 466, 388, 387, 386, 385, 384, 398]
        self.LEFT_IRIS_INDICES = [474, 475, 476, 477]
        self.RIGHT_IRIS_INDICES = [469, 470, 471, 472]
        
        # Gesture detection parameters (tuned for reliability)
        self.BLINK_THRESHOLD = 0.21  # Lower = more sensitive
        self.GAZE_THRESHOLD = 0.3    # Gaze direction sensitivity
        self.WINK_THRESHOLD = 0.18   # Wink detection threshold
        
        # Gesture state tracking
        self.gesture_history = []
        self.last_gesture_time = {}
        self.gesture_cooldown = 0.8  # Seconds between same gesture
        
        # Eye tracking state
        self.left_ear_history = []
        self.right_ear_history = []
        self.gaze_history = []
        self.history_length = 5
        
        # Performance tracking
        self.frame_count = 0
        self.gesture_count = 0
        self.last_fps_time = time.time()
        
        logger.info("✅ Enhanced Gesture Tracker initialized")
        logger.info(f"📊 Thresholds: Blink={self.BLINK_THRESHOLD}, Gaze={self.GAZE_THRESHOLD}, Wink={self.WINK_THRESHOLD}")
    
    def get_landmarks(self, landmarks, indices: List[int], frame_shape: Tuple[int, int]) -> np.ndarray:
        """Extract landmarks with bounds checking."""
        height, width = frame_shape[:2]
        points = []
        
        for idx in indices:
            if idx < len(landmarks.landmark):
                landmark = landmarks.landmark[idx]
                x = int(landmark.x * width)
                y = int(landmark.y * height)
                x = max(0, min(x, width - 1))
                y = max(0, min(y, height - 1))
                points.append([x, y])
        
        return np.array(points, dtype=np.int32) if points else np.array([])
    
    def calculate_eye_aspect_ratio(self, eye_landmarks: np.ndarray) -> float:
        """Calculate Eye Aspect Ratio with enhanced accuracy."""
        if len(eye_landmarks) < 6:
            return 0.3
        
        try:
            # Use more points for better accuracy
            if len(eye_landmarks) >= 16:
                # Vertical distances (multiple points)
                A = np.linalg.norm(eye_landmarks[1] - eye_landmarks[5])
                B = np.linalg.norm(eye_landmarks[2] - eye_landmarks[4])
                C_dist = np.linalg.norm(eye_landmarks[3] - eye_landmarks[6]) if len(eye_landmarks) > 6 else 0
                
                # Horizontal distance
                C = np.linalg.norm(eye_landmarks[0] - eye_landmarks[3])
                
                # Enhanced EAR calculation
                if C > 0:
                    ear = (A + B + C_dist) / (3.0 * C) if C_dist > 0 else (A + B) / (2.0 * C)
                    return max(0.0, min(1.0, ear))  # Clamp to valid range
            else:
                # Fallback for fewer points
                A = np.linalg.norm(eye_landmarks[1] - eye_landmarks[5])
                B = np.linalg.norm(eye_landmarks[2] - eye_landmarks[4])
                C = np.linalg.norm(eye_landmarks[0] - eye_landmarks[3])
                
                if C > 0:
                    ear = (A + B) / (2.0 * C)
                    return max(0.0, min(1.0, ear))
        except Exception as e:
            logger.debug(f"EAR calculation error: {e}")
        
        return 0.3
    
    def get_iris_center(self, landmarks, iris_indices: List[int], frame_shape: Tuple[int, int]) -> Tuple[int, int]:
        """Calculate iris center with error handling."""
        iris_points = self.get_landmarks(landmarks, iris_indices, frame_shape)
        
        if len(iris_points) > 0:
            center = np.mean(iris_points, axis=0).astype(int)
            return tuple(center)
        
        return (0, 0)
    
    def calculate_gaze_direction(self, left_iris: Tuple[int, int], right_iris: Tuple[int, int], 
                               left_eye: np.ndarray, right_eye: np.ndarray) -> Dict:
        """Calculate gaze direction with enhanced accuracy."""
        try:
            if len(left_eye) == 0 or len(right_eye) == 0:
                return {'gaze_x': 0.0, 'gaze_y': 0.0, 'confidence': 0.0}
            
            # Calculate eye centers
            left_center = np.mean(left_eye, axis=0)
            right_center = np.mean(right_eye, axis=0)
            
            # Calculate relative iris positions
            left_rel = np.array(left_iris) - left_center
            right_rel = np.array(right_iris) - right_center
            
            # Average the positions
            avg_rel = (left_rel + right_rel) / 2
            
            # Calculate eye width for normalization
            eye_width = np.linalg.norm(left_center - right_center)
            
            # Normalize gaze direction
            if eye_width > 0:
                gaze_x = avg_rel[0] / (eye_width * 0.3)  # Horizontal sensitivity
                gaze_y = avg_rel[1] / (eye_width * 0.2)  # Vertical sensitivity
            else:
                gaze_x = gaze_y = 0.0
            
            # Clamp values
            gaze_x = max(-1.0, min(1.0, gaze_x))
            gaze_y = max(-1.0, min(1.0, gaze_y))
            
            # Calculate confidence
            confidence = min(1.0, eye_width / 60.0)
            
            gaze_data = {
                'gaze_x': float(gaze_x),
                'gaze_y': float(gaze_y),
                'confidence': float(confidence),
                'eye_width': float(eye_width)
            }
            
            # Add to history for smoothing
            self.gaze_history.append(gaze_data)
            if len(self.gaze_history) > self.history_length:
                self.gaze_history.pop(0)
            
            return gaze_data
            
        except Exception as e:
            logger.debug(f"Gaze calculation error: {e}")
            return {'gaze_x': 0.0, 'gaze_y': 0.0, 'confidence': 0.0}
    
    def smooth_ear_values(self, left_ear: float, right_ear: float) -> Tuple[float, float]:
        """Smooth EAR values using history."""
        self.left_ear_history.append(left_ear)
        self.right_ear_history.append(right_ear)
        
        if len(self.left_ear_history) > self.history_length:
            self.left_ear_history.pop(0)
        if len(self.right_ear_history) > self.history_length:
            self.right_ear_history.pop(0)
        
        # Calculate smoothed values
        smooth_left = np.mean(self.left_ear_history)
        smooth_right = np.mean(self.right_ear_history)
        
        return smooth_left, smooth_right
    
    def detect_blink(self, left_ear: float, right_ear: float) -> bool:
        """Detect blink gesture with enhanced reliability."""
        avg_ear = (left_ear + right_ear) / 2.0
        
        # Check if both eyes are closed
        blink_detected = (avg_ear < self.BLINK_THRESHOLD and 
                         left_ear < self.BLINK_THRESHOLD + 0.05 and 
                         right_ear < self.BLINK_THRESHOLD + 0.05)
        
        return blink_detected
    
    def detect_wink(self, left_ear: float, right_ear: float) -> Optional[str]:
        """Detect wink gestures."""
        ear_diff = abs(left_ear - right_ear)
        
        # Require significant difference between eyes
        if ear_diff > 0.08:
            if left_ear < self.WINK_THRESHOLD and right_ear > self.BLINK_THRESHOLD:
                return "left_wink"
            elif right_ear < self.WINK_THRESHOLD and left_ear > self.BLINK_THRESHOLD:
                return "right_wink"
        
        return None
    
    def detect_gaze_gesture(self, gaze_data: Dict) -> Optional[str]:
        """Detect gaze-based gestures."""
        if gaze_data['confidence'] < 0.4:
            return None
        
        gaze_x = gaze_data['gaze_x']
        gaze_y = gaze_data['gaze_y']
        
        # Check for strong gaze in any direction
        if abs(gaze_x) > self.GAZE_THRESHOLD:
            return "look_left" if gaze_x < -self.GAZE_THRESHOLD else "look_right"
        elif abs(gaze_y) > self.GAZE_THRESHOLD:
            return "look_up" if gaze_y < -self.GAZE_THRESHOLD else "look_down"
        
        return None
    
    def is_gesture_allowed(self, gesture_name: str) -> bool:
        """Check if gesture is allowed (cooldown check)."""
        current_time = time.time()
        last_time = self.last_gesture_time.get(gesture_name, 0)
        
        return current_time - last_time > self.gesture_cooldown
    
    def register_gesture(self, gesture_name: str):
        """Register a detected gesture."""
        current_time = time.time()
        self.last_gesture_time[gesture_name] = current_time
        self.gesture_count += 1
        
        # Add to history
        self.gesture_history.append({
            'gesture': gesture_name,
            'timestamp': current_time
        })
        
        # Limit history size
        if len(self.gesture_history) > 20:
            self.gesture_history.pop(0)
        
        logger.info(f"🎯 GESTURE DETECTED: {gesture_name.upper()}")
    
    def process_frame(self, frame: np.ndarray) -> Tuple[np.ndarray, List[str]]:
        """Process frame and detect gestures."""
        self.frame_count += 1
        detected_gestures = []
        
        try:
            # Convert to RGB
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            results = self.face_mesh.process(rgb_frame)
            
            if results.multi_face_landmarks:
                face_landmarks = results.multi_face_landmarks[0]
                
                # Extract eye regions
                left_eye = self.get_landmarks(face_landmarks, self.LEFT_EYE_INDICES, frame.shape)
                right_eye = self.get_landmarks(face_landmarks, self.RIGHT_EYE_INDICES, frame.shape)
                
                if len(left_eye) > 5 and len(right_eye) > 5:
                    # Calculate EAR values
                    left_ear = self.calculate_eye_aspect_ratio(left_eye)
                    right_ear = self.calculate_eye_aspect_ratio(right_eye)
                    
                    # Smooth the values
                    smooth_left_ear, smooth_right_ear = self.smooth_ear_values(left_ear, right_ear)
                    
                    # Get iris centers
                    left_iris = self.get_iris_center(face_landmarks, self.LEFT_IRIS_INDICES, frame.shape)
                    right_iris = self.get_iris_center(face_landmarks, self.RIGHT_IRIS_INDICES, frame.shape)
                    
                    # Calculate gaze
                    gaze_data = self.calculate_gaze_direction(left_iris, right_iris, left_eye, right_eye)
                    
                    # Detect gestures
                    # 1. Blink detection
                    if self.detect_blink(smooth_left_ear, smooth_right_ear):
                        if self.is_gesture_allowed("blink"):
                            detected_gestures.append("blink")
                            self.register_gesture("blink")
                    
                    # 2. Wink detection
                    wink_type = self.detect_wink(smooth_left_ear, smooth_right_ear)
                    if wink_type and self.is_gesture_allowed(wink_type):
                        detected_gestures.append(wink_type)
                        self.register_gesture(wink_type)
                    
                    # 3. Gaze gesture detection
                    gaze_gesture = self.detect_gaze_gesture(gaze_data)
                    if gaze_gesture and self.is_gesture_allowed(gaze_gesture):
                        detected_gestures.append(gaze_gesture)
                        self.register_gesture(gaze_gesture)
                    
                    # Draw visualizations
                    self.draw_enhanced_visualization(frame, left_eye, right_eye, left_iris, right_iris,
                                                   smooth_left_ear, smooth_right_ear, gaze_data, detected_gestures)
            
            # Draw status and instructions
            self.draw_status_and_instructions(frame, detected_gestures)
            
        except Exception as e:
            logger.error(f"Frame processing error: {e}")
            cv2.putText(frame, f"Error: {str(e)[:30]}", (10, 30), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)
        
        return frame, detected_gestures
    
    def draw_enhanced_visualization(self, frame: np.ndarray, left_eye: np.ndarray, right_eye: np.ndarray,
                                  left_iris: Tuple[int, int], right_iris: Tuple[int, int],
                                  left_ear: float, right_ear: float, gaze_data: Dict, gestures: List[str]):
        """Draw enhanced visualization with gesture feedback."""
        
        # Draw eye contours with color coding
        left_color = (0, 255, 0) if left_ear > self.BLINK_THRESHOLD else (0, 0, 255)
        right_color = (0, 255, 0) if right_ear > self.BLINK_THRESHOLD else (0, 0, 255)
        
        if len(left_eye) > 0:
            cv2.polylines(frame, [left_eye], True, left_color, 2)
        if len(right_eye) > 0:
            cv2.polylines(frame, [right_eye], True, right_color, 2)
        
        # Draw iris centers
        if left_iris != (0, 0):
            cv2.circle(frame, left_iris, 4, (255, 0, 0), -1)
        if right_iris != (0, 0):
            cv2.circle(frame, right_iris, 4, (255, 0, 0), -1)
        
        # Draw gaze direction arrow
        if gaze_data['confidence'] > 0.3:
            center_x, center_y = frame.shape[1] // 2, frame.shape[0] // 2
            gaze_x = gaze_data['gaze_x'] * 120
            gaze_y = gaze_data['gaze_y'] * 80
            
            end_x = int(center_x + gaze_x)
            end_y = int(center_y + gaze_y)
            
            # Color based on gaze strength
            strength = max(abs(gaze_data['gaze_x']), abs(gaze_data['gaze_y']))
            if strength > self.GAZE_THRESHOLD:
                arrow_color = (0, 255, 255)  # Yellow for strong gaze
                thickness = 4
            else:
                arrow_color = (0, 0, 255)    # Red for normal gaze
                thickness = 2
            
            cv2.arrowedLine(frame, (center_x, center_y), (end_x, end_y), arrow_color, thickness)
        
        # Draw EAR values
        cv2.putText(frame, f"L_EAR: {left_ear:.3f}", (10, 100), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, left_color, 2)
        cv2.putText(frame, f"R_EAR: {right_ear:.3f}", (10, 125), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, right_color, 2)
        
        # Draw gaze values
        cv2.putText(frame, f"Gaze: ({gaze_data['gaze_x']:.2f}, {gaze_data['gaze_y']:.2f})", 
                   (10, 150), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
        cv2.putText(frame, f"Confidence: {gaze_data['confidence']:.2f}", 
                   (10, 175), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
    
    def draw_status_and_instructions(self, frame: np.ndarray, current_gestures: List[str]):
        """Draw status information and instructions."""
        
        # Calculate FPS
        current_time = time.time()
        if current_time - self.last_fps_time > 1.0:
            fps = self.frame_count / (current_time - self.last_fps_time)
            self.frame_count = 0
            self.last_fps_time = current_time
            self.current_fps = fps
        
        # Status information
        cv2.putText(frame, f"FPS: {getattr(self, 'current_fps', 0):.1f}", 
                   (frame.shape[1] - 150, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
        cv2.putText(frame, f"Gestures: {self.gesture_count}", 
                   (frame.shape[1] - 150, 55), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
        
        # Current gestures (large, prominent display)
        if current_gestures:
            y_offset = 200
            for gesture in current_gestures:
                cv2.putText(frame, f">>> {gesture.upper()} <<<", (10, y_offset), 
                           cv2.FONT_HERSHEY_SIMPLEX, 1.2, (0, 255, 255), 3)
                y_offset += 40
        
        # Recent gesture history
        if len(self.gesture_history) > 0:
            recent_gestures = self.gesture_history[-3:]  # Last 3 gestures
            y_offset = 300
            cv2.putText(frame, "Recent Gestures:", (10, y_offset), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (200, 200, 200), 2)
            y_offset += 25
            
            for gesture_info in recent_gestures:
                time_ago = current_time - gesture_info['timestamp']
                cv2.putText(frame, f"  {gesture_info['gesture']} ({time_ago:.1f}s ago)", 
                           (10, y_offset), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (150, 150, 150), 1)
                y_offset += 20
        
        # Instructions
        instructions = [
            "GESTURE INSTRUCTIONS:",
            "• BLINK both eyes quickly",
            "• WINK left or right eye", 
            "• LOOK strongly left/right/up/down",
            "• Keep face 50-70cm from camera",
            "• Ensure good lighting"
        ]
        
        y_start = frame.shape[0] - 150
        for i, instruction in enumerate(instructions):
            color = (255, 255, 0) if i == 0 else (200, 200, 200)
            weight = 2 if i == 0 else 1
            cv2.putText(frame, instruction, (10, y_start + i * 20), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, weight)

class GestureApp:
    """Main application for gesture recognition."""
    
    def __init__(self):
        """Initialize the application."""
        self.tracker = EnhancedGestureTracker()
        self.camera = None
        self.is_running = False
    
    def initialize_camera(self) -> bool:
        """Initialize camera with robust detection."""
        logger.info("🔍 Initializing camera...")
        
        for camera_id in range(3):
            for backend in [cv2.CAP_V4L2, cv2.CAP_ANY]:
                try:
                    cap = cv2.VideoCapture(camera_id, backend)
                    if cap.isOpened():
                        ret, frame = cap.read()
                        if ret and frame is not None:
                            self.camera = cap
                            self.camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
                            self.camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
                            self.camera.set(cv2.CAP_PROP_FPS, 30)
                            logger.info(f"✅ Camera {camera_id} initialized successfully")
                            return True
                    cap.release()
                except Exception as e:
                    logger.debug(f"Camera {camera_id} backend {backend} failed: {e}")
        
        logger.error("❌ No working camera found")
        return False
    
    def run(self):
        """Run the gesture recognition application."""
        logger.info("🚀 Starting MANTRAEYE Enhanced Gesture Recognition")
        
        if not self.initialize_camera():
            return
        
        self.is_running = True
        logger.info("📹 Camera started. Try the gestures!")
        logger.info("🎯 Controls: 'q' = quit, 'r' = reset stats, 's' = save frame")
        
        try:
            while self.is_running:
                ret, frame = self.camera.read()
                if not ret:
                    logger.warning("⚠️ Failed to read frame")
                    continue
                
                # Process frame and detect gestures
                processed_frame, gestures = self.tracker.process_frame(frame)
                
                # Display frame
                cv2.imshow('MANTRAEYE - Enhanced Gesture Recognition', processed_frame)
                
                # Handle key presses
                key = cv2.waitKey(1) & 0xFF
                if key == ord('q'):
                    break
                elif key == ord('r'):
                    self.tracker.gesture_count = 0
                    self.tracker.gesture_history = []
                    logger.info("🔄 Statistics reset")
                elif key == ord('s'):
                    filename = f"gesture_frame_{int(time.time())}.jpg"
                    cv2.imwrite(filename, processed_frame)
                    logger.info(f"📸 Saved: {filename}")
        
        except KeyboardInterrupt:
            logger.info("👋 Interrupted by user")
        finally:
            self.cleanup()
    
    def cleanup(self):
        """Clean up resources."""
        self.is_running = False
        if self.camera:
            self.camera.release()
        cv2.destroyAllWindows()
        logger.info("✅ Cleanup completed")

def main():
    """Main entry point."""
    print("🔮 MANTRAEYE - Enhanced Gesture Recognition")
    print("=" * 60)
    print("🎯 This version focuses on making gestures work reliably!")
    print("📊 Features:")
    print("  • Enhanced blink detection with smoothing")
    print("  • Reliable wink detection (left/right)")
    print("  • Improved gaze gesture recognition")
    print("  • Real-time visual feedback")
    print("  • Gesture history and statistics")
    print("=" * 60)
    print("🎮 Try these gestures:")
    print("  👁️ BLINK - Close both eyes quickly")
    print("  😉 WINK - Close one eye (left or right)")
    print("  👀 GAZE - Look strongly in any direction")
    print("=" * 60)
    
    app = GestureApp()
    app.run()

if __name__ == "__main__":
    main()
