#!/usr/bin/env python3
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
    cap = cv2.VideoCapture(0, 200)
    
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
        status_text = f"Frames: {frame_count} | Faces: {face_count}"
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
            filename = f"test_frame_{int(time.time())}.jpg"
            cv2.imwrite(filename, frame)
            print(f"📸 Saved frame: {filename}")
    
    # Cleanup
    cap.release()
    cv2.destroyAllWindows()
    
    print(f"\n📊 Test Results:")
    print(f"  Total frames: {frame_count}")
    print(f"  Faces detected: {face_count}")
    if frame_count > 0:
        detection_rate = (face_count / frame_count) * 100
        print(f"  Detection rate: {detection_rate:.1f}%")

if __name__ == "__main__":
    main()
