#!/usr/bin/env python3
"""
Object Detection Test Utility
Test and tune object detection parameters
"""

import sys
import time
import cv2
import numpy as np
import os

# Add parent directory to path to import our modules
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import config
from camera_controller import CameraController
from object_detector import ObjectDetector


def print_instructions():
    """Print test instructions"""
    print("\n" + "="*60)
    print("OBJECT DETECTION TEST UTILITY")
    print("="*60)
    print("\nThis utility helps test and tune object detection.")
    print("\nKeyboard Controls:")
    print("  'q'       - Quit")
    print("  'c'       - Capture background for calibration")
    print("  's'       - Save current frame")
    print("  'r'       - Reset detection")
    print("  '+'       - Increase sensitivity")
    print("  '-'       - Decrease sensitivity")
    print("  'f'       - Toggle filters")
    print("  'd'       - Toggle debug display")
    print("  'h'       - Show help")
    print("="*60)


def test_object_detection():
    """Main detection test function"""
    print_instructions()
    
    # Initialize components
    print("\nInitializing camera and detector...")
    
    camera = CameraController()
    detector = ObjectDetector()
    
    if not camera.start():
        print("Failed to start camera")
        return
        
    print("Camera and detector initialized")
    print("Waiting for camera to stabilize...")
    time.sleep(2)
    
    # Detection parameters
    sensitivity = config.DETECTION_SENSITIVITY
    show_filters = True
    show_debug = True
    background_calibrated = False
    
    try:
        print("\nStarting detection test...")
        print("Press 'h' for help, 'q' to quit")
        
        while True:
            # Get frame
            frame = camera.get_frame()
            if frame is None:
                time.sleep(0.01)
                continue
                
            # Detect objects
            detected_objects = detector.detect_objects(frame)
            
            # Create visualization
            display_frame = detector.visualize_detection(frame, detected_objects)
            
            # Add status information
            add_status_overlay(display_frame, sensitivity, detected_objects, 
                             background_calibrated, show_filters, show_debug)
            
            # Show additional debug windows if enabled
            if show_debug:
                show_debug_windows(detector, frame)
            
            # Display main window
            cv2.imshow("Object Detection Test", display_frame)
            
            # Handle keyboard input
            key = cv2.waitKey(1) & 0xFF
            
            if key == ord('q'):
                print("Quitting...")
                break
                
            elif key == ord('h'):
                print_instructions()
                
            elif key == ord('c'):
                print("Calibrating background...")
                calibration_frames = []
                
                for i in range(config.CALIBRATION_FRAMES):
                    cal_frame = camera.get_frame()
                    if cal_frame is not None:
                        calibration_frames.append(cal_frame)
                    time.sleep(0.1)
                    
                detector.calibrate_background(calibration_frames)
                background_calibrated = True
                print("Background calibration complete")
                
            elif key == ord('s'):
                filename = f"detection_test_{int(time.time())}.jpg"
                cv2.imwrite(filename, display_frame)
                print(f"Frame saved: {filename}")
                
            elif key == ord('r'):
                print("Resetting detection...")
                detector.reset_tracking()
                
            elif key == ord('+') or key == ord('='):
                sensitivity = min(1.0, sensitivity + 0.1)
                detector.set_detection_sensitivity(sensitivity)
                print(f"Sensitivity: {sensitivity:.1f}")
                
            elif key == ord('-'):
                sensitivity = max(0.1, sensitivity - 0.1)
                detector.set_detection_sensitivity(sensitivity)
                print(f"Sensitivity: {sensitivity:.1f}")
                
            elif key == ord('f'):
                show_filters = not show_filters
                print(f"Filters display: {'ON' if show_filters else 'OFF'}")
                
            elif key == ord('d'):
                show_debug = not show_debug
                print(f"Debug windows: {'ON' if show_debug else 'OFF'}")
                if not show_debug:
                    cv2.destroyWindow("Background Mask")
                    cv2.destroyWindow("Processed Frame")
                    
    except KeyboardInterrupt:
        print("\nTest interrupted")
        
    finally:
        print("Cleaning up...")
        camera.stop()
        cv2.destroyAllWindows()
        print("Detection test finished")


