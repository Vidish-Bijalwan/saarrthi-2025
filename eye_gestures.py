#!/usr/bin/env python3
"""
Eye Gesture Recognition System for MANTRAEYE
Advanced eye gesture detection and system control interface.
"""

import cv2
import numpy as np
import time
import json
import threading
from typing import Dict, List, Tuple, Optional, Callable
from dataclasses import dataclass
from enum import Enum
import subprocess
import os
import pyautogui
from collections import deque
import logging

logger = logging.getLogger(__name__)

class GestureType(Enum):
    """Enumeration of supported eye gestures."""
    BLINK = "blink"
    DOUBLE_BLINK = "double_blink"
    LONG_BLINK = "long_blink"
    WINK_LEFT = "wink_left"
    WINK_RIGHT = "wink_right"
    LOOK_LEFT = "look_left"
    LOOK_RIGHT = "look_right"
    LOOK_UP = "look_up"
    LOOK_DOWN = "look_down"
    GAZE_HOLD = "gaze_hold"
    RAPID_BLINK = "rapid_blink"
    EYEBROW_RAISE = "eyebrow_raise"
    SQUINT = "squint"
    WIDE_EYES = "wide_eyes"
    CIRCULAR_GAZE = "circular_gaze"

class SystemAction(Enum):
    """System actions that can be triggered by gestures."""
    CLICK = "click"
    DOUBLE_CLICK = "double_click"
    RIGHT_CLICK = "right_click"
    SCROLL_UP = "scroll_up"
    SCROLL_DOWN = "scroll_down"
    VOLUME_UP = "volume_up"
    VOLUME_DOWN = "volume_down"
    VOLUME_MUTE = "volume_mute"
    BRIGHTNESS_UP = "brightness_up"
    BRIGHTNESS_DOWN = "brightness_down"
    SCREENSHOT = "screenshot"
    COPY = "copy"
    PASTE = "paste"
    UNDO = "undo"
    REDO = "redo"
    CLOSE_WINDOW = "close_window"
    MINIMIZE_WINDOW = "minimize_window"
    MAXIMIZE_WINDOW = "maximize_window"
    SWITCH_WINDOW = "switch_window"
    OPEN_TERMINAL = "open_terminal"
    OPEN_BROWSER = "open_browser"
    LOCK_SCREEN = "lock_screen"
    POWER_OFF = "power_off"
    CUSTOM_COMMAND = "custom_command"

@dataclass
class GestureConfig:
    """Configuration for a specific gesture."""
    gesture_type: GestureType
    action: SystemAction
    threshold: float
    duration_min: float
    duration_max: float
    cooldown: float
    enabled: bool = True
    custom_command: str = ""
    description: str = ""

@dataclass
class EyeMetrics:
    """Eye measurement data for gesture detection."""
    left_eye_aspect_ratio: float
    right_eye_aspect_ratio: float
    left_eye_area: float
    right_eye_area: float
    gaze_x: float
    gaze_y: float
    eyebrow_distance: float
    eye_distance: float
    timestamp: float

