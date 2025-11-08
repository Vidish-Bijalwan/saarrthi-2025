#!/usr/bin/env python3
"""
Test ESP32-CAM connection
"""

import cv2
import numpy as np
from urllib.request import urlopen
import time

def test_esp32_stream(url="http://10.79.92.209"):
    """Test ESP32-CAM stream connection."""
    print(f"🔍 Testing ESP32-CAM connection: {url}")
    
    # Common ESP32-CAM stream endpoints
    possible_endpoints = [
        "/stream",
        "/mjpeg/1",
        "/cam.mjpeg",
        "/video",
        "/mjpeg",
        "/stream.mjpeg",
        "/cam.jpg",
        "/capture"
    ]
    
    stream_url = None
    
    # First, try to find stream endpoint from HTML
    print("🔍 Searching for stream endpoint...")
    try:
        from urllib.parse import urljoin
        import re
        
        response = urlopen(url, timeout=5)
        html = response.read().decode('utf-8', errors='ignore')
        
        # Look for stream URLs in HTML
        patterns = [
            r'src=["\']([^"\']*stream[^"\']*)["\']',
            r'src=["\']([^"\']*mjpeg[^"\']*)["\']',
            r'src=["\']([^"\']*video[^"\']*)["\']',
        ]
        
        for pattern in patterns:
            matches = re.findall(pattern, html, re.IGNORECASE)
            for match in matches:
                if match.startswith('http'):
                    test_url = match
                else:
                    test_url = urljoin(url, match)
                
                print(f"   Trying: {test_url}")
                try:
                    test_stream = urlopen(test_url, timeout=3)
                    data = test_stream.read(1024)
                    if data.startswith(b'\xff\xd8') or b'Content-Type: image' in data:
                        stream_url = test_url
                        print(f"✅ Found stream in HTML: {stream_url}")
                        break
                except:
                    continue
            if stream_url:
                break
    except Exception as e:
        print(f"   HTML parsing failed: {e}")
    
    # Try common endpoints if not found in HTML
    if not stream_url:
        print("🔍 Trying common endpoints...")
        for endpoint in possible_endpoints:
            test_url = f"{url}{endpoint}"
            print(f"   Trying: {test_url}")
            try:
                test_stream = urlopen(test_url, timeout=3)
                data = test_stream.read(1024)
                if data.startswith(b'\xff\xd8') or b'Content-Type: image' in data or b'--boundary' in data:
                    stream_url = test_url
                    print(f"✅ Found stream endpoint: {stream_url}")
                    break
            except Exception as e:
                print(f"      ❌ Failed: {e}")
                continue
    
    if not stream_url:
        print("❌ Could not find valid stream endpoint")
        print("\n💡 Troubleshooting:")
        print("  1. Check ESP32-CAM web interface at:", url)
        print("  2. Look for video/stream URL in the page source")
        print("  3. Try accessing common endpoints manually:")
        for endpoint in possible_endpoints:
            print(f"     - {url}{endpoint}")
        return
    
    print(f"\n📹 Using stream URL: {stream_url}")
    
    # Check if this is a single-image endpoint
    is_single_image = '/capture' in stream_url or '/cam.jpg' in stream_url
    
    try:
        print("⏳ Connecting...")
        print("✅ Connection successful!")
        
        frame_count = 0
        start_time = time.time()
        
        print("📸 Receiving frames...")
        if is_single_image:
            print("📸 Using single-image polling mode")
        print("Press 'q' to quit")
        
        if is_single_image:
            # Poll single-image endpoint
            while True:
                try:
                    response = urlopen(stream_url, timeout=3)
                    jpg_data = response.read()
                    
                    if jpg_data.startswith(b'\xff\xd8'):
                        frame = cv2.imdecode(np.frombuffer(jpg_data, dtype=np.uint8), cv2.IMREAD_COLOR)
                        
                        if frame is not None:
                            frame_count += 1
                            elapsed = time.time() - start_time
                            fps = frame_count / elapsed if elapsed > 0 else 0
                            
                            cv2.putText(frame, f"FPS: {fps:.1f}", (10, 30), 
                                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
                            cv2.putText(frame, f"Frames: {frame_count}", (10, 60), 
                                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
                            cv2.putText(frame, f"Resolution: {frame.shape[1]}x{frame.shape[0]}", 
                                       (10, 90), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
                            cv2.putText(frame, "Mode: Polling", (10, 120), 
                                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 0), 2)
                            
                            cv2.imshow('ESP32-CAM Stream Test', frame)
                            
                            if cv2.waitKey(1) & 0xFF == ord('q'):
                                break
                    
                    time.sleep(0.033)  # ~30 FPS polling rate
                except Exception as e:
                    print(f"⚠️ Frame fetch error: {e}")
                    time.sleep(0.1)
        else:
            # Continuous stream mode
            stream = urlopen(stream_url, timeout=5)
            bytes_data = bytes()
            
            while True:
                bytes_data += stream.read(1024)
                a = bytes_data.find(b'\xff\xd8')
                b = bytes_data.find(b'\xff\xd9')
                
                if a != -1 and b != -1:
                    jpg = bytes_data[a:b+2]
                    bytes_data = bytes_data[b+2:]
                    frame = cv2.imdecode(np.frombuffer(jpg, dtype=np.uint8), cv2.IMREAD_COLOR)
                    
                    if frame is not None:
                        frame_count += 1
                        elapsed = time.time() - start_time
                        fps = frame_count / elapsed if elapsed > 0 else 0
                        
                        cv2.putText(frame, f"FPS: {fps:.1f}", (10, 30), 
                                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
                        cv2.putText(frame, f"Frames: {frame_count}", (10, 60), 
                                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
                        cv2.putText(frame, f"Resolution: {frame.shape[1]}x{frame.shape[0]}", 
                                   (10, 90), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
                        
                        cv2.imshow('ESP32-CAM Stream Test', frame)
                        
                        if cv2.waitKey(1) & 0xFF == ord('q'):
                            break
        
        elapsed = time.time() - start_time
        fps = frame_count / elapsed if elapsed > 0 else 0
        print(f"\n✅ Test completed!")
        print(f"📊 Total frames: {frame_count}")
        print(f"⏱️  Total time: {elapsed:.2f}s")
        print(f"📈 Average FPS: {fps:.2f}")
        
    except Exception as e:
        print(f"❌ Connection failed: {e}")
        print("\n💡 Troubleshooting:")
        print("  1. Check if ESP32-CAM is powered on")
        print("  2. Verify IP address is correct")
        print("  3. Ensure both devices are on same WiFi network")
        print("  4. Check ESP32-CAM web interface at:", url)
    
    finally:
        cv2.destroyAllWindows()

if __name__ == "__main__":
    import sys
    url = sys.argv[1] if len(sys.argv) > 1 else "http://10.79.92.209"
    test_esp32_stream(url)

