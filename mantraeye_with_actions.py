#!/usr/bin/env python3
"""
MANTRAEYE - Working Actions System
Eye tracking with REAL system actions that actually work.
"""

import cv2
import numpy as np
import mediapipe as mp
import time
import logging
import subprocess
import os
import pyautogui
from typing import Dict, List, Tuple

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class WorkingActionHandler:
    """Handles REAL system actions that actually work."""
    
    def __init__(self):
        self.action_count = 0
        self.last_action_time = {}
        self.cooldown = 2.0
        
        # Disable pyautogui failsafe for smooth operation
        pyautogui.FAILSAFE = False
        
        logger.info("✅ Action Handler initialized - REAL actions enabled")
    
    def execute_action(self, action_name: str) -> bool:
        """Execute REAL system action."""
        current_time = time.time()
        
        # Check cooldown
        if action_name in self.last_action_time:
            if current_time - self.last_action_time[action_name] < self.cooldown:
                return False
        
        self.last_action_time[action_name] = current_time
        self.action_count += 1
        
        try:
            if action_name == "click":
                pyautogui.click()
                logger.info(f"🖱️ CLICK executed! (#{self.action_count})")
                return True
                
            elif action_name == "screenshot":
                filename = f"gesture_screenshot_{int(time.time())}.png"
                pyautogui.screenshot(filename)
                logger.info(f"📸 SCREENSHOT saved: {filename} (#{self.action_count})")
                return True
                
            elif action_name == "volume_up":
                # Multiple methods to ensure it works
                try:
                    subprocess.run(['pactl', 'set-sink-volume', '@DEFAULT_SINK@', '+10%'], 
                                  check=True, timeout=2)
                except:
                    try:
                        subprocess.run(['amixer', 'set', 'Master', '10%+'], 
                                      check=True, timeout=2)
                    except:
                        pyautogui.press('volumeup')
                logger.info(f"🔊 VOLUME UP executed! (#{self.action_count})")
                return True
                
            elif action_name == "volume_down":
                try:
                    subprocess.run(['pactl', 'set-sink-volume', '@DEFAULT_SINK@', '-10%'], 
                                  check=True, timeout=2)
                except:
                    try:
                        subprocess.run(['amixer', 'set', 'Master', '10%-'], 
                                      check=True, timeout=2)
                    except:
                        pyautogui.press('volumedown')
                logger.info(f"🔉 VOLUME DOWN executed! (#{self.action_count})")
                return True
                
            elif action_name == "scroll_up":
                pyautogui.scroll(3)
                logger.info(f"⬆️ SCROLL UP executed! (#{self.action_count})")
                return True
                
            elif action_name == "scroll_down":
                pyautogui.scroll(-3)
                logger.info(f"⬇️ SCROLL DOWN executed! (#{self.action_count})")
                return True
                
            elif action_name == "open_terminal":
                try:
                    subprocess.Popen(['gnome-terminal'])
                except:
                    try:
                        subprocess.Popen(['xterm'])
                    except:
                        pyautogui.hotkey('ctrl', 'alt', 't')
                logger.info(f"💻 TERMINAL opened! (#{self.action_count})")
                return True
                
            elif action_name == "copy":
                pyautogui.hotkey('ctrl', 'c')
                logger.info(f"📋 COPY executed! (#{self.action_count})")
                return True
                
            elif action_name == "paste":
                pyautogui.hotkey('ctrl', 'v')
                logger.info(f"📄 PASTE executed! (#{self.action_count})")
                return True
                
            else:
                logger.info(f"⚡ ACTION: {action_name} (#{self.action_count})")
                return True
                
        except Exception as e:
            logger.error(f"❌ Action failed: {action_name} - {e}")
            return False

