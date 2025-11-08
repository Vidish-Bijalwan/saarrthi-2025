#!/usr/bin/env python3
"""
MANTRAEYE with Advanced Eye Gesture Recognition
Enhanced eye tracking with comprehensive gesture detection and system control.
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
from eye_gestures import EyeGestureDetector, GestureType, EyeMetrics

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class EnhancedEyeTracker:
    """Enhanced eye tracker with gesture recognition capabilities."""
    
    def __init__(self):
        """Initialize the enhanced eye tracker."""
        self.mp_face_mesh = mp.solutions.face_mesh
        self.mp_drawing = mp.solutions.drawing_utils
        self.mp_drawing_styles = mp.solutions.drawing_styles
        
        # Face mesh model with refined landmarks
        self.face_mesh = self.mp_face_mesh.FaceMesh(
            max_num_faces=1,
            refine_landmarks=True,
            min_detection_confidence=0.7,
            min_tracking_confidence=0.7
        )
        
        # Enhanced landmark indices
        self.LEFT_EYE_INDICES = [33, 7, 163, 144, 145, 153, 154, 155, 133, 173, 157, 158, 159, 160, 161, 246]
        self.RIGHT_EYE_INDICES = [362, 382, 381, 380, 374, 373, 390, 249, 263, 466, 388, 387, 386, 385, 384, 398]
        self.LEFT_IRIS_INDICES = [474, 475, 476, 477]
        self.RIGHT_IRIS_INDICES = [469, 470, 471, 472]
        
        # Eyebrow landmarks for advanced gestures
        self.LEFT_EYEBROW_INDICES = [70, 63, 105, 66, 107, 55, 65, 52, 53, 46]
        self.RIGHT_EYEBROW_INDICES = [296, 334, 293, 300, 276, 283, 282, 295, 285, 336]
        
        # Initialize gesture detector
        self.gesture_detector = EyeGestureDetector()
        
        # Enhanced tracking data
        self.gaze_data_queue = queue.Queue(maxsize=100)
        self.gesture_queue = queue.Queue(maxsize=50)
        
        # Performance metrics
        self.frame_count = 0
        self.gesture_count = 0
        self.last_fps_time = time.time()
        
    def calculate_eye_aspect_ratio(self, eye_landmarks: np.ndarray) -> float:
        """Calculate Eye Aspect Ratio for blink detection."""
        if len(eye_landmarks) < 6:
            return 0.3
        
        # Get key points for EAR calculation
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
        except:
            pass
        
        return 0.3  # Default value
    
    def calculate_eye_area(self, eye_landmarks: np.ndarray) -> float:
        """Calculate eye area using convex hull."""
        if len(eye_landmarks) < 6:
            return 0.0
        
        try:
            hull = cv2.convexHull(eye_landmarks)
            area = cv2.contourArea(hull)
            return area
        except:
            return 0.0
    
    def get_enhanced_landmarks(self, landmarks, indices: List[int], frame_shape: Tuple[int, int]) -> np.ndarray:
        """Extract enhanced landmarks with error handling."""
        height, width = frame_shape[:2]
        points = []
        
        for idx in indices:
            try:
                if idx < len(landmarks.landmark):
                    landmark = landmarks.landmark[idx]
                    x = int(landmark.x * width)
                    y = int(landmark.y * height)
                    points.append([x, y])
            except:
                continue
        
        return np.array(points, dtype=np.int32) if points else np.array([])
    
    def extract_comprehensive_metrics(self, landmarks, gaze_data: Dict, frame_shape: Tuple[int, int]) -> EyeMetrics:
        """Extract comprehensive eye metrics for gesture detection."""
        # Get eye regions
        left_eye = self.get_enhanced_landmarks(landmarks, self.LEFT_EYE_INDICES, frame_shape)
        right_eye = self.get_enhanced_landmarks(landmarks, self.RIGHT_EYE_INDICES, frame_shape)
        left_eyebrow = self.get_enhanced_landmarks(landmarks, self.LEFT_EYEBROW_INDICES, frame_shape)
        right_eyebrow = self.get_enhanced_landmarks(landmarks, self.RIGHT_EYEBROW_INDICES, frame_shape)
        
        # Calculate metrics
        left_ear = self.calculate_eye_aspect_ratio(left_eye) if len(left_eye) > 5 else 0.3
        right_ear = self.calculate_eye_aspect_ratio(right_eye) if len(right_eye) > 5 else 0.3
        left_area = self.calculate_eye_area(left_eye)
        right_area = self.calculate_eye_area(right_eye)
        
        # Calculate eyebrow distance (for eyebrow raise detection)
        eyebrow_distance = 0.0
        if len(left_eyebrow) > 0 and len(left_eye) > 0:
            try:
                left_eyebrow_center = np.mean(left_eyebrow, axis=0)
                left_eye_center = np.mean(left_eye, axis=0)
                eyebrow_distance = np.linalg.norm(left_eyebrow_center - left_eye_center)
            except:
                pass
        
        # Calculate eye distance (for wide eyes detection)
        eye_distance = 0.0
        if len(left_eye) > 0 and len(right_eye) > 0:
            try:
                left_center = np.mean(left_eye, axis=0)
                right_center = np.mean(right_eye, axis=0)
                eye_distance = np.linalg.norm(left_center - right_center)
            except:
                pass
        
        return EyeMetrics(
            left_eye_aspect_ratio=left_ear,
            right_eye_aspect_ratio=right_ear,
            left_eye_area=left_area,
            right_eye_area=right_area,
            gaze_x=gaze_data.get('gaze_x', 0.0),
            gaze_y=gaze_data.get('gaze_y', 0.0),
            eyebrow_distance=eyebrow_distance,
            eye_distance=eye_distance,
            timestamp=time.time()
        )
    
    def process_frame_with_gestures(self, frame: np.ndarray) -> Tuple[np.ndarray, Optional[Dict], List[GestureType]]:
        """Process frame with enhanced gesture detection."""
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = self.face_mesh.process(rgb_frame)
        
        gaze_data = None
        detected_gestures = []
        
        if results.multi_face_landmarks:
            face_landmarks = results.multi_face_landmarks[0]
            
            # Get eye regions and iris centers
            left_eye = self.get_enhanced_landmarks(face_landmarks, self.LEFT_EYE_INDICES, frame.shape)
            right_eye = self.get_enhanced_landmarks(face_landmarks, self.RIGHT_EYE_INDICES, frame.shape)
            left_iris = self.get_iris_center(face_landmarks, self.LEFT_IRIS_INDICES, frame.shape)
            right_iris = self.get_iris_center(face_landmarks, self.RIGHT_IRIS_INDICES, frame.shape)
            
            # Calculate gaze direction
            if len(left_eye) > 0 and len(right_eye) > 0:
                gaze_data = self.calculate_gaze_direction(left_iris, right_iris, left_eye, right_eye)
                
                # Extract comprehensive metrics
                metrics = self.extract_comprehensive_metrics(face_landmarks, gaze_data, frame.shape)
                
                # Detect gestures
                detected_gestures = self.gesture_detector.process_eye_data(gaze_data, face_landmarks)
                
                # Execute gesture actions
                if detected_gestures:
                    self.gesture_detector.execute_gesture_actions(detected_gestures)
                    self.gesture_count += len(detected_gestures)
            
            # Enhanced visualization
            self.draw_enhanced_overlays(frame, left_eye, right_eye, left_iris, right_iris, 
                                      gaze_data, detected_gestures, face_landmarks)
        
        self.frame_count += 1
        return frame, gaze_data, detected_gestures
    
    def get_iris_center(self, landmarks, iris_indices: List[int], frame_shape: Tuple[int, int]) -> Tuple[int, int]:
        """Calculate iris center from iris landmarks."""
        height, width = frame_shape[:2]
        iris_points = []
        
        for idx in iris_indices:
            try:
                if idx < len(landmarks.landmark):
                    landmark = landmarks.landmark[idx]
                    x = int(landmark.x * width)
                    y = int(landmark.y * height)
                    iris_points.append([x, y])
            except:
                continue
        
        if iris_points:
            iris_points = np.array(iris_points)
            center = np.mean(iris_points, axis=0).astype(int)
            return tuple(center)
        
        return (0, 0)
    
    def calculate_gaze_direction(self, left_iris: Tuple[int, int], right_iris: Tuple[int, int], 
                               left_eye_region: np.ndarray, right_eye_region: np.ndarray) -> Dict:
        """Calculate enhanced gaze direction."""
        if len(left_eye_region) == 0 or len(right_eye_region) == 0:
            return {'gaze_x': 0.0, 'gaze_y': 0.0, 'left_iris': left_iris, 'right_iris': right_iris, 'timestamp': time.time()}
        
        # Calculate eye centers
        left_eye_center = np.mean(left_eye_region, axis=0)
        right_eye_center = np.mean(right_eye_region, axis=0)
        
        # Calculate relative iris positions
        left_relative = (left_iris[0] - left_eye_center[0], left_iris[1] - left_eye_center[1])
        right_relative = (right_iris[0] - right_eye_center[0], right_iris[1] - right_eye_center[1])
        
        # Average the gaze direction
        avg_x = (left_relative[0] + right_relative[0]) / 2
        avg_y = (left_relative[1] + right_relative[1]) / 2
        
        # Enhanced normalization with adaptive scaling
        eye_width = np.linalg.norm(left_eye_center - right_eye_center)
        scale_factor = max(20, eye_width * 0.3)  # Adaptive scaling
        
        gaze_x = np.clip(avg_x / scale_factor, -1, 1)
        gaze_y = np.clip(avg_y / (scale_factor * 0.5), -1, 1)
        
        return {
            'gaze_x': gaze_x,
            'gaze_y': gaze_y,
            'left_iris': left_iris,
            'right_iris': right_iris,
            'timestamp': time.time(),
            'confidence': min(1.0, eye_width / 50.0)  # Confidence based on face size
        }
    
    def draw_enhanced_overlays(self, frame: np.ndarray, left_eye: np.ndarray, right_eye: np.ndarray,
                             left_iris: Tuple[int, int], right_iris: Tuple[int, int],
                             gaze_data: Optional[Dict], gestures: List[GestureType], landmarks):
        """Draw enhanced visualization overlays."""
        # Draw eye regions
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
        if gaze_data:
            center_x, center_y = frame.shape[1] // 2, frame.shape[0] // 2
            gaze_end_x = int(center_x + gaze_data['gaze_x'] * 150)
            gaze_end_y = int(center_y + gaze_data['gaze_y'] * 100)
            
            # Gaze arrow with confidence-based thickness
            confidence = gaze_data.get('confidence', 1.0)
            thickness = max(2, int(confidence * 4))
            cv2.arrowedLine(frame, (center_x, center_y), (gaze_end_x, gaze_end_y), 
                           (0, 0, 255), thickness)
            
            # Display gaze coordinates
            cv2.putText(frame, f"Gaze: ({gaze_data['gaze_x']:.2f}, {gaze_data['gaze_y']:.2f})", 
                       (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
            
            # Display confidence
            cv2.putText(frame, f"Confidence: {confidence:.2f}", 
                       (10, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
        
        # Display detected gestures
        if gestures:
            y_offset = 90
            for gesture in gestures[-3:]:  # Show last 3 gestures
                gesture_text = f"Gesture: {gesture.value}"
                cv2.putText(frame, gesture_text, (10, y_offset), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)
                y_offset += 25
        
        # Display performance metrics
        current_time = time.time()
        if current_time - self.last_fps_time > 1.0:
            fps = self.frame_count / (current_time - self.last_fps_time)
            self.frame_count = 0
            self.last_fps_time = current_time
            
            cv2.putText(frame, f"FPS: {fps:.1f}", (frame.shape[1] - 120, 30), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
        
        # Display gesture count
        cv2.putText(frame, f"Gestures: {self.gesture_count}", (frame.shape[1] - 150, 60), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)

class MantraEyeGestureApp:
    """Main application with gesture recognition."""
    
    def __init__(self):
        """Initialize the gesture-enabled application."""
        self.eye_tracker = EnhancedEyeTracker()
        self.camera = None
        self.is_running = False
        self.websocket_server = None
        self.connected_clients = set()
        
        # Load gesture configuration
        self.eye_tracker.gesture_detector.load_configuration()
        
    def initialize_camera(self, camera_index: int = 0) -> bool:
        """Initialize camera with enhanced settings."""
        try:
            self.camera = cv2.VideoCapture(camera_index)
            if not self.camera.isOpened():
                logger.error(f"Failed to open camera {camera_index}")
                return False
            
            # Enhanced camera properties
            self.camera.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
            self.camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
            self.camera.set(cv2.CAP_PROP_FPS, 30)
            self.camera.set(cv2.CAP_PROP_AUTOFOCUS, 1)
            
            logger.info(f"Camera {camera_index} initialized with enhanced settings")
            return True
        except Exception as e:
            logger.error(f"Error initializing camera: {e}")
            return False
    
    def run_enhanced_camera_loop(self):
        """Enhanced camera processing loop with gesture recognition."""
        if not self.initialize_camera():
            return
        
        logger.info("Starting enhanced camera loop with gesture recognition...")
        
        # Display available gestures
        print("\n🎯 Active Eye Gestures:")
        for gesture_type, config in self.eye_tracker.gesture_detector.gesture_configs.items():
            if config.enabled:
                print(f"  ✅ {gesture_type.value:<15} → {config.action.value:<20} | {config.description}")
        
        while self.is_running:
            ret, frame = self.camera.read()
            if not ret:
                logger.error("Failed to read frame from camera")
                break
            
            # Process frame with gesture detection
            processed_frame, gaze_data, gestures = self.eye_tracker.process_frame_with_gestures(frame)
            
            # Display frame
            cv2.imshow('MANTRAEYE - Enhanced Eye Tracking with Gestures', processed_frame)
            
            # Broadcast enhanced data via WebSocket
            if gaze_data and self.connected_clients:
                enhanced_data = gaze_data.copy()
                enhanced_data['gestures'] = [g.value for g in gestures]
                enhanced_data['gesture_stats'] = self.eye_tracker.gesture_detector.get_gesture_stats()
                asyncio.create_task(self.broadcast_gaze_data(enhanced_data))
            
            # Handle key presses
            key = cv2.waitKey(1) & 0xFF
            if key == ord('q'):
                break
            elif key == ord('c'):
                logger.info("Starting calibration...")
                threading.Thread(target=self.eye_tracker.gesture_detector.calibrate).start()
            elif key == ord('s'):
                if gaze_data:
                    logger.info(f"Saved gaze data: {gaze_data}")
            elif key == ord('g'):
                stats = self.eye_tracker.gesture_detector.get_gesture_stats()
                logger.info(f"Gesture statistics: {stats}")
            elif key == ord('r'):
                # Reset gesture statistics
                self.eye_tracker.gesture_detector.gesture_history.clear()
                self.eye_tracker.gesture_count = 0
                logger.info("Gesture statistics reset")
        
        self.cleanup()
    
    async def broadcast_gaze_data(self, gaze_data: Dict):
        """Broadcast enhanced gaze data to WebSocket clients."""
        if self.connected_clients and gaze_data:
            message = json.dumps(gaze_data, default=str)
            disconnected = set()
            
            for client in self.connected_clients:
                try:
                    await client.send(message)
                except websockets.exceptions.ConnectionClosed:
                    disconnected.add(client)
            
            self.connected_clients -= disconnected
    
    async def websocket_handler(self, websocket, path):
        """Enhanced WebSocket handler."""
        self.connected_clients.add(websocket)
        logger.info(f"Client connected. Total clients: {len(self.connected_clients)}")
        
        # Send initial configuration
        config_data = {
            'type': 'config',
            'gestures': {g.value: {
                'action': c.action.value,
                'enabled': c.enabled,
                'description': c.description
            } for g, c in self.eye_tracker.gesture_detector.gesture_configs.items()}
        }
        
        try:
            await websocket.send(json.dumps(config_data))
            await websocket.wait_closed()
        finally:
            self.connected_clients.remove(websocket)
            logger.info(f"Client disconnected. Total clients: {len(self.connected_clients)}")
    
    def cleanup(self):
        """Enhanced cleanup with configuration saving."""
        self.is_running = False
        if self.camera:
            self.camera.release()
        cv2.destroyAllWindows()
        
        # Save gesture configuration
        self.eye_tracker.gesture_detector.save_configuration()
        
        logger.info("Enhanced cleanup completed")
    
    def run(self):
        """Run the enhanced application."""
        logger.info("🚀 Starting MANTRAEYE with Advanced Gesture Recognition")
        self.is_running = True
        
        # Start WebSocket server
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        
        async def main_async():
            await self.start_websocket_server()
            camera_thread = threading.Thread(target=self.run_enhanced_camera_loop)
            camera_thread.start()
            
            try:
                await asyncio.Future()
            except KeyboardInterrupt:
                logger.info("Shutting down...")
                self.is_running = False
                camera_thread.join()
        
        try:
            loop.run_until_complete(main_async())
        except KeyboardInterrupt:
            logger.info("Application interrupted by user")
        finally:
            self.cleanup()
    
    async def start_websocket_server(self, host: str = "localhost", port: int = 8765):
        """Start enhanced WebSocket server."""
        self.websocket_server = await websockets.serve(
            self.websocket_handler, host, port
        )
        logger.info(f"Enhanced WebSocket server started on ws://{host}:{port}")

def main():
    """Main entry point for enhanced application."""
    print("🔮 MANTRAEYE - Advanced Eye Tracking with Gesture Recognition")
    print("=" * 70)
    print("Enhanced Controls:")
    print("  'q' - Quit application")
    print("  'c' - Start calibration")
    print("  's' - Save current gaze data")
    print("  'g' - Show gesture statistics")
    print("  'r' - Reset gesture statistics")
    print("=" * 70)
    
    app = MantraEyeGestureApp()
    app.run()

if __name__ == "__main__":
    main()
