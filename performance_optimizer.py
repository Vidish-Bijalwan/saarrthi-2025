#!/usr/bin/env python3
"""
MANTRAEYE - Performance Optimizer & AI Learning System (Recommendations 4-5)
GPU acceleration, frame optimization, and adaptive AI learning.
"""

import cv2
import numpy as np
import time
import threading
import queue
import json
import os
from typing import Dict, List, Tuple, Optional
import psutil
import mediapipe as mp
from collections import deque
import pickle

class PerformanceOptimizer:
    """Advanced performance optimization system."""
    
    def __init__(self):
        self.frame_buffer = queue.Queue(maxsize=3)
        self.result_buffer = queue.Queue(maxsize=5)
        
        # Performance metrics
        self.fps_history = deque(maxlen=30)
        self.processing_times = deque(maxlen=100)
        self.cpu_usage = deque(maxlen=20)
        self.memory_usage = deque(maxlen=20)
        
        # Optimization settings
        self.target_fps = 30
        self.adaptive_quality = True
        self.gpu_acceleration = False
        self.frame_skip = 1
        self.processing_threads = 2
        
        # Dynamic quality settings
        self.quality_levels = {
            'ultra': {'width': 1280, 'height': 720, 'detection_conf': 0.8},
            'high': {'width': 640, 'height': 480, 'detection_conf': 0.7},
            'medium': {'width': 480, 'height': 360, 'detection_conf': 0.6},
            'low': {'width': 320, 'height': 240, 'detection_conf': 0.5}
        }
        self.current_quality = 'high'
        
        # Threading
        self.processing_active = False
        self.processing_thread = None
        
        print("⚡ Performance Optimizer initialized")
        self.detect_gpu_support()
    
    def detect_gpu_support(self):
        """Detect and configure GPU acceleration."""
        try:
            # Check for CUDA support
            import tensorflow as tf
            gpus = tf.config.experimental.list_physical_devices('GPU')
            if gpus:
                self.gpu_acceleration = True
                print(f"🚀 GPU acceleration available: {len(gpus)} GPU(s) detected")
            else:
                print("💻 Using CPU processing (no GPU detected)")
        except ImportError:
            print("💻 TensorFlow not available, using CPU processing")
    
    def optimize_camera_settings(self, cap):
        """Optimize camera settings for performance."""
        quality = self.quality_levels[self.current_quality]
        
        # Set resolution
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, quality['width'])
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, quality['height'])
        
        # Set FPS
        cap.set(cv2.CAP_PROP_FPS, self.target_fps)
        
        # Reduce buffer size for lower latency
        cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        
        # Auto exposure and focus settings
        cap.set(cv2.CAP_PROP_AUTO_EXPOSURE, 0.25)
        cap.set(cv2.CAP_PROP_AUTOFOCUS, 1)
        
        print(f"📹 Camera optimized: {quality['width']}x{quality['height']} @ {self.target_fps}FPS")
    
    def start_threaded_processing(self, face_mesh):
        """Start threaded processing for better performance."""
        self.processing_active = True
        self.processing_thread = threading.Thread(
            target=self._processing_worker, 
            args=(face_mesh,),
            daemon=True
        )
        self.processing_thread.start()
        print("🔄 Threaded processing started")
    
    def stop_threaded_processing(self):
        """Stop threaded processing."""
        self.processing_active = False
        if self.processing_thread and self.processing_thread.is_alive():
            self.processing_thread.join(timeout=1.0)
        print("⏹️ Threaded processing stopped")
    
    def _processing_worker(self, face_mesh):
        """Worker thread for processing frames."""
        while self.processing_active:
            try:
                # Get frame from buffer
                frame_data = self.frame_buffer.get(timeout=0.1)
                if frame_data is None:
                    continue
                
                frame, timestamp = frame_data
                start_time = time.time()
                
                # Process frame
                rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                results = face_mesh.process(rgb_frame)
                
                processing_time = time.time() - start_time
                self.processing_times.append(processing_time)
                
                # Put result in buffer
                result_data = {
                    'results': results,
                    'timestamp': timestamp,
                    'processing_time': processing_time
                }
                
                if not self.result_buffer.full():
                    self.result_buffer.put(result_data)
                
            except queue.Empty:
                continue
            except Exception as e:
                print(f"⚠️ Processing error: {e}")
    
    def add_frame_for_processing(self, frame):
        """Add frame to processing queue."""
        timestamp = time.time()
        
        # Skip frames if buffer is full (maintain real-time performance)
        if not self.frame_buffer.full():
            self.frame_buffer.put((frame, timestamp))
        else:
            # Drop oldest frame
            try:
                self.frame_buffer.get_nowait()
                self.frame_buffer.put((frame, timestamp))
            except queue.Empty:
                pass
    
    def get_processed_result(self):
        """Get processed result from buffer."""
        try:
            return self.result_buffer.get_nowait()
        except queue.Empty:
            return None
    
    def update_performance_metrics(self, fps):
        """Update performance metrics."""
        self.fps_history.append(fps)
        
        # System metrics
        self.cpu_usage.append(psutil.cpu_percent())
        self.memory_usage.append(psutil.virtual_memory().percent)
        
        # Adaptive quality adjustment
        if self.adaptive_quality:
            self.adjust_quality_dynamically()
    
    def adjust_quality_dynamically(self):
        """Dynamically adjust quality based on performance."""
        if len(self.fps_history) < 10:
            return
        
        avg_fps = np.mean(list(self.fps_history)[-10:])
        avg_cpu = np.mean(list(self.cpu_usage)[-5:]) if self.cpu_usage else 0
        
        # Quality adjustment logic
        if avg_fps < self.target_fps * 0.8 or avg_cpu > 80:
            # Decrease quality
            quality_order = ['ultra', 'high', 'medium', 'low']
            current_idx = quality_order.index(self.current_quality)
            if current_idx < len(quality_order) - 1:
                self.current_quality = quality_order[current_idx + 1]
                print(f"📉 Quality reduced to: {self.current_quality}")
        
        elif avg_fps > self.target_fps * 1.1 and avg_cpu < 60:
            # Increase quality
            quality_order = ['low', 'medium', 'high', 'ultra']
            current_idx = quality_order.index(self.current_quality)
            if current_idx < len(quality_order) - 1:
                self.current_quality = quality_order[current_idx + 1]
                print(f"📈 Quality increased to: {self.current_quality}")
    
    def get_performance_stats(self):
        """Get current performance statistics."""
        return {
            'fps': np.mean(list(self.fps_history)) if self.fps_history else 0,
            'avg_processing_time': np.mean(list(self.processing_times)) if self.processing_times else 0,
            'cpu_usage': np.mean(list(self.cpu_usage)) if self.cpu_usage else 0,
            'memory_usage': np.mean(list(self.memory_usage)) if self.memory_usage else 0,
            'current_quality': self.current_quality,
            'gpu_acceleration': self.gpu_acceleration
        }