class WorkingGestureTracker:
    """Gesture tracker with WORKING counters and actions."""
    
    def __init__(self):
        self.mp_face_mesh = mp.solutions.face_mesh
        self.face_mesh = self.mp_face_mesh.FaceMesh(
            max_num_faces=1,
            refine_landmarks=True,
            min_detection_confidence=0.7,
            min_tracking_confidence=0.7
        )
        
        # Eye landmarks
        self.LEFT_EYE = [33, 7, 163, 144, 145, 153, 154, 155, 133, 173, 157, 158, 159, 160, 161, 246]
        self.RIGHT_EYE = [362, 382, 381, 380, 374, 373, 390, 249, 263, 466, 388, 387, 386, 385, 384, 398]
        self.LEFT_IRIS = [474, 475, 476, 477]
        self.RIGHT_IRIS = [469, 470, 471, 472]
        
        # Gesture settings
        self.BLINK_THRESHOLD = 0.22
        self.GAZE_THRESHOLD = 0.4
        self.WINK_THRESHOLD = 0.19
        
        # Action handler
        self.action_handler = WorkingActionHandler()
        
        # Counters that ACTUALLY work
        self.total_gestures = 0
        self.blink_count = 0
        self.gaze_count = 0
        self.wink_count = 0
        
        # Gesture mappings
        self.gesture_actions = {
            "blink": "screenshot",
            "look_left": "volume_down",
            "look_right": "volume_up", 
            "look_up": "scroll_up",
            "look_down": "scroll_down",
            "left_wink": "copy",
            "right_wink": "paste"
        }
        
        # Timing
        self.last_gesture_time = {}
        self.gesture_cooldown = 1.5
        self.frame_count = 0
        self.last_fps_time = time.time()
        
        logger.info("🎯 Working Gesture Tracker initialized")
        logger.info("📊 Counters: ENABLED and WORKING")
        logger.info("⚡ Actions: ENABLED and WORKING")
    
    def get_landmarks(self, landmarks, indices, frame_shape):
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
    
    def calculate_ear(self, eye_points):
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
    
    def detect_and_execute_gestures(self, left_ear, right_ear, gaze_x, gaze_y):
        """Detect gestures and EXECUTE actions with WORKING counters."""
        current_time = time.time()
        detected_gestures = []
        
        # 1. BLINK Detection
        avg_ear = (left_ear + right_ear) / 2.0
        if avg_ear < self.BLINK_THRESHOLD:
            if self.is_gesture_allowed("blink", current_time):
                detected_gestures.append("blink")
                self.blink_count += 1
                self.total_gestures += 1
                self.last_gesture_time["blink"] = current_time
                
                # EXECUTE ACTION
                action = self.gesture_actions["blink"]
                if self.action_handler.execute_action(action):
                    logger.info(f"🎯 BLINK #{self.blink_count} -> {action.upper()} EXECUTED!")
        
        # 2. GAZE Detection
        if abs(gaze_x) > self.GAZE_THRESHOLD:
            gesture = "look_left" if gaze_x < -self.GAZE_THRESHOLD else "look_right"
            if self.is_gesture_allowed(gesture, current_time):
                detected_gestures.append(gesture)
                self.gaze_count += 1
                self.total_gestures += 1
                self.last_gesture_time[gesture] = current_time
                
                # EXECUTE ACTION
                action = self.gesture_actions[gesture]
                if self.action_handler.execute_action(action):
                    logger.info(f"🎯 GAZE #{self.gaze_count} -> {action.upper()} EXECUTED!")
        
        if abs(gaze_y) > self.GAZE_THRESHOLD:
            gesture = "look_up" if gaze_y < -self.GAZE_THRESHOLD else "look_down"
            if self.is_gesture_allowed(gesture, current_time):
                detected_gestures.append(gesture)
                self.gaze_count += 1
                self.total_gestures += 1
                self.last_gesture_time[gesture] = current_time
                
                # EXECUTE ACTION
                action = self.gesture_actions[gesture]
                if self.action_handler.execute_action(action):
                    logger.info(f"🎯 GAZE #{self.gaze_count} -> {action.upper()} EXECUTED!")
        
        # 3. WINK Detection
        ear_diff = abs(left_ear - right_ear)
        if ear_diff > 0.08:
            if left_ear < self.WINK_THRESHOLD and right_ear > self.BLINK_THRESHOLD:
                gesture = "left_wink"
                if self.is_gesture_allowed(gesture, current_time):
                    detected_gestures.append(gesture)
                    self.wink_count += 1
                    self.total_gestures += 1
                    self.last_gesture_time[gesture] = current_time
                    
                    # EXECUTE ACTION
                    action = self.gesture_actions[gesture]
                    if self.action_handler.execute_action(action):
                        logger.info(f"🎯 LEFT WINK #{self.wink_count} -> {action.upper()} EXECUTED!")
            
            elif right_ear < self.WINK_THRESHOLD and left_ear > self.BLINK_THRESHOLD:
                gesture = "right_wink"
                if self.is_gesture_allowed(gesture, current_time):
                    detected_gestures.append(gesture)
                    self.wink_count += 1
                    self.total_gestures += 1
                    self.last_gesture_time[gesture] = current_time
                    
                    # EXECUTE ACTION
                    action = self.gesture_actions[gesture]
                    if self.action_handler.execute_action(action):
                        logger.info(f"🎯 RIGHT WINK #{self.wink_count} -> {action.upper()} EXECUTED!")
        
        return detected_gestures
    
    def is_gesture_allowed(self, gesture, current_time):
        """Check gesture cooldown."""
        last_time = self.last_gesture_time.get(gesture, 0)
        return current_time - last_time > self.gesture_cooldown
    
    def process_frame(self, frame):
        """Process frame with WORKING gesture detection."""
        self.frame_count += 1
        
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = self.face_mesh.process(rgb_frame)
        
        detected_gestures = []
        
        if results.multi_face_landmarks:
            landmarks = results.multi_face_landmarks[0]
            
            # Get eye landmarks
            left_eye = self.get_landmarks(landmarks, self.LEFT_EYE, frame.shape)
            right_eye = self.get_landmarks(landmarks, self.RIGHT_EYE, frame.shape)
            
            if len(left_eye) > 5 and len(right_eye) > 5:
                # Calculate EAR
                left_ear = self.calculate_ear(left_eye)
                right_ear = self.calculate_ear(right_eye)
                
                # Get iris centers
                left_iris_points = self.get_landmarks(landmarks, self.LEFT_IRIS, frame.shape)
                right_iris_points = self.get_landmarks(landmarks, self.RIGHT_IRIS, frame.shape)
                
                # Calculate gaze
                gaze_x = gaze_y = 0.0
                if len(left_iris_points) > 0 and len(right_iris_points) > 0:
                    left_iris = np.mean(left_iris_points, axis=0)
                    right_iris = np.mean(right_iris_points, axis=0)
                    left_center = np.mean(left_eye, axis=0)
                    right_center = np.mean(right_eye, axis=0)
                    
                    left_rel = left_iris - left_center
                    right_rel = right_iris - right_center
                    avg_rel = (left_rel + right_rel) / 2
                    
                    gaze_x = avg_rel[0] / 25.0
                    gaze_y = avg_rel[1] / 20.0
                    gaze_x = max(-1.0, min(1.0, gaze_x))
                    gaze_y = max(-1.0, min(1.0, gaze_y))
                
                # DETECT AND EXECUTE GESTURES
                detected_gestures = self.detect_and_execute_gestures(left_ear, right_ear, gaze_x, gaze_y)
                
                # Draw visualization
                self.draw_visualization(frame, left_eye, right_eye, left_iris_points, right_iris_points,
                                      left_ear, right_ear, gaze_x, gaze_y, detected_gestures)
        
        # Draw status with WORKING counters
        self.draw_status(frame, detected_gestures)
        
        return frame, detected_gestures
    
    def draw_visualization(self, frame, left_eye, right_eye, left_iris, right_iris,
                          left_ear, right_ear, gaze_x, gaze_y, gestures):
        """Draw visualization."""
        
        # Eye contours
        left_color = (0, 255, 0) if left_ear > self.BLINK_THRESHOLD else (0, 0, 255)
        right_color = (0, 255, 0) if right_ear > self.BLINK_THRESHOLD else (0, 0, 255)
        
        if len(left_eye) > 0:
            cv2.polylines(frame, [left_eye], True, left_color, 2)
        if len(right_eye) > 0:
            cv2.polylines(frame, [right_eye], True, right_color, 2)
        
        # Iris centers
        if len(left_iris) > 0:
            center = tuple(np.mean(left_iris, axis=0).astype(int))
            cv2.circle(frame, center, 4, (255, 0, 0), -1)
        if len(right_iris) > 0:
            center = tuple(np.mean(right_iris, axis=0).astype(int))
            cv2.circle(frame, center, 4, (255, 0, 0), -1)
        
        # Gaze arrow
        center_x, center_y = frame.shape[1] // 2, frame.shape[0] // 2
        end_x = int(center_x + gaze_x * 100)
        end_y = int(center_y + gaze_y * 80)
        cv2.arrowedLine(frame, (center_x, center_y), (end_x, end_y), (0, 0, 255), 3)
        
        # Current gestures
        if gestures:
            y_offset = 200
            for gesture in gestures:
                action = self.gesture_actions.get(gesture, "unknown")
                cv2.putText(frame, f">>> {gesture.upper()} -> {action.upper()} <<<", 
                           (10, y_offset), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 255), 3)
                y_offset += 40
    
    def draw_status(self, frame, current_gestures):
        """Draw status with WORKING counters."""
        
        # Calculate FPS
        current_time = time.time()
        if current_time - self.last_fps_time > 1.0:
            fps = self.frame_count / (current_time - self.last_fps_time)
            self.frame_count = 0
            self.last_fps_time = current_time
            self.current_fps = fps
        
        # WORKING COUNTERS
        counters = [
            f"FPS: {getattr(self, 'current_fps', 0):.1f}",
            f"TOTAL GESTURES: {self.total_gestures}",
            f"TOTAL ACTIONS: {self.action_handler.action_count}",
            f"BLINKS: {self.blink_count}",
            f"GAZES: {self.gaze_count}",
            f"WINKS: {self.wink_count}"
        ]
        
        for i, counter in enumerate(counters):
            color = (0, 255, 255) if "TOTAL" in counter else (255, 255, 255)
            cv2.putText(frame, counter, (frame.shape[1] - 250, 30 + i * 25), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)
        
        # Instructions
        instructions = [
            "WORKING GESTURE CONTROLS:",
            "BLINK -> Screenshot",
            "LOOK LEFT -> Volume Down",
            "LOOK RIGHT -> Volume Up", 
            "LOOK UP -> Scroll Up",
            "LOOK DOWN -> Scroll Down",
            "LEFT WINK -> Copy",
            "RIGHT WINK -> Paste",
            "Press 'q' to quit"
        ]
        
        y_start = frame.shape[0] - 220
        for i, instruction in enumerate(instructions):
            color = (255, 255, 0) if i == 0 else (200, 200, 200)
            weight = 2 if i == 0 else 1
            cv2.putText(frame, instruction, (10, y_start + i * 22), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, weight)

