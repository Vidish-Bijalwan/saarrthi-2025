#!/usr/bin/env python3
"""
MANTRAEYE - Open Source Smart Glasses Eye Tracking System
A comprehensive eye tracking solution using MediaPipe and OpenCV.
"""

import cv2
import numpy as np
import mediapipe as mp
import time
import json
from typing import Dict, List, Tuple, Optional
import threading
import queue
import websockets
import asyncio
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class EyeTracker:
    """Main eye tracking class using MediaPipe Face Mesh."""
    
    def __init__(self):
        """Initialize the eye tracker."""
        self.mp_face_mesh = mp.solutions.face_mesh
        self.mp_drawing = mp.solutions.drawing_utils
        self.mp_drawing_styles = mp.solutions.drawing_styles
        
        # Face mesh model
        self.face_mesh = self.mp_face_mesh.FaceMesh(
            max_num_faces=1,
            refine_landmarks=True,
            min_detection_confidence=0.5,
            min_tracking_confidence=0.5
        )
        
        # Eye landmark indices (MediaPipe Face Mesh)
        self.LEFT_EYE_INDICES = [33, 7, 163, 144, 145, 153, 154, 155, 133, 173, 157, 158, 159, 160, 161, 246]
        self.RIGHT_EYE_INDICES = [362, 382, 381, 380, 374, 373, 390, 249, 263, 466, 388, 387, 386, 385, 384, 398]
        
        # Iris landmarks
        self.LEFT_IRIS_INDICES = [474, 475, 476, 477]
        self.RIGHT_IRIS_INDICES = [469, 470, 471, 472]
        
        # Calibration data
        self.calibration_data = {}
        self.is_calibrated = False
        
        # Tracking data
        self.gaze_data_queue = queue.Queue(maxsize=100)
        
    def get_eye_landmarks(self, landmarks, eye_indices: List[int], frame_shape: Tuple[int, int]) -> np.ndarray:
        """Extract eye landmarks from face mesh."""
        height, width = frame_shape[:2]
        eye_points = []
        
        for idx in eye_indices:
            landmark = landmarks.landmark[idx]
            x = int(landmark.x * width)
            y = int(landmark.y * height)
            eye_points.append([x, y])
            
        return np.array(eye_points, dtype=np.int32)
    
    def get_iris_center(self, landmarks, iris_indices: List[int], frame_shape: Tuple[int, int]) -> Tuple[int, int]:
        """Calculate iris center from iris landmarks."""
        height, width = frame_shape[:2]
        iris_points = []
        
        for idx in iris_indices:
            landmark = landmarks.landmark[idx]
            x = int(landmark.x * width)
            y = int(landmark.y * height)
            iris_points.append([x, y])
        
        iris_points = np.array(iris_points)
        center = np.mean(iris_points, axis=0).astype(int)
        return tuple(center)
    
    def calculate_gaze_direction(self, left_iris: Tuple[int, int], right_iris: Tuple[int, int], 
                               left_eye_region: np.ndarray, right_eye_region: np.ndarray) -> Dict:
        """Calculate gaze direction based on iris position relative to eye corners."""
        # Calculate eye centers
        left_eye_center = np.mean(left_eye_region, axis=0)
        right_eye_center = np.mean(right_eye_region, axis=0)
        
        # Calculate relative iris positions
        left_relative = (left_iris[0] - left_eye_center[0], left_iris[1] - left_eye_center[1])
        right_relative = (right_iris[0] - right_eye_center[0], right_iris[1] - right_eye_center[1])
        
        # Average the gaze direction
        avg_x = (left_relative[0] + right_relative[0]) / 2
        avg_y = (left_relative[1] + right_relative[1]) / 2
        
        # Normalize to -1 to 1 range (rough approximation)
        gaze_x = np.clip(avg_x / 20, -1, 1)  # Adjust divisor based on calibration
        gaze_y = np.clip(avg_y / 10, -1, 1)
        
        return {
            'gaze_x': gaze_x,
            'gaze_y': gaze_y,
            'left_iris': left_iris,
            'right_iris': right_iris,
            'timestamp': time.time()
        }
    
    def process_frame(self, frame: np.ndarray) -> Tuple[np.ndarray, Optional[Dict]]:
        """Process a single frame for eye tracking."""
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = self.face_mesh.process(rgb_frame)
        
        gaze_data = None
        
        if results.multi_face_landmarks:
            face_landmarks = results.multi_face_landmarks[0]
            
            # Get eye regions
            left_eye = self.get_eye_landmarks(face_landmarks, self.LEFT_EYE_INDICES, frame.shape)
            right_eye = self.get_eye_landmarks(face_landmarks, self.RIGHT_EYE_INDICES, frame.shape)
            
            # Get iris centers
            left_iris = self.get_iris_center(face_landmarks, self.LEFT_IRIS_INDICES, frame.shape)
            right_iris = self.get_iris_center(face_landmarks, self.RIGHT_IRIS_INDICES, frame.shape)
            
            # Calculate gaze direction
            gaze_data = self.calculate_gaze_direction(left_iris, right_iris, left_eye, right_eye)
            
            # Draw eye regions
            cv2.polylines(frame, [left_eye], True, (0, 255, 0), 1)
            cv2.polylines(frame, [right_eye], True, (0, 255, 0), 1)
            
            # Draw iris centers
            cv2.circle(frame, left_iris, 3, (255, 0, 0), -1)
            cv2.circle(frame, right_iris, 3, (255, 0, 0), -1)
            
            # Draw gaze direction indicator
            if gaze_data:
                center_x, center_y = frame.shape[1] // 2, frame.shape[0] // 2
                gaze_end_x = int(center_x + gaze_data['gaze_x'] * 100)
                gaze_end_y = int(center_y + gaze_data['gaze_y'] * 100)
                cv2.arrowedLine(frame, (center_x, center_y), (gaze_end_x, gaze_end_y), (0, 0, 255), 3)
                
                # Display gaze coordinates
                cv2.putText(frame, f"Gaze: ({gaze_data['gaze_x']:.2f}, {gaze_data['gaze_y']:.2f})", 
                           (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
        
        return frame, gaze_data

class MantraEyeApp:
    """Main application class for MANTRAEYE."""
    
    def __init__(self):
        """Initialize the application."""
        self.eye_tracker = EyeTracker()
        self.camera = None
        self.is_running = False
        self.websocket_server = None
        self.connected_clients = set()
        
    def initialize_camera(self, camera_index: int = 0) -> bool:
        """Initialize the camera."""
        try:
            self.camera = cv2.VideoCapture(camera_index)
            if not self.camera.isOpened():
                logger.error(f"Failed to open camera {camera_index}")
                return False
            
            # Set camera properties
            self.camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
            self.camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
            self.camera.set(cv2.CAP_PROP_FPS, 30)
            
            logger.info(f"Camera {camera_index} initialized successfully")
            return True
        except Exception as e:
            logger.error(f"Error initializing camera: {e}")
            return False
    
    async def websocket_handler(self, websocket, path):
        """Handle WebSocket connections."""
        self.connected_clients.add(websocket)
        logger.info(f"Client connected. Total clients: {len(self.connected_clients)}")
        
        try:
            await websocket.wait_closed()
        finally:
            self.connected_clients.remove(websocket)
            logger.info(f"Client disconnected. Total clients: {len(self.connected_clients)}")
    
    async def broadcast_gaze_data(self, gaze_data: Dict):
        """Broadcast gaze data to all connected WebSocket clients."""
        if self.connected_clients and gaze_data:
            message = json.dumps(gaze_data)
            disconnected = set()
            
            for client in self.connected_clients:
                try:
                    await client.send(message)
                except websockets.exceptions.ConnectionClosed:
                    disconnected.add(client)
            
            # Remove disconnected clients
            self.connected_clients -= disconnected
    
    def run_camera_loop(self):
        """Main camera processing loop."""
        if not self.initialize_camera():
            return
        
        logger.info("Starting camera loop...")
        fps_counter = 0
        fps_start_time = time.time()
        
        while self.is_running:
            ret, frame = self.camera.read()
            if not ret:
                logger.error("Failed to read frame from camera")
                break
            
            # Process frame for eye tracking
            processed_frame, gaze_data = self.eye_tracker.process_frame(frame)
            
            # Add FPS counter
            fps_counter += 1
            if fps_counter % 30 == 0:
                fps = 30 / (time.time() - fps_start_time)
                fps_start_time = time.time()
                cv2.putText(processed_frame, f"FPS: {fps:.1f}", (10, 60), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
            
            # Display frame
            cv2.imshow('MANTRAEYE - Eye Tracking', processed_frame)
            
            # Broadcast gaze data via WebSocket
            if gaze_data and self.connected_clients:
                asyncio.create_task(self.broadcast_gaze_data(gaze_data))
            
            # Handle key presses
            key = cv2.waitKey(1) & 0xFF
            if key == ord('q'):
                break
            elif key == ord('c'):
                logger.info("Calibration requested (not implemented yet)")
            elif key == ord('s'):
                if gaze_data:
                    logger.info(f"Saved gaze data: {gaze_data}")
        
        self.cleanup()
    
    def cleanup(self):
        """Clean up resources."""
        self.is_running = False
        if self.camera:
            self.camera.release()
        cv2.destroyAllWindows()
        logger.info("Cleanup completed")
    
    async def start_websocket_server(self, host: str = "localhost", port: int = 8765):
        """Start the WebSocket server."""
        self.websocket_server = await websockets.serve(
            self.websocket_handler, host, port
        )
        logger.info(f"WebSocket server started on ws://{host}:{port}")
    
    def run(self):
        """Run the main application."""
        logger.info("🚀 Starting MANTRAEYE Application")
        self.is_running = True
        
        # Start WebSocket server in background
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        
        async def main_async():
            await self.start_websocket_server()
            # Run camera loop in thread
            camera_thread = threading.Thread(target=self.run_camera_loop)
            camera_thread.start()
            
            # Keep the async loop running
            try:
                await asyncio.Future()  # Run forever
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

def main():
    """Main entry point."""
    print("🔮 MANTRAEYE - Open Source Smart Glasses Eye Tracking")
    print("=" * 60)
    print("Controls:")
    print("  'q' - Quit application")
    print("  'c' - Calibrate (future feature)")
    print("  's' - Save current gaze data")
    print("=" * 60)
    
    app = MantraEyeApp()
    app.run()

if __name__ == "__main__":
    main()
