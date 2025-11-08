#!/usr/bin/env python3
"""
MANTRAEYE - Multi-Gesture Combinations & Sensitivity Profiles (Recommendations 2-3)
Complex gestures and adaptive sensitivity modes.
"""

import cv2
import numpy as np
import time
import json
import os
from typing import Dict, List, Tuple, Optional
from enum import Enum
import mediapipe as mp

class SensitivityMode(Enum):
    EASY = "easy"
    MEDIUM = "medium" 
    HARD = "hard"
    CUSTOM = "custom"

class MultiGestureSystem:
    """Advanced multi-gesture recognition with sensitivity profiles."""
    
    def __init__(self):
        self.mp_face_mesh = mp.solutions.face_mesh
        self.face_mesh = self.mp_face_mesh.FaceMesh(
            max_num_faces=1,
            refine_landmarks=True,
            min_detection_confidence=0.7,
            min_tracking_confidence=0.7
        )
        
        # Sensitivity profiles
        self.sensitivity_profiles = {
            SensitivityMode.EASY: {
                'blink_threshold': 0.25,
                'gaze_threshold': 0.3,
                'wink_threshold': 0.22,
                'hold_time': 0.8,
                'combo_window': 3.0
            },
            SensitivityMode.MEDIUM: {
                'blink_threshold': 0.22,
                'gaze_threshold': 0.35,
                'wink_threshold': 0.19,
                'hold_time': 1.2,
                'combo_window': 2.5
            },
            SensitivityMode.HARD: {
                'blink_threshold': 0.18,
                'gaze_threshold': 0.45,
                'wink_threshold': 0.15,
                'hold_time': 1.8,
                'combo_window': 2.0
            }
        }
        
        self.current_mode = SensitivityMode.MEDIUM
        self.current_thresholds = self.sensitivity_profiles[self.current_mode].copy()
        
        # Multi-gesture combinations
        self.gesture_combinations = {
            'blink_left': {'gestures': ['blink', 'look_left'], 'action': 'previous_tab'},
            'blink_right': {'gestures': ['blink', 'look_right'], 'action': 'next_tab'},
            'wink_up': {'gestures': ['left_wink', 'look_up'], 'action': 'maximize_window'},
            'wink_down': {'gestures': ['left_wink', 'look_down'], 'action': 'minimize_window'},
            'double_blink': {'gestures': ['blink', 'blink'], 'action': 'enter_key'},
            'look_sequence': {'gestures': ['look_left', 'look_right', 'look_up'], 'action': 'open_menu'},
            'wink_combo': {'gestures': ['left_wink', 'right_wink'], 'action': 'toggle_fullscreen'},
            'gaze_hold': {'gestures': ['look_center'], 'hold_time': 3.0, 'action': 'mouse_click'}
        }
        
        # Gesture state tracking
        self.gesture_sequence = []
        self.last_gesture_time = 0
        self.gesture_start_times = {}
        self.active_holds = {}
        
        # Performance tracking
        self.combo_count = 0
        self.single_gesture_count = 0
        self.accuracy_stats = {'successful': 0, 'failed': 0}
        
        print(f"✅ Multi-Gesture System initialized - Mode: {self.current_mode.value}")
    
    def set_sensitivity_mode(self, mode: SensitivityMode):
        """Change sensitivity mode."""
        if mode in self.sensitivity_profiles:
            self.current_mode = mode
            self.current_thresholds = self.sensitivity_profiles[mode].copy()
            print(f"🎯 Sensitivity mode changed to: {mode.value}")
            return True
        return False
    
    def create_custom_profile(self, blink_thresh: float, gaze_thresh: float, 
                            wink_thresh: float, hold_time: float, combo_window: float):
        """Create custom sensitivity profile."""
        custom_profile = {
            'blink_threshold': blink_thresh,
            'gaze_threshold': gaze_thresh,
            'wink_threshold': wink_thresh,
            'hold_time': hold_time,
            'combo_window': combo_window
        }
        
        self.sensitivity_profiles[SensitivityMode.CUSTOM] = custom_profile
        self.current_mode = SensitivityMode.CUSTOM
        self.current_thresholds = custom_profile.copy()
        print(f"🎨 Custom sensitivity profile created and activated")
    
    def detect_single_gestures(self, left_ear: float, right_ear: float, 
                             gaze_x: float, gaze_y: float) -> List[str]:
        """Detect individual gestures with current sensitivity."""
        detected = []
        current_time = time.time()
        
        # Blink detection
        avg_ear = (left_ear + right_ear) / 2.0
        if avg_ear < self.current_thresholds['blink_threshold']:
            detected.append('blink')
        
        # Wink detection
        ear_diff = abs(left_ear - right_ear)
        if ear_diff > 0.08:
            if left_ear < self.current_thresholds['wink_threshold'] and right_ear > avg_ear:
                detected.append('left_wink')
            elif right_ear < self.current_thresholds['wink_threshold'] and left_ear > avg_ear:
                detected.append('right_wink')
        
        # Gaze detection
        gaze_thresh = self.current_thresholds['gaze_threshold']
        if abs(gaze_x) > gaze_thresh:
            detected.append('look_left' if gaze_x < -gaze_thresh else 'look_right')
        elif abs(gaze_y) > gaze_thresh:
            detected.append('look_up' if gaze_y < -gaze_thresh else 'look_down')
        elif abs(gaze_x) < 0.1 and abs(gaze_y) < 0.1:
            detected.append('look_center')
        
        return detected
    
    def process_gesture_combinations(self, single_gestures: List[str]) -> List[Dict]:
        """Process multi-gesture combinations."""
        current_time = time.time()
        triggered_combos = []
        
        # Add new gestures to sequence
        for gesture in single_gestures:
            self.add_to_sequence(gesture, current_time)
        
        # Check for combination matches
        for combo_name, combo_data in self.gesture_combinations.items():
            result = self.check_combination(combo_name, combo_data, current_time)
            if result:
                triggered_combos.append(result)
        
        # Check hold gestures
        hold_results = self.check_hold_gestures(single_gestures, current_time)
        triggered_combos.extend(hold_results)
        
        # Clean old gestures from sequence
        self.clean_gesture_sequence(current_time)
        
        return triggered_combos
    
    def add_to_sequence(self, gesture: str, timestamp: float):
        """Add gesture to sequence with timestamp."""
        self.gesture_sequence.append({
            'gesture': gesture,
            'timestamp': timestamp
        })
        
        # Track gesture start times for holds
        if gesture not in self.gesture_start_times:
            self.gesture_start_times[gesture] = timestamp
    
    def check_combination(self, combo_name: str, combo_data: Dict, current_time: float) -> Optional[Dict]:
        """Check if a gesture combination is triggered."""
        required_gestures = combo_data['gestures']
        combo_window = self.current_thresholds['combo_window']
        
        # Special case for repeated gestures (like double blink)
        if len(set(required_gestures)) == 1 and len(required_gestures) > 1:
            return self.check_repeated_gesture(combo_name, combo_data, current_time)
        
        # Check if all required gestures are in recent sequence
        recent_gestures = [g for g in self.gesture_sequence 
                          if current_time - g['timestamp'] <= combo_window]
        
        gesture_types = [g['gesture'] for g in recent_gestures]
        
        # Check if all required gestures are present
        if all(req_gesture in gesture_types for req_gesture in required_gestures):
            # Check order for sequence-dependent combinations
            if 'sequence_order' in combo_data and combo_data['sequence_order']:
                if self.check_gesture_order(recent_gestures, required_gestures):
                    self.combo_count += 1
                    self.clear_sequence()
                    return {
                        'type': 'combination',
                        'name': combo_name,
                        'action': combo_data['action'],
                        'gestures': required_gestures
                    }
            else:
                # Order doesn't matter
                self.combo_count += 1
                self.clear_sequence()
                return {
                    'type': 'combination',
                    'name': combo_name,
                    'action': combo_data['action'],
                    'gestures': required_gestures
                }
        
        return None
    
    def check_repeated_gesture(self, combo_name: str, combo_data: Dict, current_time: float) -> Optional[Dict]:
        """Check for repeated gesture combinations (e.g., double blink)."""
        gesture_type = combo_data['gestures'][0]
        required_count = len(combo_data['gestures'])
        combo_window = self.current_thresholds['combo_window']
        
        # Count recent occurrences of this gesture
        recent_count = sum(1 for g in self.gesture_sequence 
                          if g['gesture'] == gesture_type and 
                          current_time - g['timestamp'] <= combo_window)
        
        if recent_count >= required_count:
            self.combo_count += 1
            self.clear_sequence()
            return {
                'type': 'repeated',
                'name': combo_name,
                'action': combo_data['action'],
                'gestures': combo_data['gestures'],
                'count': recent_count
            }
        
        return None
    
    def check_hold_gestures(self, current_gestures: List[str], current_time: float) -> List[Dict]:
        """Check for hold-based gestures."""
        hold_results = []
        hold_time_threshold = self.current_thresholds['hold_time']
        
        for gesture in current_gestures:
            if gesture in self.gesture_start_times:
                hold_duration = current_time - self.gesture_start_times[gesture]
                
                # Check if gesture has been held long enough
                if hold_duration >= hold_time_threshold:
                    # Check if this is a defined hold gesture
                    for combo_name, combo_data in self.gesture_combinations.items():
                        if ('hold_time' in combo_data and 
                            combo_data['gestures'] == [gesture]):
                            
                            if gesture not in self.active_holds:
                                self.active_holds[gesture] = current_time
                                hold_results.append({
                                    'type': 'hold',
                                    'name': combo_name,
                                    'action': combo_data['action'],
                                    'gesture': gesture,
                                    'duration': hold_duration
                                })
        
        # Clear holds for gestures no longer active
        active_gestures = set(current_gestures)
        for gesture in list(self.active_holds.keys()):
            if gesture not in active_gestures:
                del self.active_holds[gesture]
                if gesture in self.gesture_start_times:
                    del self.gesture_start_times[gesture]
        
        return hold_results
    
    def check_gesture_order(self, recent_gestures: List[Dict], required_order: List[str]) -> bool:
        """Check if gestures occurred in the required order."""
        gesture_indices = {}
        
        # Find the latest occurrence of each required gesture
        for i, gesture_data in enumerate(recent_gestures):
            gesture = gesture_data['gesture']
            if gesture in required_order:
                gesture_indices[gesture] = i
        
        # Check if all required gestures are present
        if len(gesture_indices) != len(required_order):
            return False
        
        # Check order
        for i in range(len(required_order) - 1):
            current_gesture = required_order[i]
            next_gesture = required_order[i + 1]
            
            if (current_gesture not in gesture_indices or 
                next_gesture not in gesture_indices or
                gesture_indices[current_gesture] >= gesture_indices[next_gesture]):
                return False
        
        return True
    
    def clean_gesture_sequence(self, current_time: float):
        """Remove old gestures from sequence."""
        combo_window = self.current_thresholds['combo_window']
        self.gesture_sequence = [g for g in self.gesture_sequence 
                               if current_time - g['timestamp'] <= combo_window]
    
    def clear_sequence(self):
        """Clear gesture sequence after successful combination."""
        self.gesture_sequence.clear()
    
    def get_sensitivity_info(self) -> Dict:
        """Get current sensitivity information."""
        return {
            'mode': self.current_mode.value,
            'thresholds': self.current_thresholds.copy(),
            'available_modes': [mode.value for mode in SensitivityMode]
        }
    
    def get_combination_info(self) -> Dict:
        """Get information about available combinations."""
        return {
            'combinations': self.gesture_combinations.copy(),
            'combo_count': self.combo_count,
            'single_gesture_count': self.single_gesture_count
        }
    
    def add_custom_combination(self, name: str, gestures: List[str], action: str, 
                             sequence_order: bool = False, hold_time: Optional[float] = None):
        """Add custom gesture combination."""
        combo_data = {
            'gestures': gestures,
            'action': action
        }
        
        if sequence_order:
            combo_data['sequence_order'] = True
        
        if hold_time:
            combo_data['hold_time'] = hold_time
        
        self.gesture_combinations[name] = combo_data
        print(f"✅ Added custom combination: {name}")
    
    def save_profile(self, filename: str = "gesture_profiles.json"):
        """Save current profiles and combinations."""
        data = {
            'sensitivity_profiles': {mode.value: profile for mode, profile in self.sensitivity_profiles.items()},
            'current_mode': self.current_mode.value,
            'gesture_combinations': self.gesture_combinations,
            'stats': {
                'combo_count': self.combo_count,
                'single_gesture_count': self.single_gesture_count,
                'accuracy_stats': self.accuracy_stats
            }
        }
        
        try:
            with open(filename, 'w') as f:
                json.dump(data, f, indent=2)
            print(f"✅ Profiles saved to {filename}")
        except Exception as e:
            print(f"❌ Error saving profiles: {e}")
    
    def load_profile(self, filename: str = "gesture_profiles.json"):
        """Load saved profiles and combinations."""
        if not os.path.exists(filename):
            return False
        
        try:
            with open(filename, 'r') as f:
                data = json.load(f)
            
            # Load sensitivity profiles
            for mode_name, profile in data.get('sensitivity_profiles', {}).items():
                try:
                    mode = SensitivityMode(mode_name)
                    self.sensitivity_profiles[mode] = profile
                except ValueError:
                    continue
            
            # Load current mode
            try:
                self.current_mode = SensitivityMode(data.get('current_mode', 'medium'))
                self.current_thresholds = self.sensitivity_profiles[self.current_mode].copy()
            except ValueError:
                pass
            
            # Load combinations
            self.gesture_combinations.update(data.get('gesture_combinations', {}))
            
            # Load stats
            stats = data.get('stats', {})
            self.combo_count = stats.get('combo_count', 0)
            self.single_gesture_count = stats.get('single_gesture_count', 0)
            self.accuracy_stats = stats.get('accuracy_stats', {'successful': 0, 'failed': 0})
            
            print(f"✅ Profiles loaded from {filename}")
            return True
            
        except Exception as e:
            print(f"❌ Error loading profiles: {e}")
            return False