class EyeGestureDetector:
    """Advanced eye gesture detection and classification."""
    
    def __init__(self):
        """Initialize the gesture detector."""
        self.gesture_history = deque(maxlen=100)
        self.eye_metrics_history = deque(maxlen=50)
        self.last_gesture_time = {}
        self.gesture_state = {}
        
        # Gesture detection thresholds
        self.EAR_THRESHOLD = 0.25  # Eye Aspect Ratio for blink detection
        self.EAR_CONSEC_FRAMES = 3
        self.WINK_THRESHOLD = 0.20
        self.GAZE_THRESHOLD = 0.3
        self.HOLD_DURATION = 1.0
        
        # Calibration data
        self.baseline_metrics = None
        self.is_calibrated = False
        
        # Initialize gesture configurations
        self.gesture_configs = self._initialize_default_gestures()
        
        # System action handlers
        self.action_handlers = self._initialize_action_handlers()
        
    def _initialize_default_gestures(self) -> Dict[GestureType, GestureConfig]:
        """Initialize default gesture configurations."""
        return {
            GestureType.BLINK: GestureConfig(
                GestureType.BLINK, SystemAction.CLICK, 0.25, 0.1, 0.5, 1.0,
                description="Single blink to click"
            ),
            GestureType.DOUBLE_BLINK: GestureConfig(
                GestureType.DOUBLE_BLINK, SystemAction.DOUBLE_CLICK, 0.25, 0.1, 1.0, 2.0,
                description="Double blink to double-click"
            ),
            GestureType.LONG_BLINK: GestureConfig(
                GestureType.LONG_BLINK, SystemAction.RIGHT_CLICK, 0.25, 1.0, 3.0, 2.0,
                description="Long blink for right-click"
            ),
            GestureType.WINK_LEFT: GestureConfig(
                GestureType.WINK_LEFT, SystemAction.SCROLL_UP, 0.20, 0.2, 1.0, 1.0,
                description="Left wink to scroll up"
            ),
            GestureType.WINK_RIGHT: GestureConfig(
                GestureType.WINK_RIGHT, SystemAction.SCROLL_DOWN, 0.20, 0.2, 1.0, 1.0,
                description="Right wink to scroll down"
            ),
            GestureType.LOOK_LEFT: GestureConfig(
                GestureType.LOOK_LEFT, SystemAction.VOLUME_DOWN, 0.4, 0.5, 2.0, 1.0,
                description="Look left to decrease volume"
            ),
            GestureType.LOOK_RIGHT: GestureConfig(
                GestureType.LOOK_RIGHT, SystemAction.VOLUME_UP, 0.4, 0.5, 2.0, 1.0,
                description="Look right to increase volume"
            ),
            GestureType.LOOK_UP: GestureConfig(
                GestureType.LOOK_UP, SystemAction.BRIGHTNESS_UP, 0.4, 0.5, 2.0, 1.0,
                description="Look up to increase brightness"
            ),
            GestureType.LOOK_DOWN: GestureConfig(
                GestureType.LOOK_DOWN, SystemAction.BRIGHTNESS_DOWN, 0.4, 0.5, 2.0, 1.0,
                description="Look down to decrease brightness"
            ),
            GestureType.RAPID_BLINK: GestureConfig(
                GestureType.RAPID_BLINK, SystemAction.SCREENSHOT, 0.25, 0.05, 2.0, 3.0,
                description="Rapid blinking to take screenshot"
            ),
            GestureType.GAZE_HOLD: GestureConfig(
                GestureType.GAZE_HOLD, SystemAction.SWITCH_WINDOW, 0.1, 2.0, 5.0, 3.0,
                description="Hold gaze to switch windows"
            ),
        }
    
    def _initialize_action_handlers(self) -> Dict[SystemAction, Callable]:
        """Initialize system action handlers."""
        return {
            SystemAction.CLICK: self._handle_click,
            SystemAction.DOUBLE_CLICK: self._handle_double_click,
            SystemAction.RIGHT_CLICK: self._handle_right_click,
            SystemAction.SCROLL_UP: self._handle_scroll_up,
            SystemAction.SCROLL_DOWN: self._handle_scroll_down,
            SystemAction.VOLUME_UP: self._handle_volume_up,
            SystemAction.VOLUME_DOWN: self._handle_volume_down,
            SystemAction.VOLUME_MUTE: self._handle_volume_mute,
            SystemAction.BRIGHTNESS_UP: self._handle_brightness_up,
            SystemAction.BRIGHTNESS_DOWN: self._handle_brightness_down,
            SystemAction.SCREENSHOT: self._handle_screenshot,
            SystemAction.COPY: self._handle_copy,
            SystemAction.PASTE: self._handle_paste,
            SystemAction.UNDO: self._handle_undo,
            SystemAction.REDO: self._handle_redo,
            SystemAction.CLOSE_WINDOW: self._handle_close_window,
            SystemAction.MINIMIZE_WINDOW: self._handle_minimize_window,
            SystemAction.MAXIMIZE_WINDOW: self._handle_maximize_window,
            SystemAction.SWITCH_WINDOW: self._handle_switch_window,
            SystemAction.OPEN_TERMINAL: self._handle_open_terminal,
            SystemAction.OPEN_BROWSER: self._handle_open_browser,
            SystemAction.LOCK_SCREEN: self._handle_lock_screen,
            SystemAction.CUSTOM_COMMAND: self._handle_custom_command,
        }
    
    def calculate_eye_aspect_ratio(self, eye_landmarks: np.ndarray) -> float:
        """Calculate Eye Aspect Ratio (EAR) for blink detection."""
        if len(eye_landmarks) < 6:
            return 0.0
        
        # Vertical eye landmarks
        A = np.linalg.norm(eye_landmarks[1] - eye_landmarks[5])
        B = np.linalg.norm(eye_landmarks[2] - eye_landmarks[4])
        
        # Horizontal eye landmark
        C = np.linalg.norm(eye_landmarks[0] - eye_landmarks[3])
        
        # Eye aspect ratio
        ear = (A + B) / (2.0 * C)
        return ear
    
    def calculate_eye_area(self, eye_landmarks: np.ndarray) -> float:
        """Calculate eye area using convex hull."""
        if len(eye_landmarks) < 6:
            return 0.0
        
        hull = cv2.convexHull(eye_landmarks)
        area = cv2.contourArea(hull)
        return area
    
    def extract_eye_metrics(self, face_landmarks, gaze_data: Dict) -> EyeMetrics:
        """Extract comprehensive eye metrics from face landmarks."""
        # This would be integrated with the main eye tracker
        # For now, we'll use placeholder values that would come from the main tracker
        
        # In real implementation, these would be calculated from MediaPipe landmarks
        left_ear = 0.3  # Placeholder
        right_ear = 0.3  # Placeholder
        left_area = 100.0  # Placeholder
        right_area = 100.0  # Placeholder
        eyebrow_dist = 50.0  # Placeholder
        eye_dist = 80.0  # Placeholder
        
        return EyeMetrics(
            left_eye_aspect_ratio=left_ear,
            right_eye_aspect_ratio=right_ear,
            left_eye_area=left_area,
            right_eye_area=right_area,
            gaze_x=gaze_data.get('gaze_x', 0.0),
            gaze_y=gaze_data.get('gaze_y', 0.0),
            eyebrow_distance=eyebrow_dist,
            eye_distance=eye_dist,
            timestamp=time.time()
        )
    
    def detect_blink(self, metrics: EyeMetrics) -> bool:
        """Detect single blink gesture."""
        avg_ear = (metrics.left_eye_aspect_ratio + metrics.right_eye_aspect_ratio) / 2.0
        return avg_ear < self.EAR_THRESHOLD
    
    def detect_wink(self, metrics: EyeMetrics) -> Optional[str]:
        """Detect wink gestures."""
        left_closed = metrics.left_eye_aspect_ratio < self.WINK_THRESHOLD
        right_closed = metrics.right_eye_aspect_ratio < self.WINK_THRESHOLD
        left_open = metrics.left_eye_aspect_ratio > self.EAR_THRESHOLD
        right_open = metrics.right_eye_aspect_ratio > self.EAR_THRESHOLD
        
        if left_closed and right_open:
            return "left"
        elif right_closed and left_open:
            return "right"
        return None
    
    def detect_gaze_direction(self, metrics: EyeMetrics) -> Optional[str]:
        """Detect gaze direction gestures."""
        if abs(metrics.gaze_x) > self.GAZE_THRESHOLD:
            return "left" if metrics.gaze_x < -self.GAZE_THRESHOLD else "right"
        elif abs(metrics.gaze_y) > self.GAZE_THRESHOLD:
            return "up" if metrics.gaze_y < -self.GAZE_THRESHOLD else "down"
        return None
    
    def detect_gesture_sequence(self, gesture_type: GestureType, current_time: float) -> bool:
        """Detect complex gesture sequences like double blink."""
        if gesture_type == GestureType.DOUBLE_BLINK:
            # Look for two blinks within a short time window
            recent_blinks = [g for g in self.gesture_history 
                           if g['type'] == GestureType.BLINK and 
                           current_time - g['timestamp'] < 1.0]
            return len(recent_blinks) >= 2
        
        elif gesture_type == GestureType.RAPID_BLINK:
            # Look for multiple blinks in quick succession
            recent_blinks = [g for g in self.gesture_history 
                           if g['type'] == GestureType.BLINK and 
                           current_time - g['timestamp'] < 2.0]
            return len(recent_blinks) >= 3
        
        return False
    
    def process_eye_data(self, gaze_data: Dict, face_landmarks=None) -> List[GestureType]:
        """Process eye data and detect gestures."""
        current_time = time.time()
        metrics = self.extract_eye_metrics(face_landmarks, gaze_data)
        self.eye_metrics_history.append(metrics)
        
        detected_gestures = []
        
        # Detect basic gestures
        if self.detect_blink(metrics):
            detected_gestures.append(GestureType.BLINK)
        
        wink_direction = self.detect_wink(metrics)
        if wink_direction == "left":
            detected_gestures.append(GestureType.WINK_LEFT)
        elif wink_direction == "right":
            detected_gestures.append(GestureType.WINK_RIGHT)
        
        gaze_direction = self.detect_gaze_direction(metrics)
        if gaze_direction == "left":
            detected_gestures.append(GestureType.LOOK_LEFT)
        elif gaze_direction == "right":
            detected_gestures.append(GestureType.LOOK_RIGHT)
        elif gaze_direction == "up":
            detected_gestures.append(GestureType.LOOK_UP)
        elif gaze_direction == "down":
            detected_gestures.append(GestureType.LOOK_DOWN)
        
        # Detect complex gestures
        if self.detect_gesture_sequence(GestureType.DOUBLE_BLINK, current_time):
            detected_gestures.append(GestureType.DOUBLE_BLINK)
        
        if self.detect_gesture_sequence(GestureType.RAPID_BLINK, current_time):
            detected_gestures.append(GestureType.RAPID_BLINK)
        
        # Record detected gestures
        for gesture in detected_gestures:
            self.gesture_history.append({
                'type': gesture,
                'timestamp': current_time,
                'metrics': metrics
            })
        
        return detected_gestures
    
    def execute_gesture_actions(self, gestures: List[GestureType]):
        """Execute system actions for detected gestures."""
        current_time = time.time()
        
        for gesture in gestures:
            config = self.gesture_configs.get(gesture)
            if not config or not config.enabled:
                continue
            
            # Check cooldown
            last_time = self.last_gesture_time.get(gesture, 0)
            if current_time - last_time < config.cooldown:
                continue
            
            # Execute action
            action_handler = self.action_handlers.get(config.action)
            if action_handler:
                try:
                    logger.info(f"Executing {config.action.value} for {gesture.value}")
                    action_handler(config)
                    self.last_gesture_time[gesture] = current_time
                except Exception as e:
                    logger.error(f"Error executing action {config.action.value}: {e}")
    
    # System Action Handlers
    def _handle_click(self, config: GestureConfig):
        """Handle mouse click."""
        pyautogui.click()
    
    def _handle_double_click(self, config: GestureConfig):
        """Handle mouse double click."""
        pyautogui.doubleClick()
    
    def _handle_right_click(self, config: GestureConfig):
        """Handle right mouse click."""
        pyautogui.rightClick()
    
    def _handle_scroll_up(self, config: GestureConfig):
        """Handle scroll up."""
        pyautogui.scroll(3)
    
    def _handle_scroll_down(self, config: GestureConfig):
        """Handle scroll down."""
        pyautogui.scroll(-3)
    
    def _handle_volume_up(self, config: GestureConfig):
        """Handle volume up."""
        subprocess.run(['pactl', 'set-sink-volume', '@DEFAULT_SINK@', '+5%'], 
                      capture_output=True)
    
    def _handle_volume_down(self, config: GestureConfig):
        """Handle volume down."""
        subprocess.run(['pactl', 'set-sink-volume', '@DEFAULT_SINK@', '-5%'], 
                      capture_output=True)
    
    def _handle_volume_mute(self, config: GestureConfig):
        """Handle volume mute."""
        subprocess.run(['pactl', 'set-sink-mute', '@DEFAULT_SINK@', 'toggle'], 
                      capture_output=True)
    
    def _handle_brightness_up(self, config: GestureConfig):
        """Handle brightness up."""
        subprocess.run(['brightnessctl', 'set', '+10%'], capture_output=True)
    
    def _handle_brightness_down(self, config: GestureConfig):
        """Handle brightness down."""
        subprocess.run(['brightnessctl', 'set', '10%-'], capture_output=True)
    
    def _handle_screenshot(self, config: GestureConfig):
        """Handle screenshot."""
        timestamp = int(time.time())
        filename = f"screenshot_{timestamp}.png"
        subprocess.run(['gnome-screenshot', '-f', filename], capture_output=True)
    
    def _handle_copy(self, config: GestureConfig):
        """Handle copy."""
        pyautogui.hotkey('ctrl', 'c')
    
    def _handle_paste(self, config: GestureConfig):
        """Handle paste."""
        pyautogui.hotkey('ctrl', 'v')
    
    def _handle_undo(self, config: GestureConfig):
        """Handle undo."""
        pyautogui.hotkey('ctrl', 'z')
    
    def _handle_redo(self, config: GestureConfig):
        """Handle redo."""
        pyautogui.hotkey('ctrl', 'shift', 'z')
    
    def _handle_close_window(self, config: GestureConfig):
        """Handle close window."""
        pyautogui.hotkey('alt', 'f4')
    
    def _handle_minimize_window(self, config: GestureConfig):
        """Handle minimize window."""
        pyautogui.hotkey('super', 'h')
    
    def _handle_maximize_window(self, config: GestureConfig):
        """Handle maximize window."""
        pyautogui.hotkey('super', 'up')
    
    def _handle_switch_window(self, config: GestureConfig):
        """Handle switch window."""
        pyautogui.hotkey('alt', 'tab')
    
    def _handle_open_terminal(self, config: GestureConfig):
        """Handle open terminal."""
        pyautogui.hotkey('ctrl', 'alt', 't')
    
    def _handle_open_browser(self, config: GestureConfig):
        """Handle open browser."""
        subprocess.Popen(['firefox'])
    
    def _handle_lock_screen(self, config: GestureConfig):
        """Handle lock screen."""
        subprocess.run(['loginctl', 'lock-session'], capture_output=True)
    
    def _handle_custom_command(self, config: GestureConfig):
        """Handle custom command."""
        if config.custom_command:
            subprocess.run(config.custom_command.split(), capture_output=True)
    
    def calibrate(self, duration: float = 10.0) -> bool:
        """Calibrate the gesture detector with baseline measurements."""
        logger.info(f"Starting calibration for {duration} seconds...")
        logger.info("Please look straight ahead and keep your eyes in a neutral position.")
        
        calibration_data = []
        start_time = time.time()
        
        while time.time() - start_time < duration:
            if len(self.eye_metrics_history) > 0:
                calibration_data.append(self.eye_metrics_history[-1])
            time.sleep(0.1)
        
        if len(calibration_data) > 10:
            # Calculate baseline metrics
            self.baseline_metrics = {
                'avg_left_ear': np.mean([m.left_eye_aspect_ratio for m in calibration_data]),
                'avg_right_ear': np.mean([m.right_eye_aspect_ratio for m in calibration_data]),
                'avg_gaze_x': np.mean([m.gaze_x for m in calibration_data]),
                'avg_gaze_y': np.mean([m.gaze_y for m in calibration_data]),
            }
            
            self.is_calibrated = True
            logger.info("Calibration completed successfully!")
            return True
        else:
            logger.error("Insufficient data for calibration")
            return False
    
    def save_configuration(self, filename: str = "gesture_config.json"):
        """Save gesture configuration to file."""
        config_data = {}
        for gesture_type, config in self.gesture_configs.items():
            config_data[gesture_type.value] = {
                'action': config.action.value,
                'threshold': config.threshold,
                'duration_min': config.duration_min,
                'duration_max': config.duration_max,
                'cooldown': config.cooldown,
                'enabled': config.enabled,
                'custom_command': config.custom_command,
                'description': config.description
            }
        
        with open(filename, 'w') as f:
            json.dump(config_data, f, indent=2)
        
        logger.info(f"Configuration saved to {filename}")
    
    def load_configuration(self, filename: str = "gesture_config.json"):
        """Load gesture configuration from file."""
        try:
            with open(filename, 'r') as f:
                config_data = json.load(f)
            
            for gesture_name, config_dict in config_data.items():
                gesture_type = GestureType(gesture_name)
                action = SystemAction(config_dict['action'])
                
                self.gesture_configs[gesture_type] = GestureConfig(
                    gesture_type=gesture_type,
                    action=action,
                    threshold=config_dict['threshold'],
                    duration_min=config_dict['duration_min'],
                    duration_max=config_dict['duration_max'],
                    cooldown=config_dict['cooldown'],
                    enabled=config_dict['enabled'],
                    custom_command=config_dict.get('custom_command', ''),
                    description=config_dict.get('description', '')
                )
            
            logger.info(f"Configuration loaded from {filename}")
        except FileNotFoundError:
            logger.info(f"Configuration file {filename} not found, using defaults")
        except Exception as e:
            logger.error(f"Error loading configuration: {e}")
    
    def get_gesture_stats(self) -> Dict:
        """Get statistics about detected gestures."""
        current_time = time.time()
        recent_gestures = [g for g in self.gesture_history 
                          if current_time - g['timestamp'] < 60.0]
        
        gesture_counts = {}
        for gesture in recent_gestures:
            gesture_type = gesture['type']
            gesture_counts[gesture_type.value] = gesture_counts.get(gesture_type.value, 0) + 1
        
        return {
            'total_gestures': len(self.gesture_history),
            'recent_gestures': len(recent_gestures),
            'gesture_counts': gesture_counts,
            'calibrated': self.is_calibrated,
            'active_configs': len([c for c in self.gesture_configs.values() if c.enabled])
        }

def main():
    """Test the gesture detection system."""
    detector = EyeGestureDetector()
    
    # Load configuration if available
    detector.load_configuration()
    
    print("🎯 Eye Gesture Detection System")
    print("=" * 50)
    
    # Display available gestures
    print("\n📋 Available Gestures:")
    for gesture_type, config in detector.gesture_configs.items():
        status = "✅" if config.enabled else "❌"
        print(f"  {status} {gesture_type.value:<15} → {config.action.value:<20} | {config.description}")
    
    print(f"\n📊 Statistics: {detector.get_gesture_stats()}")
    
    # Save default configuration
    detector.save_configuration()
    print("\n💾 Default configuration saved to gesture_config.json")

if __name__ == "__main__":
    main()