class GestureLearningAI:
    """AI system that learns and adapts to user's unique eye patterns."""
    
    def __init__(self):
        self.user_patterns = {}
        self.learning_data = {
            'blink_patterns': [],
            'gaze_patterns': [],
            'wink_patterns': [],
            'false_positives': [],
            'successful_gestures': []
        }
        
        # Learning parameters
        self.learning_rate = 0.1
        self.adaptation_threshold = 10  # Minimum samples before adaptation
        self.confidence_threshold = 0.7
        
        # Pattern recognition
        self.pattern_weights = {
            'ear_variance': 1.0,
            'gaze_stability': 1.0,
            'timing_consistency': 1.0,
            'eye_symmetry': 1.0
        }
        
        self.model_file = 'gesture_learning_model.pkl'
        self.load_learning_model()
        
        print("🧠 Gesture Learning AI initialized")
    
    def analyze_user_pattern(self, gesture_type: str, features: Dict):
        """Analyze and learn from user's gesture patterns."""
        if gesture_type not in self.user_patterns:
            self.user_patterns[gesture_type] = {
                'samples': [],
                'avg_features': {},
                'variance': {},
                'confidence': 0.0
            }
        
        pattern = self.user_patterns[gesture_type]
        pattern['samples'].append(features)
        
        # Keep only recent samples
        if len(pattern['samples']) > 50:
            pattern['samples'] = pattern['samples'][-50:]
        
        # Update average features
        if len(pattern['samples']) >= self.adaptation_threshold:
            self.update_pattern_statistics(gesture_type)
    
    def update_pattern_statistics(self, gesture_type: str):
        """Update statistical patterns for a gesture type."""
        pattern = self.user_patterns[gesture_type]
        samples = pattern['samples']
        
        if not samples:
            return
        
        # Calculate averages and variances
        feature_keys = samples[0].keys()
        avg_features = {}
        variances = {}
        
        for key in feature_keys:
            values = [sample[key] for sample in samples if key in sample]
            if values:
                avg_features[key] = np.mean(values)
                variances[key] = np.var(values)
        
        pattern['avg_features'] = avg_features
        pattern['variance'] = variances
        
        # Calculate confidence based on consistency
        consistency_score = self.calculate_consistency_score(samples)
        pattern['confidence'] = min(1.0, consistency_score)
        
        print(f"🎯 Updated {gesture_type} pattern: confidence={pattern['confidence']:.3f}")
    
    def calculate_consistency_score(self, samples: List[Dict]) -> float:
        """Calculate consistency score for gesture samples."""
        if len(samples) < 3:
            return 0.0
        
        # Analyze timing consistency
        timing_variance = 0.0
        if 'duration' in samples[0]:
            durations = [s['duration'] for s in samples if 'duration' in s]
            if durations:
                timing_variance = 1.0 / (1.0 + np.var(durations))
        
        # Analyze feature consistency
        feature_consistency = 0.0
        if 'ear_value' in samples[0]:
            ear_values = [s['ear_value'] for s in samples if 'ear_value' in s]
            if ear_values:
                feature_consistency = 1.0 / (1.0 + np.var(ear_values))
        
        # Combined consistency score
        return (timing_variance + feature_consistency) / 2.0
    
    def get_adaptive_threshold(self, gesture_type: str, base_threshold: float) -> float:
        """Get adaptive threshold based on learned patterns."""
        if gesture_type not in self.user_patterns:
            return base_threshold
        
        pattern = self.user_patterns[gesture_type]
        if pattern['confidence'] < self.confidence_threshold:
            return base_threshold
        
        # Adapt threshold based on user's average pattern
        if 'ear_value' in pattern['avg_features']:
            user_avg = pattern['avg_features']['ear_value']
            adaptation = (user_avg - base_threshold) * self.learning_rate
            adapted_threshold = base_threshold + adaptation
            
            # Ensure threshold stays within reasonable bounds
            return max(0.1, min(0.4, adapted_threshold))
        
        return base_threshold
    
    def predict_gesture_quality(self, gesture_type: str, current_features: Dict) -> float:
        """Predict the quality/confidence of a detected gesture."""
        if gesture_type not in self.user_patterns:
            return 0.5  # Default confidence
        
        pattern = self.user_patterns[gesture_type]
        if not pattern['avg_features']:
            return 0.5
        
        # Calculate similarity to learned pattern
        similarity_scores = []
        
        for feature_key in current_features:
            if feature_key in pattern['avg_features']:
                expected = pattern['avg_features'][feature_key]
                variance = pattern['variance'].get(feature_key, 1.0)
                current = current_features[feature_key]
                
                # Calculate normalized difference
                if variance > 0:
                    diff = abs(current - expected) / np.sqrt(variance)
                    similarity = np.exp(-diff)  # Gaussian similarity
                    similarity_scores.append(similarity)
        
        if similarity_scores:
            return np.mean(similarity_scores)
        
        return 0.5
    
    def record_gesture_feedback(self, gesture_type: str, features: Dict, 
                              was_successful: bool, user_confirmed: bool = False):
        """Record feedback about gesture detection accuracy."""
        feedback_data = {
            'gesture_type': gesture_type,
            'features': features,
            'successful': was_successful,
            'user_confirmed': user_confirmed,
            'timestamp': time.time()
        }
        
        if was_successful:
            self.learning_data['successful_gestures'].append(feedback_data)
            if user_confirmed:
                # High confidence learning sample
                self.analyze_user_pattern(gesture_type, features)
        else:
            self.learning_data['false_positives'].append(feedback_data)
        
        # Limit data size
        for key in self.learning_data:
            if len(self.learning_data[key]) > 200:
                self.learning_data[key] = self.learning_data[key][-200:]
    
    def get_learning_stats(self) -> Dict:
        """Get learning statistics."""
        total_gestures = len(self.learning_data['successful_gestures'])
        false_positives = len(self.learning_data['false_positives'])
        
        accuracy = 0.0
        if total_gestures + false_positives > 0:
            accuracy = total_gestures / (total_gestures + false_positives)
        
        return {
            'total_learned_gestures': total_gestures,
            'false_positives': false_positives,
            'accuracy': accuracy,
            'learned_patterns': len(self.user_patterns),
            'pattern_confidence': {
                gesture: pattern['confidence'] 
                for gesture, pattern in self.user_patterns.items()
            }
        }
    
    def save_learning_model(self):
        """Save the learned model to disk."""
        model_data = {
            'user_patterns': self.user_patterns,
            'learning_data': self.learning_data,
            'pattern_weights': self.pattern_weights
        }
        
        try:
            with open(self.model_file, 'wb') as f:
                pickle.dump(model_data, f)
            print(f"🧠 Learning model saved to {self.model_file}")
        except Exception as e:
            print(f"❌ Error saving learning model: {e}")
    
    def load_learning_model(self):
        """Load the learned model from disk."""
        if not os.path.exists(self.model_file):
            return
        
        try:
            with open(self.model_file, 'rb') as f:
                model_data = pickle.load(f)
            
            self.user_patterns = model_data.get('user_patterns', {})
            self.learning_data = model_data.get('learning_data', self.learning_data)
            self.pattern_weights = model_data.get('pattern_weights', self.pattern_weights)
            
            print(f"🧠 Learning model loaded: {len(self.user_patterns)} patterns")
        except Exception as e:
            print(f"⚠️ Error loading learning model: {e}")

