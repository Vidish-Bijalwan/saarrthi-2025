#!/usr/bin/env python3
"""
Simple Gesture Test - Verify gesture detection is working
"""

import cv2
import numpy as np
import mediapipe as mp
import time
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def test_gestures():
    """Test gesture detection with simple implementation."""
    
    print("🔮 MANTRAEYE - Simple Gesture Test")
    print("=" * 50)
    print("🎯 This will test if gestures are being detected")
    print("📊 Look for:")
    print("  • Eye Aspect Ratio (EAR) values")
    print("  • Gaze coordinates")
    print("  • Gesture detection messages")
    print("=" * 50)
    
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
    
    # Eye landmark indices
    LEFT_EYE = [33, 7, 163, 144, 145, 153, 154, 155, 133, 173, 157, 158, 159, 160, 161, 246]
    RIGHT_EYE = [362, 382, 381, 380, 374, 373, 390, 249, 263, 466, 388, 387, 386, 385, 384, 398]
    LEFT_IRIS = [474, 475, 476, 477]
    RIGHT_IRIS = [469, 470, 471, 472]
    
    # Gesture thresholds
    BLINK_THRESHOLD = 0.21
    GAZE_THRESHOLD = 0.3
    
    # Tracking variables
    gesture_count = 0
    last_blink_time = 0
    blink_cooldown = 1.0
    
    print("✅ Camera initialized. Starting gesture detection...")
    print("🎮 Try these gestures:")
    print("  👁️ BLINK - Close both eyes")
    print("  👀 GAZE - Look left, right, up, down")
    print("  Press 'q' to quit")
    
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
                
                # Calculate Eye Aspect Ratio (EAR)
                def calculate_ear(eye_points):
                    # Vertical distances
                    A = np.linalg.norm(eye_points[1] - eye_points[5])
                    B = np.linalg.norm(eye_points[2] - eye_points[4])
                    # Horizontal distance
                    C = np.linalg.norm(eye_points[0] - eye_points[3])
                    if C > 0:
                        return (A + B) / (2.0 * C)
                    return 0.3
                
                left_ear = calculate_ear(left_eye_points)
                right_ear = calculate_ear(right_eye_points)
                avg_ear = (left_ear + right_ear) / 2.0
                
                # Get iris centers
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
                
                # Calculate gaze direction
                gaze_x = gaze_y = 0.0
                if left_iris_points and right_iris_points:
                    left_iris_center = np.mean(left_iris_points, axis=0)
                    right_iris_center = np.mean(right_iris_points, axis=0)
                    left_eye_center = np.mean(left_eye_points, axis=0)
                    right_eye_center = np.mean(right_eye_points, axis=0)
                    
                    # Calculate relative positions
                    left_rel = left_iris_center - left_eye_center
                    right_rel = right_iris_center - right_eye_center
                    avg_rel = (left_rel + right_rel) / 2
                    
                    # Normalize
                    gaze_x = avg_rel[0] / 20.0
                    gaze_y = avg_rel[1] / 15.0
                    
                    # Clamp values
                    gaze_x = max(-1.0, min(1.0, gaze_x))
                    gaze_y = max(-1.0, min(1.0, gaze_y))
                
                # Detect gestures
                current_time = time.time()
                
                # Blink detection
                if avg_ear < BLINK_THRESHOLD:
                    if current_time - last_blink_time > blink_cooldown:
                        gesture_count += 1
                        last_blink_time = current_time
                        print(f"🎯 BLINK DETECTED! #{gesture_count} (EAR: {avg_ear:.3f})")
                
                # Gaze detection
                if abs(gaze_x) > GAZE_THRESHOLD:
                    direction = "LEFT" if gaze_x < -GAZE_THRESHOLD else "RIGHT"
                    print(f"👀 LOOKING {direction}! (gaze_x: {gaze_x:.3f})")
                
                if abs(gaze_y) > GAZE_THRESHOLD:
                    direction = "UP" if gaze_y < -GAZE_THRESHOLD else "DOWN"
                    print(f"👀 LOOKING {direction}! (gaze_y: {gaze_y:.3f})")
                
                # Draw visualizations
                # Eye contours
                cv2.polylines(frame, [left_eye_points], True, (0, 255, 0), 2)
                cv2.polylines(frame, [right_eye_points], True, (0, 255, 0), 2)
                
                # Iris centers
                if left_iris_points:
                    center = tuple(np.mean(left_iris_points, axis=0).astype(int))
                    cv2.circle(frame, center, 3, (255, 0, 0), -1)
                if right_iris_points:
                    center = tuple(np.mean(right_iris_points, axis=0).astype(int))
                    cv2.circle(frame, center, 3, (255, 0, 0), -1)
                
                # Display values
                cv2.putText(frame, f"L_EAR: {left_ear:.3f}", (10, 30), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
                cv2.putText(frame, f"R_EAR: {right_ear:.3f}", (10, 60), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
                cv2.putText(frame, f"AVG_EAR: {avg_ear:.3f}", (10, 90), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
                cv2.putText(frame, f"Gaze: ({gaze_x:.2f}, {gaze_y:.2f})", (10, 120), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
                cv2.putText(frame, f"Gestures: {gesture_count}", (10, 150), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
                
                # Blink indicator
                if avg_ear < BLINK_THRESHOLD:
                    cv2.putText(frame, "BLINK!", (200, 200), 
                               cv2.FONT_HERSHEY_SIMPLEX, 2.0, (0, 255, 255), 3)
                
                # Gaze indicators
                if abs(gaze_x) > GAZE_THRESHOLD or abs(gaze_y) > GAZE_THRESHOLD:
                    direction = ""
                    if abs(gaze_x) > GAZE_THRESHOLD:
                        direction += "LEFT" if gaze_x < 0 else "RIGHT"
                    if abs(gaze_y) > GAZE_THRESHOLD:
                        direction += " UP" if gaze_y < 0 else " DOWN"
                    
                    cv2.putText(frame, f"LOOK {direction}!", (200, 250), 
                               cv2.FONT_HERSHEY_SIMPLEX, 1.0, (255, 255, 0), 2)
        
        else:
            cv2.putText(frame, "No face detected", (10, 30), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
        
        # Instructions
        cv2.putText(frame, "Press 'q' to quit", (10, frame.shape[0] - 20), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
        
        cv2.imshow('MANTRAEYE - Simple Gesture Test', frame)
        
        key = cv2.waitKey(1) & 0xFF
        if key == ord('q'):
            break
    
    cap.release()
    cv2.destroyAllWindows()
    
    print(f"\n📊 Test Results:")
    print(f"  Total gestures detected: {gesture_count}")
    print(f"  Test completed successfully!")

if __name__ == "__main__":
    test_gestures()
