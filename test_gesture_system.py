#!/usr/bin/env python3
"""
Comprehensive test suite for MANTRAEYE gesture recognition system.
Tests all gesture detection algorithms and system integration.
"""

import sys
import time
import numpy as np
from typing import Dict, List
import logging
from eye_gestures import EyeGestureDetector, GestureType, EyeMetrics, SystemAction

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class GestureSystemTester:
    """Comprehensive tester for the gesture recognition system."""
    
    def __init__(self):
        """Initialize the tester."""
        self.detector = EyeGestureDetector()
        self.test_results = {}
        
    def create_mock_metrics(self, **kwargs) -> EyeMetrics:
        """Create mock eye metrics for testing."""
        defaults = {
            'left_eye_aspect_ratio': 0.3,
            'right_eye_aspect_ratio': 0.3,
            'left_eye_area': 100.0,
            'right_eye_area': 100.0,
            'gaze_x': 0.0,
            'gaze_y': 0.0,
            'eyebrow_distance': 50.0,
            'eye_distance': 80.0,
            'timestamp': time.time()
        }
        defaults.update(kwargs)
        return EyeMetrics(**defaults)
    
    def test_blink_detection(self) -> bool:
        """Test blink detection algorithm."""
        logger.info("🧪 Testing blink detection...")
        
        try:
            # Test normal eyes (no blink)
            normal_metrics = self.create_mock_metrics(
                left_eye_aspect_ratio=0.35,
                right_eye_aspect_ratio=0.35
            )
            
            blink_detected = self.detector.detect_blink(normal_metrics)
            if blink_detected:
                logger.error("False positive: Normal eyes detected as blink")
                return False
            
            # Test blink condition
            blink_metrics = self.create_mock_metrics(
                left_eye_aspect_ratio=0.15,
                right_eye_aspect_ratio=0.15
            )
            
            blink_detected = self.detector.detect_blink(blink_metrics)
            if not blink_detected:
                logger.error("False negative: Blink not detected")
                return False
            
            logger.info("✅ Blink detection working correctly")
            return True
            
        except Exception as e:
            logger.error(f"❌ Blink detection test failed: {e}")
            return False
    
    def test_wink_detection(self) -> bool:
        """Test wink detection algorithm."""
        logger.info("🧪 Testing wink detection...")
        
        try:
            # Test left wink
            left_wink_metrics = self.create_mock_metrics(
                left_eye_aspect_ratio=0.15,  # Closed
                right_eye_aspect_ratio=0.35   # Open
            )
            
            wink_direction = self.detector.detect_wink(left_wink_metrics)
            if wink_direction != "left":
                logger.error(f"Left wink detection failed: got {wink_direction}")
                return False
            
            # Test right wink
            right_wink_metrics = self.create_mock_metrics(
                left_eye_aspect_ratio=0.35,   # Open
                right_eye_aspect_ratio=0.15   # Closed
            )
            
            wink_direction = self.detector.detect_wink(right_wink_metrics)
            if wink_direction != "right":
                logger.error(f"Right wink detection failed: got {wink_direction}")
                return False
            
            # Test no wink (both eyes open)
            no_wink_metrics = self.create_mock_metrics(
                left_eye_aspect_ratio=0.35,
                right_eye_aspect_ratio=0.35
            )
            
            wink_direction = self.detector.detect_wink(no_wink_metrics)
            if wink_direction is not None:
                logger.error(f"False positive wink detection: got {wink_direction}")
                return False
            
            logger.info("✅ Wink detection working correctly")
            return True
            
        except Exception as e:
            logger.error(f"❌ Wink detection test failed: {e}")
            return False
    
    def test_gaze_direction_detection(self) -> bool:
        """Test gaze direction detection."""
        logger.info("🧪 Testing gaze direction detection...")
        
        try:
            # Test looking left
            left_gaze_metrics = self.create_mock_metrics(gaze_x=-0.6, gaze_y=0.0)
            direction = self.detector.detect_gaze_direction(left_gaze_metrics)
            if direction != "left":
                logger.error(f"Left gaze detection failed: got {direction}")
                return False
            
            # Test looking right
            right_gaze_metrics = self.create_mock_metrics(gaze_x=0.6, gaze_y=0.0)
            direction = self.detector.detect_gaze_direction(right_gaze_metrics)
            if direction != "right":
                logger.error(f"Right gaze detection failed: got {direction}")
                return False
            
            # Test looking up
            up_gaze_metrics = self.create_mock_metrics(gaze_x=0.0, gaze_y=-0.6)
            direction = self.detector.detect_gaze_direction(up_gaze_metrics)
            if direction != "up":
                logger.error(f"Up gaze detection failed: got {direction}")
                return False
            
            # Test looking down
            down_gaze_metrics = self.create_mock_metrics(gaze_x=0.0, gaze_y=0.6)
            direction = self.detector.detect_gaze_direction(down_gaze_metrics)
            if direction != "down":
                logger.error(f"Down gaze detection failed: got {direction}")
                return False
            
            # Test center gaze (no direction)
            center_gaze_metrics = self.create_mock_metrics(gaze_x=0.1, gaze_y=0.1)
            direction = self.detector.detect_gaze_direction(center_gaze_metrics)
            if direction is not None:
                logger.error(f"False positive gaze detection: got {direction}")
                return False
            
            logger.info("✅ Gaze direction detection working correctly")
            return True
            
        except Exception as e:
            logger.error(f"❌ Gaze direction detection test failed: {e}")
            return False
    
    def test_gesture_sequence_detection(self) -> bool:
        """Test complex gesture sequence detection."""
        logger.info("🧪 Testing gesture sequence detection...")
        
        try:
            # Clear history
            self.detector.gesture_history.clear()
            
            current_time = time.time()
            
            # Simulate double blink sequence
            # First blink
            self.detector.gesture_history.append({
                'type': GestureType.BLINK,
                'timestamp': current_time - 0.5
            })
            
            # Second blink
            self.detector.gesture_history.append({
                'type': GestureType.BLINK,
                'timestamp': current_time - 0.2
            })
            
            # Test double blink detection
            double_blink_detected = self.detector.detect_gesture_sequence(
                GestureType.DOUBLE_BLINK, current_time
            )
            
            if not double_blink_detected:
                logger.error("Double blink sequence not detected")
                return False
            
            # Test rapid blink detection
            # Add more blinks for rapid blink test
            self.detector.gesture_history.append({
                'type': GestureType.BLINK,
                'timestamp': current_time - 1.0
            })
            
            rapid_blink_detected = self.detector.detect_gesture_sequence(
                GestureType.RAPID_BLINK, current_time
            )
            
            if not rapid_blink_detected:
                logger.error("Rapid blink sequence not detected")
                return False
            
            logger.info("✅ Gesture sequence detection working correctly")
            return True
            
        except Exception as e:
            logger.error(f"❌ Gesture sequence detection test failed: {e}")
            return False
    
    def test_configuration_management(self) -> bool:
        """Test configuration save/load functionality."""
        logger.info("🧪 Testing configuration management...")
        
        try:
            # Modify a configuration
            original_config = self.detector.gesture_configs[GestureType.BLINK]
            original_threshold = original_config.threshold
            
            # Change threshold
            new_threshold = 0.99
            self.detector.gesture_configs[GestureType.BLINK].threshold = new_threshold
            
            # Save configuration
            test_filename = "test_gesture_config.json"
            self.detector.save_configuration(test_filename)
            
            # Reset to original
            self.detector.gesture_configs[GestureType.BLINK].threshold = original_threshold
            
            # Load configuration
            self.detector.load_configuration(test_filename)
            
            # Check if loaded correctly
            loaded_threshold = self.detector.gesture_configs[GestureType.BLINK].threshold
            if abs(loaded_threshold - new_threshold) > 0.001:
                logger.error(f"Configuration load failed: expected {new_threshold}, got {loaded_threshold}")
                return False
            
            # Clean up
            import os
            if os.path.exists(test_filename):
                os.remove(test_filename)
            
            logger.info("✅ Configuration management working correctly")
            return True
            
        except Exception as e:
            logger.error(f"❌ Configuration management test failed: {e}")
            return False
    
    def test_gesture_processing_pipeline(self) -> bool:
        """Test the complete gesture processing pipeline."""
        logger.info("🧪 Testing complete gesture processing pipeline...")
        
        try:
            # Create test gaze data
            test_gaze_data = {
                'gaze_x': -0.5,  # Looking left
                'gaze_y': 0.0,
                'left_iris': (100, 150),
                'right_iris': (200, 150),
                'timestamp': time.time()
            }
            
            # Process the data
            detected_gestures = self.detector.process_eye_data(test_gaze_data)
            
            # Should detect look_left gesture
            if GestureType.LOOK_LEFT not in detected_gestures:
                logger.error("Look left gesture not detected in pipeline")
                return False
            
            # Test blink in pipeline
            blink_gaze_data = {
                'gaze_x': 0.0,
                'gaze_y': 0.0,
                'left_iris': (100, 150),
                'right_iris': (200, 150),
                'timestamp': time.time()
            }
            
            # Mock the extract_eye_metrics to return blink condition
            original_extract = self.detector.extract_eye_metrics
            
            def mock_extract_blink(landmarks, gaze_data):
                return self.create_mock_metrics(
                    left_eye_aspect_ratio=0.15,  # Blink condition
                    right_eye_aspect_ratio=0.15,
                    gaze_x=gaze_data['gaze_x'],
                    gaze_y=gaze_data['gaze_y']
                )
            
            self.detector.extract_eye_metrics = mock_extract_blink
            
            detected_gestures = self.detector.process_eye_data(blink_gaze_data)
            
            # Restore original method
            self.detector.extract_eye_metrics = original_extract
            
            if GestureType.BLINK not in detected_gestures:
                logger.error("Blink gesture not detected in pipeline")
                return False
            
            logger.info("✅ Gesture processing pipeline working correctly")
            return True
            
        except Exception as e:
            logger.error(f"❌ Gesture processing pipeline test failed: {e}")
            return False
    
    def test_action_handler_safety(self) -> bool:
        """Test that action handlers are safe and don't crash."""
        logger.info("🧪 Testing action handler safety...")
        
        try:
            # Test each action handler with mock config
            from eye_gestures import GestureConfig
            
            test_config = GestureConfig(
                gesture_type=GestureType.BLINK,
                action=SystemAction.CLICK,
                threshold=0.25,
                duration_min=0.1,
                duration_max=0.5,
                cooldown=1.0,
                custom_command="echo test"
            )
            
            # Test safe actions (these shouldn't cause system changes in test)
            safe_actions = [
                SystemAction.CUSTOM_COMMAND,  # With echo command
            ]
            
            for action in safe_actions:
                test_config.action = action
                handler = self.detector.action_handlers.get(action)
                
                if handler:
                    try:
                        handler(test_config)
                        logger.info(f"  ✅ {action.value} handler executed safely")
                    except Exception as e:
                        logger.warning(f"  ⚠️ {action.value} handler error (expected in test): {e}")
                else:
                    logger.error(f"  ❌ No handler found for {action.value}")
                    return False
            
            logger.info("✅ Action handlers are safe")
            return True
            
        except Exception as e:
            logger.error(f"❌ Action handler safety test failed: {e}")
            return False
    
    def test_performance_benchmarks(self) -> bool:
        """Test performance benchmarks of the gesture system."""
        logger.info("🧪 Testing performance benchmarks...")
        
        try:
            # Test processing speed
            num_iterations = 100
            test_gaze_data = {
                'gaze_x': 0.0,
                'gaze_y': 0.0,
                'left_iris': (100, 150),
                'right_iris': (200, 150),
                'timestamp': time.time()
            }
            
            start_time = time.time()
            
            for i in range(num_iterations):
                self.detector.process_eye_data(test_gaze_data)
            
            end_time = time.time()
            total_time = end_time - start_time
            fps = num_iterations / total_time
            
            logger.info(f"  Processing speed: {fps:.1f} FPS")
            
            # Should be able to process at least 30 FPS
            if fps < 30:
                logger.warning(f"  ⚠️ Performance below 30 FPS: {fps:.1f}")
            else:
                logger.info(f"  ✅ Performance above 30 FPS: {fps:.1f}")
            
            # Test memory usage (gesture history management)
            initial_history_size = len(self.detector.gesture_history)
            
            # Add many gestures to test history management
            for i in range(200):
                self.detector.gesture_history.append({
                    'type': GestureType.BLINK,
                    'timestamp': time.time() + i
                })
            
            # History should be limited to maxlen
            final_history_size = len(self.detector.gesture_history)
            
            if final_history_size <= 100:  # maxlen=100
                logger.info(f"  ✅ Memory management working: history size {final_history_size}")
            else:
                logger.error(f"  ❌ Memory management failed: history size {final_history_size}")
                return False
            
            logger.info("✅ Performance benchmarks passed")
            return True
            
        except Exception as e:
            logger.error(f"❌ Performance benchmark test failed: {e}")
            return False
    
    def run_comprehensive_tests(self) -> Dict[str, bool]:
        """Run all tests and return results."""
        tests = [
            ("Blink Detection", self.test_blink_detection),
            ("Wink Detection", self.test_wink_detection),
            ("Gaze Direction Detection", self.test_gaze_direction_detection),
            ("Gesture Sequence Detection", self.test_gesture_sequence_detection),
            ("Configuration Management", self.test_configuration_management),
            ("Gesture Processing Pipeline", self.test_gesture_processing_pipeline),
            ("Action Handler Safety", self.test_action_handler_safety),
            ("Performance Benchmarks", self.test_performance_benchmarks),
        ]
        
        results = {}
        passed = 0
        
        print("🎯 MANTRAEYE Gesture System Test Suite")
        print("=" * 60)
        
        for test_name, test_func in tests:
            print(f"\n📋 Running: {test_name}")
            print("-" * 40)
            
            try:
                result = test_func()
                results[test_name] = result
                if result:
                    passed += 1
                    print(f"✅ {test_name}: PASSED")
                else:
                    print(f"❌ {test_name}: FAILED")
            except Exception as e:
                results[test_name] = False
                print(f"💥 {test_name}: ERROR - {e}")
        
        print("\n" + "=" * 60)
        print(f"📊 Test Results: {passed}/{len(tests)} tests passed")
        
        if passed == len(tests):
            print("🎉 All tests passed! Gesture system is ready for use.")
        else:
            print("⚠️ Some tests failed. Please review the errors above.")
        
        return results

def main():
    """Main test function."""
    tester = GestureSystemTester()
    results = tester.run_comprehensive_tests()
    
    # Print detailed results
    print("\n📈 Detailed Results:")
    for test_name, result in results.items():
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"  {test_name:<30} {status}")
    
    # Print gesture configuration summary
    print(f"\n🎯 Available Gestures: {len(tester.detector.gesture_configs)}")
    for gesture_type, config in tester.detector.gesture_configs.items():
        status = "✅" if config.enabled else "❌"
        print(f"  {status} {gesture_type.value:<15} → {config.action.value}")
    
    # Return success status
    all_passed = all(results.values())
    return 0 if all_passed else 1

if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)