class OptimizedGestureEngine:
    """Combined optimized gesture engine with AI learning."""
    
    def __init__(self):
        self.optimizer = PerformanceOptimizer()
        self.ai_learner = GestureLearningAI()
        
        # MediaPipe setup
        self.mp_face_mesh = mp.solutions.face_mesh
        self.face_mesh = self.mp_face_mesh.FaceMesh(
            max_num_faces=1,
            refine_landmarks=True,
            min_detection_confidence=0.7,
            min_tracking_confidence=0.7
        )
        
        # Performance tracking
        self.frame_count = 0
        self.last_fps_time = time.time()
        self.current_fps = 0
        
        print("🚀 Optimized Gesture Engine initialized")
    
    def initialize_camera(self):
        """Initialize optimized camera."""
        cap = cv2.VideoCapture(0)
        if cap.isOpened():
            self.optimizer.optimize_camera_settings(cap)
            self.optimizer.start_threaded_processing(self.face_mesh)
            return cap
        return None
    
    def process_frame_optimized(self, frame):
        """Process frame with optimization and AI learning."""
        self.frame_count += 1
        
        # Add frame for threaded processing
        self.optimizer.add_frame_for_processing(frame)
        
        # Get processed result
        result_data = self.optimizer.get_processed_result()
        
        if result_data:
            results = result_data['results']
            processing_time = result_data['processing_time']
            
            # Extract gesture features with AI enhancement
            gesture_data = self.extract_enhanced_features(results, frame.shape)
            
            # Update performance metrics
            current_time = time.time()
            if current_time - self.last_fps_time > 1.0:
                self.current_fps = self.frame_count / (current_time - self.last_fps_time)
                self.optimizer.update_performance_metrics(self.current_fps)
                self.frame_count = 0
                self.last_fps_time = current_time
            
            return gesture_data, processing_time
        
        return None, 0
    
    def extract_enhanced_features(self, results, frame_shape):
        """Extract enhanced gesture features with AI analysis."""
        if not results.multi_face_landmarks:
            return None
        
        landmarks = results.multi_face_landmarks[0]
        h, w = frame_shape[:2]
        
        # Extract basic features
        features = self.extract_basic_features(landmarks, h, w)
        
        if features:
            # AI-enhanced thresholds
            for gesture_type in ['blink', 'wink_left', 'wink_right']:
                if f'{gesture_type}_detected' in features:
                    # Get AI-adapted threshold
                    base_threshold = 0.22 if 'blink' in gesture_type else 0.19
                    adaptive_threshold = self.ai_learner.get_adaptive_threshold(
                        gesture_type, base_threshold
                    )
                    
                    # Re-evaluate detection with adaptive threshold
                    if gesture_type == 'blink':
                        features['blink_detected'] = features['avg_ear'] < adaptive_threshold
                    
                    # Predict gesture quality
                    if features[f'{gesture_type}_detected']:
                        quality = self.ai_learner.predict_gesture_quality(
                            gesture_type, features
                        )
                        features[f'{gesture_type}_quality'] = quality
        
        return features
    
    def extract_basic_features(self, landmarks, h, w):
        """Extract basic gesture features."""
        try:
            # Eye landmark indices
            LEFT_EYE = [33, 7, 163, 144, 145, 153]
            RIGHT_EYE = [362, 382, 381, 380, 374, 373]
            LEFT_IRIS = [474, 475, 476, 477]
            RIGHT_IRIS = [469, 470, 471, 472]
            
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
            avg_ear = (left_ear + right_ear) / 2.0
            
            # Gaze calculation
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
            left_eye_center = get_center(LEFT_EYE)
            right_eye_center = get_center(RIGHT_EYE)
            
            # Calculate gaze
            left_rel = left_iris - left_eye_center
            right_rel = right_iris - right_eye_center
            avg_rel = (left_rel + right_rel) / 2
            
            gaze_x = avg_rel[0] / 25.0
            gaze_y = avg_rel[1] / 20.0
            gaze_x = max(-1.0, min(1.0, gaze_x))
            gaze_y = max(-1.0, min(1.0, gaze_y))
            
            return {
                'left_ear': left_ear,
                'right_ear': right_ear,
                'avg_ear': avg_ear,
                'gaze_x': gaze_x,
                'gaze_y': gaze_y,
                'ear_variance': abs(left_ear - right_ear),
                'blink_detected': avg_ear < 0.22,
                'wink_left_detected': left_ear < 0.19 and right_ear > avg_ear,
                'wink_right_detected': right_ear < 0.19 and left_ear > avg_ear,
                'timestamp': time.time()
            }
            
        except Exception as e:
            print(f"⚠️ Feature extraction error: {e}")
            return None
    
    def cleanup(self):
        """Cleanup resources."""
        self.optimizer.stop_threaded_processing()
        self.ai_learner.save_learning_model()
        print("🧹 Optimized engine cleanup completed")

def demo_performance_system():
    """Demo the performance optimization system."""
    print("⚡ MANTRAEYE Performance Optimization Demo")
    print("=" * 50)
    
    engine = OptimizedGestureEngine()
    
    # Demo performance stats
    print("\n📊 Performance Statistics:")
    stats = engine.optimizer.get_performance_stats()
    for key, value in stats.items():
        print(f"  {key}: {value}")
    
    # Demo AI learning stats
    print("\n🧠 AI Learning Statistics:")
    ai_stats = engine.ai_learner.get_learning_stats()
    for key, value in ai_stats.items():
        print(f"  {key}: {value}")
    
    print("\n✅ Performance system demo completed!")
    engine.cleanup()

if __name__ == "__main__":
    demo_performance_system()
