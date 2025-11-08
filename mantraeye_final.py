#!/usr/bin/env python3
"""
MANTRAEYE - Final Working Gesture System
Complete eye tracking with reliable gesture recognition and system actions.
"""

import cv2
import numpy as np
import mediapipe as mp
import time
import logging
import subprocess
import os
from typing import Dict, List, Tuple, Optional

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class GestureActionHandler:
    """Handles system actions triggered by gestures."""
    
    def __init__(self):
        """Initialize action handler."""
        self.last_action_time = {}
        self.action_cooldown = 2.0  # Seconds between same action
        
    def is_action_allowed(self, action_name: str) -> bool:
        """Check if action is allowed (cooldown check)."""
        current_time = time.time()
        last_time = self.last_action_time.get(action_name, 0)
        return current_time - last_time > self.action_cooldown
    
    def execute_action(self, action_name: str):
        """Execute system action."""
        if not self.is_action_allowed(action_name):
            return False
        
        self.last_action_time[action_name] = time.time()
        
        try:
            if action_name == "volume_up":
                subprocess.run(['pactl', 'set-sink-volume', '@DEFAULT_SINK@', '+5%'], 
                              capture_output=True, timeout=2)
                logger.info("🔊 Volume increased")
                
            elif action_name == "volume_down":
                subprocess.run(['pactl', 'set-sink-volume', '@DEFAULT_SINK@', '-5%'], 
                              capture_output=True, timeout=2)
                logger.info("🔉 Volume decreased")
                
            elif action_name == "screenshot":
                filename = f"mantraeye_screenshot_{int(time.time())}.png"
                subprocess.run(['gnome-screenshot', '-f', filename], 
                              capture_output=True, timeout=5)
                logger.info(f"📸 Screenshot saved: {filename}")
                
            elif action_name == "brightness_up":
                subprocess.run(['brightnessctl', 'set', '+10%'], 
                              capture_output=True, timeout=2)
                logger.info("☀️ Brightness increased")
                
            elif action_name == "brightness_down":
                subprocess.run(['brightnessctl', 'set', '10%-'], 
                              capture_output=True, timeout=2)
                logger.info("🌙 Brightness decreased")
                
            elif action_name == "open_terminal":
                subprocess.Popen(['gnome-terminal'])
                logger.info("💻 Terminal opened")
                
            else:
                logger.info(f"🎯 Action triggered: {action_name}")
            
            return True
            
        except Exception as e:
            logger.error(f"❌ Action failed {action_name}: {e}")
            return False