class WorkingGestureApp:
    """Application with WORKING actions and counters."""
    
    def __init__(self):
        self.tracker = WorkingGestureTracker()
        self.camera = None
        self.is_running = False
    
    def initialize_camera(self):
        """Initialize camera."""
        for camera_id in range(3):
            try:
                cap = cv2.VideoCapture(camera_id)
                if cap.isOpened():
                    ret, frame = cap.read()
                    if ret and frame is not None:
                        self.camera = cap
                        self.camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
                        self.camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
                        logger.info(f"✅ Camera {camera_id} initialized")
                        return True
                cap.release()
            except:
                continue
        return False
    
    def run(self):
        """Run the WORKING gesture system."""
        print("🔮 MANTRAEYE - WORKING Actions System")
        print("=" * 60)
        print("⚡ REAL system actions that ACTUALLY work!")
        print("📊 WORKING counters that increase!")
        print("🎯 Try the gestures and see REAL effects!")
        print("=" * 60)
        
        if not self.initialize_camera():
            print("❌ No camera found")
            return
        
        self.is_running = True
        logger.info("🚀 WORKING gesture system started!")
        
        try:
            while self.is_running:
                ret, frame = self.camera.read()
                if not ret:
                    continue
                
                processed_frame, gestures = self.tracker.process_frame(frame)
                cv2.imshow('MANTRAEYE - WORKING Actions', processed_frame)
                
                key = cv2.waitKey(1) & 0xFF
                if key == ord('q'):
                    break
                elif key == ord('r'):
                    # Reset counters
                    self.tracker.total_gestures = 0
                    self.tracker.blink_count = 0
                    self.tracker.gaze_count = 0
                    self.tracker.wink_count = 0
                    self.tracker.action_handler.action_count = 0
                    logger.info("🔄 All counters reset!")
        
        except KeyboardInterrupt:
            pass
        finally:
            if self.camera:
                self.camera.release()
            cv2.destroyAllWindows()

def main():
    app = WorkingGestureApp()
    app.run()

if __name__ == "__main__":
    main()