def add_status_overlay(frame, sensitivity, detected_objects, background_calibrated, 
                      show_filters, show_debug):
    """Add status information to frame"""
    # Status text
    status_lines = [
        f"Objects: {len(detected_objects)}",
        f"Sensitivity: {sensitivity:.1f}",
        f"Background: {'Calibrated' if background_calibrated else 'Not calibrated'}",
        f"Filters: {'ON' if show_filters else 'OFF'}",
        f"Debug: {'ON' if show_debug else 'OFF'}"
    ]
    
    # Detection info
    if detected_objects:
        best_obj = max(detected_objects, key=lambda obj: obj.confidence)
        status_lines.append(f"Best: {best_obj.confidence:.2f} at ({best_obj.center_x}, {best_obj.center_y})")
    
    # Draw status
    y_offset = 20
    for line in status_lines:
        cv2.putText(frame, line, (10, y_offset),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 1)
        y_offset += 20
        
    # Draw detection statistics
    frame_height = frame.shape[0]
    stats_y = frame_height - 60
    
    cv2.putText(frame, "Press 'h' for help", (10, stats_y),
               cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
    cv2.putText(frame, "Press 'q' to quit", (10, stats_y + 20),
               cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)


def show_debug_windows(detector, frame):
    """Show debug windows"""
    try:
        # Get background subtraction mask
        if hasattr(detector, 'bg_subtractor'):
            bg_mask = detector.bg_subtractor.apply(frame, learningRate=0)
            
            # Resize for display if too large
            if bg_mask.shape[0] > 480:
                scale = 480 / bg_mask.shape[0]
                new_width = int(bg_mask.shape[1] * scale)
                bg_mask = cv2.resize(bg_mask, (new_width, 480))
            
            cv2.imshow("Background Mask", bg_mask)
        
        # Show processed frame (with filters applied)
        processed = frame.copy()
        
        # Apply Gaussian blur if noise filtering is enabled
        if config.ENABLE_NOISE_FILTER:
            processed = cv2.GaussianBlur(processed, 
                                       (config.NOISE_FILTER_KERNEL_SIZE, config.NOISE_FILTER_KERNEL_SIZE), 
                                       config.GAUSSIAN_BLUR_SIGMA)
        
        # Convert to HSV for color-based detection
        hsv = cv2.cvtColor(processed, cv2.COLOR_BGR2HSV)
        
        # Apply color mask
        lower = np.array(config.LOWER_HSV)
        upper = np.array(config.UPPER_HSV) 
        color_mask = cv2.inRange(hsv, lower, upper)
        
        # Combine with background mask if available
        if hasattr(detector, 'bg_subtractor'):
            bg_mask = detector.bg_subtractor.apply(frame.copy(), learningRate=0)
            combined_mask = cv2.bitwise_and(color_mask, bg_mask)
        else:
            combined_mask = color_mask
            
        # Resize for display if too large
        if combined_mask.shape[0] > 480:
            scale = 480 / combined_mask.shape[0]
            new_width = int(combined_mask.shape[1] * scale)
            combined_mask = cv2.resize(combined_mask, (new_width, 480))
            
        cv2.imshow("Processed Frame", combined_mask)
        
    except Exception as e:
        print(f"Error in debug display: {e}")


def run_detection_benchmark():
    """Run detection performance benchmark"""
    print("\n" + "="*60)
    print("DETECTION PERFORMANCE BENCHMARK")
    print("="*60)
    
    camera = CameraController()
    detector = ObjectDetector()
    
    if not camera.start():
        print("Failed to start camera")
        return
        
    print("Running benchmark for 30 seconds...")
    
    start_time = time.time()
    frame_count = 0
    detection_times = []
    
    try:
        while time.time() - start_time < 30:
            frame = camera.get_frame()
            if frame is None:
                continue
                
            # Time detection
            det_start = time.time()
            detected_objects = detector.detect_objects(frame)
            det_time = time.time() - det_start
            
            detection_times.append(det_time)
            frame_count += 1
            
            if frame_count % 30 == 0:
                avg_time = np.mean(detection_times[-30:])
                fps = 1.0 / avg_time if avg_time > 0 else 0
                print(f"Frames: {frame_count}, Avg FPS: {fps:.1f}, Objects: {len(detected_objects)}")
                
    except KeyboardInterrupt:
        print("Benchmark interrupted")
        
    finally:
        camera.stop()
        
    # Results
    total_time = time.time() - start_time
    avg_fps = frame_count / total_time
    avg_detection_time = np.mean(detection_times)
    
    print("\n" + "="*60)
    print("BENCHMARK RESULTS")
    print("="*60)
    print(f"Total frames: {frame_count}")
    print(f"Total time: {total_time:.1f}s")
    print(f"Average FPS: {avg_fps:.1f}")
    print(f"Average detection time: {avg_detection_time*1000:.1f}ms")
    print(f"Min detection time: {min(detection_times)*1000:.1f}ms")
    print(f"Max detection time: {max(detection_times)*1000:.1f}ms")
    print("="*60)


def main():
    """Main function"""
    if len(sys.argv) > 1 and sys.argv[1] == "--benchmark":
        run_detection_benchmark()
    else:
        test_object_detection()


if __name__ == "__main__":
    main()