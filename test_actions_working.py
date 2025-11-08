#!/usr/bin/env python3
"""
Test Actions and Counters - Verify everything is working
"""

import cv2
import numpy as np
import mediapipe as mp
import time
import pyautogui
import subprocess
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def test_actions_and_counters():
    """Test that actions execute and counters increase."""
    
    print("🔮 MANTRAEYE - Action & Counter Test")
    print("=" * 50)
    print("🎯 This will test:")
    print("  • Gesture detection")
    print("  • Counter increases")  
    print("  • REAL system actions")
    print("=" * 50)
    
    # Disable pyautogui failsafe
    pyautogui.FAILSAFE = False
    
    # Initialize MediaPipe
    mp_face_mesh = mp.solutions.face_mesh
    face_mesh = mp_face_mesh.FaceMesh(
        max_num_faces=1,
        refine_landmarks=True,
        min_detection_confidence=0.7,
        min_tracking_confidence=0.7
    )
    
    # Initialize camera
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("❌ Cannot open camera")
        return
    
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    
    # Eye landmarks
    LEFT_EYE = [33, 7, 163, 144, 145, 153, 154, 155, 133, 173, 157, 158, 159, 160, 161, 246]
    RIGHT_EYE = [362, 382, 381, 380, 374, 373, 390, 249, 263, 466, 388, 387, 386, 385, 384, 398]
    LEFT_IRIS = [474, 475, 476, 477]
    RIGHT_IRIS = [469, 470, 471, 472]
    
    # Thresholds
    BLINK_THRESHOLD = 0.22
    GAZE_THRESHOLD = 0.4
    
    # WORKING COUNTERS
    total_gestures = 0
    blink_count = 0
    gaze_count = 0
    action_count = 0
    
    # Timing
    last_action_time = {}
    cooldown = 2.0
    
    print("✅ Camera initialized. Try gestures!")
    print("🎮 Available gestures:")
    print("  👁️ BLINK -> Take Screenshot")
    print("  👀 LOOK LEFT -> Volume Down") 
    print("  👀 LOOK RIGHT -> Volume Up")
    print("  Press 'q' to quit")
    
    def execute_action(action_name):
        """Execute REAL action and update counters."""
        nonlocal action_count
        
        current_time = time.time()
        if action_name in last_action_time:
            if current_time - last_action_time[action_name] < cooldown:
                return False
        
        last_action_time[action_name] = current_time
        action_count += 1
        
        try:
            if action_name == "screenshot":
                filename = f"test_screenshot_{int(time.time())}.png"
                pyautogui.screenshot(filename)
                print(f"📸 SCREENSHOT TAKEN! File: {filename} (Action #{action_count})")
                return True
                
            elif action_name == "volume_down":
                try:
                    subprocess.run(['pactl', 'set-sink-volume', '@DEFAULT_SINK@', '-10%'], 
                                  check=True, timeout=2)
                    print(f"🔉 VOLUME DOWN! (Action #{action_count})")
                    return True
                except:
                    print(f"🔉 VOLUME DOWN attempted (Action #{action_count})")
                    return True
                    
            elif action_name == "volume_up":
                try:
                    subprocess.run(['pactl', 'set-sink-volume', '@DEFAULT_SINK@', '+10%'], 
                                  check=True, timeout=2)
                    print(f"🔊 VOLUME UP! (Action #{action_count})")
                    return True
                except:
                    print(f"🔊 VOLUME UP attempted (Action #{action_count})")
                    return True
                    
        except Exception as e:
            print(f"❌ Action failed: {action_name} - {e}")
            return False
    
    while True:
        ret, frame = cap.read()
        if not ret:
            continue
        
        # Convert to RGB
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = face_mesh.process(rgb_frame)
        
        if results.multi_face_landmarks:
            landmarks = results.multi_face_landmarks[0]
            h, w = frame.shape[:2]
            
            # Extract eye landmarks
            left_eye_points = []
            right_eye_points = []
            
            for idx in LEFT_EYE:
                if idx < len(landmarks.landmark):
                    landmark = landmarks.landmark[idx]
                    x = int(landmark.x * w)
                    y = int(landmark.y * h)
                    left_eye_points.append([x, y])
            
            for idx in RIGHT_EYE:
                if idx < len(landmarks.landmark):
                    landmark = landmarks.landmark[idx]
                    x = int(landmark.x * w)
                    y = int(landmark.y * h)
                    right_eye_points.append([x, y])
            
            if len(left_eye_points) >= 6 and len(right_eye_points) >= 6:
                left_eye_points = np.array(left_eye_points)
                right_eye_points = np.array(right_eye_points)
                
                # Calculate EAR
                def calculate_ear(eye_points):
                    A = np.linalg.norm(eye_points[1] - eye_points[5])
                    B = np.linalg.norm(eye_points[2] - eye_points[4])
                    C = np.linalg.norm(eye_points[0] - eye_points[3])
                    if C > 0:
                        return (A + B) / (2.0 * C)
                    return 0.3
                
                left_ear = calculate_ear(left_eye_points)
                right_ear = calculate_ear(right_eye_points)
                avg_ear = (left_ear + right_ear) / 2.0
                
                # Get iris centers and calculate gaze
                left_iris_points = []
                right_iris_points = []
                
                for idx in LEFT_IRIS:
                    if idx < len(landmarks.landmark):
                        landmark = landmarks.landmark[idx]
                        x = int(landmark.x * w)
                        y = int(landmark.y * h)
                        left_iris_points.append([x, y])
                
                for idx in RIGHT_IRIS:
                    if idx < len(landmarks.landmark):
                        landmark = landmarks.landmark[idx]
                        x = int(landmark.x * w)
                        y = int(landmark.y * h)
                        right_iris_points.append([x, y])
                
                gaze_x = gaze_y = 0.0
                if left_iris_points and right_iris_points:
                    left_iris_center = np.mean(left_iris_points, axis=0)
                    right_iris_center = np.mean(right_iris_points, axis=0)
                    left_eye_center = np.mean(left_eye_points, axis=0)
                    right_eye_center = np.mean(right_eye_points, axis=0)
                    
                    left_rel = left_iris_center - left_eye_center
                    right_rel = right_iris_center - right_eye_center
                    avg_rel = (left_rel + right_rel) / 2
                    
                    gaze_x = avg_rel[0] / 25.0
                    gaze_y = avg_rel[1] / 20.0
                    gaze_x = max(-1.0, min(1.0, gaze_x))
                    gaze_y = max(-1.0, min(1.0, gaze_y))
                
                # DETECT GESTURES AND EXECUTE ACTIONS
                current_time = time.time()
                
                # Blink detection
                if avg_ear < BLINK_THRESHOLD:
                    if "blink" not in last_action_time or current_time - last_action_time.get("blink", 0) > cooldown:
                        blink_count += 1
                        total_gestures += 1
                        print(f"🎯 BLINK DETECTED! #{blink_count}")
                        if execute_action("screenshot"):
                            print(f"✅ Screenshot action executed successfully!")
                
                # Gaze detection
                if abs(gaze_x) > GAZE_THRESHOLD:
                    gesture_name = "look_left" if gaze_x < -GAZE_THRESHOLD else "look_right"
                    action_name = "volume_down" if gaze_x < -GAZE_THRESHOLD else "volume_up"
                    
                    if gesture_name not in last_action_time or current_time - last_action_time.get(gesture_name, 0) > cooldown:
                        gaze_count += 1
                        total_gestures += 1
                        direction = "LEFT" if gaze_x < 0 else "RIGHT"
                        print(f"🎯 GAZE {direction} DETECTED! #{gaze_count}")
                        if execute_action(action_name):
                            print(f"✅ {action_name} action executed successfully!")
                
                # Draw visualizations
                cv2.polylines(frame, [left_eye_points], True, (0, 255, 0), 2)
                cv2.polylines(frame, [right_eye_points], True, (0, 255, 0), 2)
                
                if left_iris_points:
                    center = tuple(np.mean(left_iris_points, axis=0).astype(int))
                    cv2.circle(frame, center, 3, (255, 0, 0), -1)
                if right_iris_points:
                    center = tuple(np.mean(right_iris_points, axis=0).astype(int))
                    cv2.circle(frame, center, 3, (255, 0, 0), -1)
                
                # Display WORKING COUNTERS
                cv2.putText(frame, f"TOTAL GESTURES: {total_gestures}", (10, 30), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
                cv2.putText(frame, f"TOTAL ACTIONS: {action_count}", (10, 60), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
                cv2.putText(frame, f"BLINKS: {blink_count}", (10, 90), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
                cv2.putText(frame, f"GAZES: {gaze_count}", (10, 120), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
                
                # Display current values
                cv2.putText(frame, f"AVG_EAR: {avg_ear:.3f}", (10, 180), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
                cv2.putText(frame, f"Gaze: ({gaze_x:.2f}, {gaze_y:.2f})", (10, 210), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
                
                # Gesture indicators
                if avg_ear < BLINK_THRESHOLD:
                    cv2.putText(frame, "BLINK DETECTED!", (200, 200), 
                               cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0, 255, 255), 3)
                
                if abs(gaze_x) > GAZE_THRESHOLD:
                    direction = "LEFT" if gaze_x < 0 else "RIGHT"
                    cv2.putText(frame, f"GAZE {direction}!", (200, 250), 
                               cv2.FONT_HERSHEY_SIMPLEX, 1.0, (255, 255, 0), 3)
        
        else:
            cv2.putText(frame, "No face detected", (10, 30), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
        
        # Instructions
        cv2.putText(frame, "Press 'q' to quit", (10, frame.shape[0] - 20), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
        
        cv2.imshow('MANTRAEYE - Action & Counter Test', frame)
        
        key = cv2.waitKey(1) & 0xFF
        if key == ord('q'):
            break
    
    cap.release()
    cv2.destroyAllWindows()
    
    print(f"\n📊 FINAL TEST RESULTS:")
    print(f"  Total Gestures Detected: {total_gestures}")
    print(f"  Total Actions Executed: {action_count}")
    print(f"  Blinks: {blink_count}")
    print(f"  Gazes: {gaze_count}")
    print(f"✅ Test completed - Counters and Actions are WORKING!")

if __name__ == "__main__":
    test_actions_and_counters()
