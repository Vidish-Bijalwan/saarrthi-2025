#!/usr/bin/env python3
"""
MANTRAEYE - Advanced Calibration System (Recommendation 1)
Personalized gesture thresholds for each user.
"""

import cv2
import numpy as np
import json
import os
import time
import mediapipe as mp
from typing import Dict, List, Tuple

class AdvancedCalibrationSystem:
    """Advanced calibration system for personalized gesture detection."""
    
    def __init__(self):
        self.mp_face_mesh = mp.solutions.face_mesh
        self.face_mesh = self.mp_face_mesh.FaceMesh(
            max_num_faces=1,
            refine_landmarks=True,
            min_detection_confidence=0.7,
            min_tracking_confidence=0.7
        )
        
        self.calibration_data = {
            'blink_threshold': 0.22,
            'gaze_threshold': 0.4,
            'wink_threshold': 0.19,
            'user_profile': 'default',
            'calibration_date': None,
            'eye_measurements': {},
            'gesture_samples': {}
        }
        
        self.config_file = 'mantraeye_calibration.json'
        self.load_calibration()
        
    def load_calibration(self):
        """Load existing calibration data."""
        if os.path.exists(self.config_file):
            try:
                with open(self.config_file, 'r') as f:
                    self.calibration_data.update(json.load(f))
                print(f"✅ Loaded calibration for user: {self.calibration_data['user_profile']}")
            except Exception as e:
                print(f"⚠️ Error loading calibration: {e}")
    
    def save_calibration(self):
        """Save calibration data."""
        self.calibration_data['calibration_date'] = time.time()
        try:
            with open(self.config_file, 'w') as f:
                json.dump(self.calibration_data, f, indent=2)
            print(f"✅ Calibration saved for user: {self.calibration_data['user_profile']}")
        except Exception as e:
            print(f"❌ Error saving calibration: {e}")
    
    def run_calibration(self, user_name: str = "default"):
        """Run comprehensive calibration process."""
        print("🎯 MANTRAEYE Advanced Calibration System")
        print("=" * 50)
        print(f"👤 User: {user_name}")
        print("📊 This will personalize gesture detection for maximum accuracy")
        print("=" * 50)
        
        self.calibration_data['user_profile'] = user_name
        
        # Initialize camera
        cap = cv2.VideoCapture(0)
        if not cap.isOpened():
            print("❌ Cannot open camera")
            return False
        
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        
        # Calibration steps
        steps = [
            ("baseline_measurement", "Baseline Eye Measurements"),
            ("blink_calibration", "Blink Detection Calibration"),
            ("gaze_calibration", "Gaze Direction Calibration"),
            ("wink_calibration", "Wink Detection Calibration")
        ]
        
        for step_func, step_name in steps:
            print(f"\n🔧 {step_name}")
            print("-" * 30)
            if not getattr(self, step_func)(cap):
                print(f"❌ {step_name} failed")
                cap.release()
                return False
        
        cap.release()
        cv2.destroyAllWindows()
        
        # Calculate personalized thresholds
        self.calculate_thresholds()
        self.save_calibration()
        
        print("\n🎉 Calibration Complete!")
        print(f"📊 Personalized Thresholds:")
        print(f"   Blink: {self.calibration_data['blink_threshold']:.3f}")
        print(f"   Gaze: {self.calibration_data['gaze_threshold']:.3f}")
        print(f"   Wink: {self.calibration_data['wink_threshold']:.3f}")
        
        return True
    
    def baseline_measurement(self, cap):
        """Measure baseline eye characteristics."""
        print("👁️ Look straight at the camera with normal expression")
        print("Press SPACE when ready, ESC to skip")
        
        baseline_samples = []
        collecting = False
        
        while len(baseline_samples) < 30:
            ret, frame = cap.read()
            if not ret:
                continue
            
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            results = self.face_mesh.process(rgb_frame)
            
            if results.multi_face_landmarks:
                landmarks = results.multi_face_landmarks[0]
                ear_data = self.extract_ear_data(landmarks, frame.shape)
                
                if collecting and ear_data:
                    baseline_samples.append(ear_data)
                    cv2.putText(frame, f"Collecting: {len(baseline_samples)}/30", 
                               (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
                
                cv2.putText(frame, "Look straight ahead - Press SPACE to start", 
                           (10, frame.shape[0] - 20), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
            
            cv2.imshow('Baseline Measurement', frame)
            
            key = cv2.waitKey(1) & 0xFF
            if key == ord(' '):
                collecting = True
            elif key == 27:  # ESC
                return True
        
        # Store baseline measurements
        if baseline_samples:
            avg_baseline = np.mean([s['avg_ear'] for s in baseline_samples])
            self.calibration_data['eye_measurements']['baseline_ear'] = float(avg_baseline)
            print(f"✅ Baseline EAR: {avg_baseline:.3f}")
        
        return True
    
    def blink_calibration(self, cap):
        """Calibrate blink detection."""
        print("👁️ Perform 10 deliberate blinks")
        print("Press SPACE to start, ESC to skip")
        
        blink_samples = []
        collecting = False
        
        while len(blink_samples) < 10:
            ret, frame = cap.read()
            if not ret:
                continue
            
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            results = self.face_mesh.process(rgb_frame)
            
            if results.multi_face_landmarks:
                landmarks = results.multi_face_landmarks[0]
                ear_data = self.extract_ear_data(landmarks, frame.shape)
                
                if collecting and ear_data:
                    # Detect blink (low EAR)
                    if ear_data['avg_ear'] < 0.25:
                        blink_samples.append(ear_data['avg_ear'])
                        cv2.putText(frame, f"Blink {len(blink_samples)}/10 detected!", 
                                   (10, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
                
                cv2.putText(frame, f"Blinks collected: {len(blink_samples)}/10", 
                           (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
                cv2.putText(frame, "Blink deliberately - Press SPACE to start", 
                           (10, frame.shape[0] - 20), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
            
            cv2.imshow('Blink Calibration', frame)
            
            key = cv2.waitKey(1) & 0xFF
            if key == ord(' '):
                collecting = True
            elif key == 27:  # ESC
                return True
        
        # Store blink samples
        if blink_samples:
            avg_blink_ear = np.mean(blink_samples)
            self.calibration_data['gesture_samples']['blink_ear'] = float(avg_blink_ear)
            print(f"✅ Average blink EAR: {avg_blink_ear:.3f}")
        
        return True
    
    def gaze_calibration(self, cap):
        """Calibrate gaze detection."""
        directions = ['center', 'left', 'right', 'up', 'down']
        gaze_samples = {}
        
        for direction in directions:
            print(f"👀 Look {direction.upper()} and hold for 3 seconds")
            print("Press SPACE when ready, ESC to skip")
            
            samples = []
            collecting = False
            start_time = None
            
            while len(samples) < 30:
                ret, frame = cap.read()
                if not ret:
                    continue
                
                rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                results = self.face_mesh.process(rgb_frame)
                
                if results.multi_face_landmarks:
                    landmarks = results.multi_face_landmarks[0]
                    gaze_data = self.extract_gaze_data(landmarks, frame.shape)
                    
                    if collecting and gaze_data:
                        if start_time is None:
                            start_time = time.time()
                        
                        elapsed = time.time() - start_time
                        if elapsed <= 3.0:
                            samples.append(gaze_data)
                            progress = int((elapsed / 3.0) * 100)
                            cv2.putText(frame, f"Hold {direction}: {progress}%", 
                                       (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
                        else:
                            break
                    
                    cv2.putText(frame, f"Look {direction.upper()} - Press SPACE to start", 
                               (10, frame.shape[0] - 20), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
                
                cv2.imshow('Gaze Calibration', frame)
                
                key = cv2.waitKey(1) & 0xFF
                if key == ord(' '):
                    collecting = True
                elif key == 27:  # ESC
                    return True
            
            # Store gaze samples
            if samples:
                avg_gaze_x = np.mean([s['gaze_x'] for s in samples])
                avg_gaze_y = np.mean([s['gaze_y'] for s in samples])
                gaze_samples[direction] = {
                    'gaze_x': float(avg_gaze_x),
                    'gaze_y': float(avg_gaze_y)
                }
                print(f"✅ {direction.capitalize()} gaze: ({avg_gaze_x:.3f}, {avg_gaze_y:.3f})")
        
        self.calibration_data['gesture_samples']['gaze_directions'] = gaze_samples
        return True
    
    def wink_calibration(self, cap):
        """Calibrate wink detection."""
        wink_types = ['left', 'right']
        wink_samples = {}
        
        for wink_type in wink_types:
            print(f"😉 Perform 5 {wink_type} winks")
            print("Press SPACE to start, ESC to skip")
            
            samples = []
            collecting = False
            
            while len(samples) < 5:
                ret, frame = cap.read()
                if not ret:
                    continue
                
                rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                results = self.face_mesh.process(rgb_frame)
                
                if results.multi_face_landmarks:
                    landmarks = results.multi_face_landmarks[0]
                    ear_data = self.extract_ear_data(landmarks, frame.shape)
                    
                    if collecting and ear_data:
                        # Detect wink based on EAR difference
                        ear_diff = abs(ear_data['left_ear'] - ear_data['right_ear'])
                        if ear_diff > 0.08:
                            if wink_type == 'left' and ear_data['left_ear'] < 0.2:
                                samples.append(ear_data)
                                cv2.putText(frame, f"Left wink {len(samples)}/5!", 
                                           (10, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
                            elif wink_type == 'right' and ear_data['right_ear'] < 0.2:
                                samples.append(ear_data)
                                cv2.putText(frame, f"Right wink {len(samples)}/5!", 
                                           (10, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
                    
                    cv2.putText(frame, f"Winks: {len(samples)}/5", 
                               (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
                    cv2.putText(frame, f"{wink_type.capitalize()} wink - Press SPACE to start", 
                               (10, frame.shape[0] - 20), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
                
                cv2.imshow('Wink Calibration', frame)
                
                key = cv2.waitKey(1) & 0xFF
                if key == ord(' '):
                    collecting = True
                elif key == 27:  # ESC
                    return True
            
            # Store wink samples
            if samples:
                if wink_type == 'left':
                    avg_ear = np.mean([s['left_ear'] for s in samples])
                else:
                    avg_ear = np.mean([s['right_ear'] for s in samples])
                wink_samples[f'{wink_type}_wink_ear'] = float(avg_ear)
                print(f"✅ {wink_type.capitalize()} wink EAR: {avg_ear:.3f}")
        
        self.calibration_data['gesture_samples']['winks'] = wink_samples
        return True
    
    def calculate_thresholds(self):
        """Calculate personalized thresholds based on calibration data."""
        samples = self.calibration_data['gesture_samples']
        
        # Blink threshold
        if 'blink_ear' in samples:
            # Set threshold slightly above average blink EAR
            self.calibration_data['blink_threshold'] = samples['blink_ear'] + 0.02
        
        # Gaze threshold
        if 'gaze_directions' in samples:
            gaze_dirs = samples['gaze_directions']
            max_gaze = 0
            for direction, data in gaze_dirs.items():
                if direction != 'center':
                    max_gaze = max(max_gaze, abs(data['gaze_x']), abs(data['gaze_y']))
            
            if max_gaze > 0:
                # Set threshold at 70% of maximum detected gaze
                self.calibration_data['gaze_threshold'] = max_gaze * 0.7
        
        # Wink threshold
        if 'winks' in samples:
            winks = samples['winks']
            if 'left_wink_ear' in winks and 'right_wink_ear' in winks:
                avg_wink_ear = (winks['left_wink_ear'] + winks['right_wink_ear']) / 2
                self.calibration_data['wink_threshold'] = avg_wink_ear + 0.01
    
    def extract_ear_data(self, landmarks, frame_shape):
        """Extract EAR data from landmarks."""
        try:
            h, w = frame_shape[:2]
            
            # Eye landmark indices
            LEFT_EYE = [33, 7, 163, 144, 145, 153]
            RIGHT_EYE = [362, 382, 381, 380, 374, 373]
            
            def get_ear(eye_indices):
                points = []
                for idx in eye_indices:
                    if idx < len(landmarks.landmark):
                        landmark = landmarks.landmark[idx]
                        x = int(landmark.x * w)
                        y = int(landmark.y * h)
                        points.append([x, y])
                
                if len(points) >= 6:
                    points = np.array(points)
                    A = np.linalg.norm(points[1] - points[5])
                    B = np.linalg.norm(points[2] - points[4])
                    C = np.linalg.norm(points[0] - points[3])
                    if C > 0:
                        return (A + B) / (2.0 * C)
                return 0.3
            
            left_ear = get_ear(LEFT_EYE)
            right_ear = get_ear(RIGHT_EYE)
            
            return {
                'left_ear': left_ear,
                'right_ear': right_ear,
                'avg_ear': (left_ear + right_ear) / 2.0
            }
        except:
            return None
    
    def extract_gaze_data(self, landmarks, frame_shape):
        """Extract gaze data from landmarks."""
        try:
            h, w = frame_shape[:2]
            
            # Iris indices
            LEFT_IRIS = [474, 475, 476, 477]
            RIGHT_IRIS = [469, 470, 471, 472]
            LEFT_EYE = [33, 7, 163, 144, 145, 153]
            RIGHT_EYE = [362, 382, 381, 380, 374, 373]
            
            def get_center(indices):
                points = []
                for idx in indices:
                    if idx < len(landmarks.landmark):
                        landmark = landmarks.landmark[idx]
                        x = int(landmark.x * w)
                        y = int(landmark.y * h)
                        points.append([x, y])
                return np.mean(points, axis=0) if points else np.array([0, 0])
            
            left_iris = get_center(LEFT_IRIS)
            right_iris = get_center(RIGHT_IRIS)
            left_eye = get_center(LEFT_EYE)
            right_eye = get_center(RIGHT_EYE)
            
            # Calculate relative positions
            left_rel = left_iris - left_eye
            right_rel = right_iris - right_eye
            avg_rel = (left_rel + right_rel) / 2
            
            # Normalize
            gaze_x = avg_rel[0] / 25.0
            gaze_y = avg_rel[1] / 20.0
            
            return {
                'gaze_x': max(-1.0, min(1.0, gaze_x)),
                'gaze_y': max(-1.0, min(1.0, gaze_y))
            }
        except:
            return None
    
    def get_thresholds(self):
        """Get current calibrated thresholds."""
        return {
            'blink_threshold': self.calibration_data['blink_threshold'],
            'gaze_threshold': self.calibration_data['gaze_threshold'],
            'wink_threshold': self.calibration_data['wink_threshold']
        }

def main():
    """Run calibration system."""
    calibrator = AdvancedCalibrationSystem()
    
    print("🎯 MANTRAEYE Advanced Calibration")
    user_name = input("👤 Enter your name (or press Enter for 'default'): ").strip()
    if not user_name:
        user_name = "default"
    
    if calibrator.run_calibration(user_name):
        print("\n🎉 Calibration completed successfully!")
        print("🚀 Your personalized settings have been saved.")
        print("📱 Run the main application to use your calibrated settings.")
    else:
        print("\n❌ Calibration failed. Please try again.")

if __name__ == "__main__":
    main()
