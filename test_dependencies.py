#!/usr/bin/env python3
"""
Test script to verify all dependencies for MANTRAEYE project are properly installed.
"""

import sys
import importlib
from typing import List, Tuple

def test_import(module_name: str, package_name: str = None) -> Tuple[bool, str]:
    """Test if a module can be imported successfully."""
    try:
        if package_name:
            module = importlib.import_module(module_name, package_name)
        else:
            module = importlib.import_module(module_name)
        
        # Get version if available
        version = getattr(module, '__version__', 'Unknown')
        return True, version
    except ImportError as e:
        return False, str(e)

def main():
    """Test all required dependencies."""
    print("🔍 Testing MANTRAEYE Dependencies")
    print("=" * 50)
    
    # List of dependencies to test
    dependencies = [
        ("websockets", "WebSockets"),
        ("pyaudio", "PyAudio"),
        ("numpy", "NumPy"),
        ("cv2", "OpenCV"),
        ("mediapipe", "MediaPipe"),
        ("tensorflow", "TensorFlow"),
        ("scipy", "SciPy"),
        ("matplotlib", "Matplotlib"),
        ("PIL", "Pillow")
    ]
    
    results = []
    all_passed = True
    
    for module, name in dependencies:
        success, version = test_import(module)
        results.append((name, success, version))
        
        if success:
            print(f"✅ {name:<15} - Version: {version}")
        else:
            print(f"❌ {name:<15} - Error: {version}")
            all_passed = False
    
    print("\n" + "=" * 50)
    
    if all_passed:
        print("🎉 All dependencies are successfully installed!")
        print("✨ Your MANTRAEYE environment is ready for eye tracking!")
    else:
        print("⚠️  Some dependencies are missing or have issues.")
        print("💡 Please install missing packages using:")
        print("   pip install -r requirements.txt")
    
    # Test system info
    print(f"\n📊 System Information:")
    print(f"   Python Version: {sys.version}")
    print(f"   Platform: {sys.platform}")
    
    return all_passed

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