class FinalGestureTracker:
    """Final gesture tracker with reliable detection and actions."""
    
    def __init__(self):
        """Initialize the final gesture tracker."""
        self.mp_face_mesh = mp.solutions.face_mesh
        self.mp_drawing = mp.solutions.drawing_utils
        
        # Initialize MediaPipe
        self.face_mesh = self.mp_face_mesh.FaceMesh(
            max_num_faces=1,
            refine_landmarks=True,
            min_detection_confidence=0.7,
            min_tracking_confidence=0.7
        )
        
        # Eye landmark indices
        self.LEFT_EYE_INDICES = [33, 7, 163, 144, 145, 153, 154, 155, 133, 173, 157, 158, 159, 160, 161, 246]
        self.RIGHT_EYE_INDICES = [362, 382, 381, 380, 374, 373, 390, 249, 263, 466, 388, 387, 386, 385, 384, 398]
        self.LEFT_IRIS_INDICES = [474, 475, 476, 477]
        self.RIGHT_IRIS_INDICES = [469, 470, 471, 472]
        
        # Gesture detection parameters (optimized for reliability)
        self.BLINK_THRESHOLD = 0.20      # Blink sensitivity
        self.GAZE_THRESHOLD = 0.35       # Gaze direction sensitivity  
        self.WINK_THRESHOLD = 0.18       # Wink detection threshold
        self.GAZE_HOLD_TIME = 1.5        # Time to hold gaze for action
        
        # Gesture mappings to actions
        self.gesture_actions = {
            "blink": "screenshot",
            "look_left": "volume_down", 
            "look_right": "volume_up",
            "look_up": "brightness_up",
            "look_down": "brightness_down",
            "left_wink": "open_terminal",
            "right_wink": "volume_mute"
        }
        
        # State tracking
        self.action_handler = GestureActionHandler()
        self.gesture_history = []
        self.last_gesture_time = {}
        self.gesture_cooldown = 1.0
        
        # Gaze hold tracking
        self.gaze_start_time = {}
        self.current_gaze_direction = None
        
        # Smoothing buffers
        self.ear_buffer = []
        self.gaze_buffer = []
        self.buffer_size = 3
        
        # Performance tracking
        self.frame_count = 0
        self.gesture_count = 0
        self.action_count = 0
        self.last_fps_time = time.time()
        
        logger.info("✅ Final Gesture Tracker initialized")
        logger.info("🎯 Gesture → Action Mappings:")
        for gesture, action in self.gesture_actions.items():
            logger.info(f"   {gesture} → {action}")
    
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
        """Calculate Eye Aspect Ratio."""
        if len(eye_landmarks) < 6:
            return 0.3
        
        try:
            # Vertical distances
            A = np.linalg.norm(eye_landmarks[1] - eye_landmarks[5])
            B = np.linalg.norm(eye_landmarks[2] - eye_landmarks[4])
            # Horizontal distance
            C = np.linalg.norm(eye_landmarks[0] - eye_landmarks[3])
            
            if C > 0:
                ear = (A + B) / (2.0 * C)
                return max(0.0, min(1.0, ear))
        except Exception as e:
            logger.debug(f"EAR calculation error: {e}")
        
        return 0.3
    
    def get_iris_center(self, landmarks, iris_indices: List[int], frame_shape: Tuple[int, int]) -> Tuple[int, int]:
        """Calculate iris center."""
        iris_points = self.get_landmarks(landmarks, iris_indices, frame_shape)
        
        if len(iris_points) > 0:
            center = np.mean(iris_points, axis=0).astype(int)
            return tuple(center)
        
        return (0, 0)
    
    def calculate_gaze_direction(self, left_iris: Tuple[int, int], right_iris: Tuple[int, int], 
                               left_eye: np.ndarray, right_eye: np.ndarray) -> Dict:
        """Calculate gaze direction."""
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
                gaze_x = avg_rel[0] / (eye_width * 0.25)
                gaze_y = avg_rel[1] / (eye_width * 0.2)
            else:
                gaze_x = gaze_y = 0.0
            
            # Clamp values
            gaze_x = max(-1.0, min(1.0, gaze_x))
            gaze_y = max(-1.0, min(1.0, gaze_y))
            
            # Calculate confidence
            confidence = min(1.0, eye_width / 60.0)
            
            return {
                'gaze_x': float(gaze_x),
                'gaze_y': float(gaze_y),
                'confidence': float(confidence)
            }
            
        except Exception as e:
            logger.debug(f"Gaze calculation error: {e}")
            return {'gaze_x': 0.0, 'gaze_y': 0.0, 'confidence': 0.0}
    
    def smooth_values(self, ear_left: float, ear_right: float, gaze_data: Dict):
        """Smooth EAR and gaze values."""
        # Add to buffers
        self.ear_buffer.append((ear_left, ear_right))
        self.gaze_buffer.append(gaze_data)
        
        # Limit buffer size
        if len(self.ear_buffer) > self.buffer_size:
            self.ear_buffer.pop(0)
        if len(self.gaze_buffer) > self.buffer_size:
            self.gaze_buffer.pop(0)
        
        # Calculate smoothed values
        if self.ear_buffer:
            smooth_left = np.mean([ear[0] for ear in self.ear_buffer])
            smooth_right = np.mean([ear[1] for ear in self.ear_buffer])
        else:
            smooth_left = ear_left
            smooth_right = ear_right
        
        if self.gaze_buffer:
            smooth_gaze_x = np.mean([g['gaze_x'] for g in self.gaze_buffer])
            smooth_gaze_y = np.mean([g['gaze_y'] for g in self.gaze_buffer])
            smooth_confidence = np.mean([g['confidence'] for g in self.gaze_buffer])
        else:
            smooth_gaze_x = gaze_data['gaze_x']
            smooth_gaze_y = gaze_data['gaze_y'] 
            smooth_confidence = gaze_data['confidence']
        
        return (smooth_left, smooth_right, {
            'gaze_x': smooth_gaze_x,
            'gaze_y': smooth_gaze_y,
            'confidence': smooth_confidence
        })
    
    def detect_gestures(self, left_ear: float, right_ear: float, gaze_data: Dict) -> List[str]:
        """Detect all gestures."""
        gestures = []
        current_time = time.time()
        
        # 1. Blink detection
        avg_ear = (left_ear + right_ear) / 2.0
        if avg_ear < self.BLINK_THRESHOLD:
            if self.is_gesture_allowed("blink"):
                gestures.append("blink")
                self.register_gesture("blink")
        
        # 2. Wink detection
        ear_diff = abs(left_ear - right_ear)
        if ear_diff > 0.08:
            if left_ear < self.WINK_THRESHOLD and right_ear > self.BLINK_THRESHOLD:
                if self.is_gesture_allowed("left_wink"):
                    gestures.append("left_wink")
                    self.register_gesture("left_wink")
            elif right_ear < self.WINK_THRESHOLD and left_ear > self.BLINK_THRESHOLD:
                if self.is_gesture_allowed("right_wink"):
                    gestures.append("right_wink")
                    self.register_gesture("right_wink")
        
        # 3. Gaze direction detection with hold time
        if gaze_data['confidence'] > 0.4:
            gaze_direction = None
            
            if abs(gaze_data['gaze_x']) > self.GAZE_THRESHOLD:
                gaze_direction = "look_left" if gaze_data['gaze_x'] < -self.GAZE_THRESHOLD else "look_right"
            elif abs(gaze_data['gaze_y']) > self.GAZE_THRESHOLD:
                gaze_direction = "look_up" if gaze_data['gaze_y'] < -self.GAZE_THRESHOLD else "look_down"
            
            # Track gaze hold time
            if gaze_direction:
                if gaze_direction != self.current_gaze_direction:
                    self.current_gaze_direction = gaze_direction
                    self.gaze_start_time[gaze_direction] = current_time
                else:
                    # Check if held long enough
                    hold_time = current_time - self.gaze_start_time.get(gaze_direction, current_time)
                    if hold_time >= self.GAZE_HOLD_TIME:
                        if self.is_gesture_allowed(gaze_direction):
                            gestures.append(gaze_direction)
                            self.register_gesture(gaze_direction)
                            # Reset to prevent continuous triggering
                            self.gaze_start_time[gaze_direction] = current_time
            else:
                self.current_gaze_direction = None
        
        return gestures
    
    def is_gesture_allowed(self, gesture_name: str) -> bool:
        """Check if gesture is allowed (cooldown check)."""
        current_time = time.time()
        last_time = self.last_gesture_time.get(gesture_name, 0)
        return current_time - last_time > self.gesture_cooldown
    
    def register_gesture(self, gesture_name: str):
        """Register a detected gesture and execute action."""
        current_time = time.time()
        self.last_gesture_time[gesture_name] = current_time
        self.gesture_count += 1
        
        # Add to history
        self.gesture_history.append({
            'gesture': gesture_name,
            'timestamp': current_time
        })
        
        # Limit history size
        if len(self.gesture_history) > 10:
            self.gesture_history.pop(0)
        
        # Execute associated action
        action = self.gesture_actions.get(gesture_name)
        if action:
            if self.action_handler.execute_action(action):
                self.action_count += 1
                logger.info(f"🎯 GESTURE: {gesture_name.upper()} → ACTION: {action.upper()}")
            else:
                logger.info(f"🎯 GESTURE: {gesture_name.upper()} (action on cooldown)")
        else:
            logger.info(f"🎯 GESTURE: {gesture_name.upper()} (no action mapped)")
    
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
                    
                    # Get iris centers
                    left_iris = self.get_iris_center(face_landmarks, self.LEFT_IRIS_INDICES, frame.shape)
                    right_iris = self.get_iris_center(face_landmarks, self.RIGHT_IRIS_INDICES, frame.shape)
                    
                    # Calculate gaze
                    gaze_data = self.calculate_gaze_direction(left_iris, right_iris, left_eye, right_eye)
                    
                    # Smooth values
                    smooth_left_ear, smooth_right_ear, smooth_gaze = self.smooth_values(
                        left_ear, right_ear, gaze_data)
                    
                    # Detect gestures
                    detected_gestures = self.detect_gestures(smooth_left_ear, smooth_right_ear, smooth_gaze)
                    
                    # Draw visualizations
                    self.draw_visualization(frame, left_eye, right_eye, left_iris, right_iris,
                                          smooth_left_ear, smooth_right_ear, smooth_gaze, detected_gestures)
            
            # Draw status
            self.draw_status(frame, detected_gestures)
            
        except Exception as e:
            logger.error(f"Frame processing error: {e}")
            cv2.putText(frame, f"Error: {str(e)[:30]}", (10, 30), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)
        
        return frame, detected_gestures
    
    def draw_visualization(self, frame: np.ndarray, left_eye: np.ndarray, right_eye: np.ndarray,
                          left_iris: Tuple[int, int], right_iris: Tuple[int, int],
                          left_ear: float, right_ear: float, gaze_data: Dict, gestures: List[str]):
        """Draw visualization overlays."""
        
        # Eye contours with color coding
        left_color = (0, 255, 0) if left_ear > self.BLINK_THRESHOLD else (0, 0, 255)
        right_color = (0, 255, 0) if right_ear > self.BLINK_THRESHOLD else (0, 0, 255)
        
        if len(left_eye) > 0:
            cv2.polylines(frame, [left_eye], True, left_color, 2)
        if len(right_eye) > 0:
            cv2.polylines(frame, [right_eye], True, right_color, 2)
        
        # Iris centers
        if left_iris != (0, 0):
            cv2.circle(frame, left_iris, 4, (255, 0, 0), -1)
        if right_iris != (0, 0):
            cv2.circle(frame, right_iris, 4, (255, 0, 0), -1)
        
        # Gaze direction arrow
        if gaze_data['confidence'] > 0.3:
            center_x, center_y = frame.shape[1] // 2, frame.shape[0] // 2
            gaze_x = gaze_data['gaze_x'] * 100
            gaze_y = gaze_data['gaze_y'] * 80
            
            end_x = int(center_x + gaze_x)
            end_y = int(center_y + gaze_y)
            
            # Color based on gaze strength
            strength = max(abs(gaze_data['gaze_x']), abs(gaze_data['gaze_y']))
            if strength > self.GAZE_THRESHOLD:
                arrow_color = (0, 255, 255)  # Yellow for action-triggering gaze
                thickness = 4
            else:
                arrow_color = (0, 0, 255)    # Red for normal gaze
                thickness = 2
            
            cv2.arrowedLine(frame, (center_x, center_y), (end_x, end_y), arrow_color, thickness)
        
        # Current gestures (prominent display)
        if gestures:
            y_offset = 200
            for gesture in gestures:
                action = self.gesture_actions.get(gesture, "no action")
                cv2.putText(frame, f">>> {gesture.upper()} -> {action.upper()} <<<", 
                           (10, y_offset), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 255), 3)
                y_offset += 35
    
    def draw_status(self, frame: np.ndarray, current_gestures: List[str]):
        """Draw status information."""
        
        # Calculate FPS
        current_time = time.time()
        if current_time - self.last_fps_time > 1.0:
            fps = self.frame_count / (current_time - self.last_fps_time)
            self.frame_count = 0
            self.last_fps_time = current_time
            self.current_fps = fps
        
        # Status information
        status_lines = [
            f"FPS: {getattr(self, 'current_fps', 0):.1f}",
            f"Gestures: {self.gesture_count}",
            f"Actions: {self.action_count}"
        ]
        
        for i, line in enumerate(status_lines):
            cv2.putText(frame, line, (frame.shape[1] - 150, 30 + i * 25), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
        
        # Instructions
        instructions = [
            "GESTURE CONTROLS:",
            "BLINK -> Screenshot",
            "LOOK LEFT -> Volume Down", 
            "LOOK RIGHT -> Volume Up",
            "LOOK UP -> Brightness Up",
            "LOOK DOWN -> Brightness Down",
            "LEFT WINK -> Terminal",
            "Press 'q' to quit"
        ]
        
        y_start = frame.shape[0] - 200
        for i, instruction in enumerate(instructions):
            color = (255, 255, 0) if i == 0 else (200, 200, 200)
            weight = 2 if i == 0 else 1
            cv2.putText(frame, instruction, (10, y_start + i * 20), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, weight)

class FinalGestureApp:
    """Final gesture recognition application."""
    
    def __init__(self):
        """Initialize the application."""
        self.tracker = FinalGestureTracker()
        self.camera = None
        self.is_running = False
    
    def initialize_camera(self) -> bool:
        """Initialize camera."""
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
        """Run the final gesture application."""
        print("🔮 MANTRAEYE - Final Gesture Recognition System")
        print("=" * 70)
        print("🎯 Complete eye tracking with system control gestures!")
        print("⚡ Actions will be executed automatically when gestures are detected")
        print("=" * 70)
        
        if not self.initialize_camera():
            return
        
        self.is_running = True
        logger.info("🚀 Final gesture system started!")
        logger.info("🎮 Try the gestures - actions will execute automatically!")
        
        try:
            while self.is_running:
                ret, frame = self.camera.read()
                if not ret:
                    logger.warning("⚠️ Failed to read frame")
                    continue
                
                # Process frame and detect gestures
                processed_frame, gestures = self.tracker.process_frame(frame)
                
                # Display frame
                cv2.imshow('MANTRAEYE - Final Gesture System', processed_frame)
                
                # Handle key presses
                key = cv2.waitKey(1) & 0xFF
                if key == ord('q'):
                    break
                elif key == ord('r'):
                    self.tracker.gesture_count = 0
                    self.tracker.action_count = 0
                    self.tracker.gesture_history = []
                    logger.info("🔄 Statistics reset")
        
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
    app = FinalGestureApp()
    app.run()

if __name__ == "__main__":
    main()