def demo_multi_gesture_system():
    """Demo the multi-gesture system."""
    print("🎯 MANTRAEYE Multi-Gesture System Demo")
    print("=" * 50)
    
    system = MultiGestureSystem()
    
    # Demo sensitivity modes
    print("\n🎚️ Testing Sensitivity Modes:")
    for mode in SensitivityMode:
        if mode != SensitivityMode.CUSTOM:
            system.set_sensitivity_mode(mode)
            info = system.get_sensitivity_info()
            print(f"  {mode.value}: Blink={info['thresholds']['blink_threshold']:.3f}")
    
    # Demo custom combinations
    print("\n🎮 Adding Custom Combinations:")
    system.add_custom_combination(
        "triple_blink", 
        ["blink", "blink", "blink"], 
        "emergency_stop"
    )
    
    system.add_custom_combination(
        "gaze_sequence",
        ["look_left", "look_right", "look_up", "look_down"],
        "unlock_screen",
        sequence_order=True
    )
    
    # Show available combinations
    combo_info = system.get_combination_info()
    print(f"  Total combinations available: {len(combo_info['combinations'])}")
    
    for name, data in combo_info['combinations'].items():
        gestures_str = " + ".join(data['gestures'])
        print(f"    {name}: {gestures_str} → {data['action']}")
    
    # Save profile
    system.save_profile("demo_profiles.json")
    
    print("\n✅ Multi-Gesture System demo completed!")
    print("🚀 Ready for integration with main application")

if __name__ == "__main__":
    demo_multi_gesture_system()
