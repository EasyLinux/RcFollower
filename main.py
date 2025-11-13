#!/usr/bin/env python3
"""
RC Plane Tracker - Main Application
Autonomous RC plane tracking system using camera and servo control
"""

import sys
import time
import signal
import argparse
import threading
from typing import Optional, Tuple
import numpy as np
import cv2

# Import our modules
import config
from camera_controller import CameraController
from servo_controller import ServoController
from object_detector import ObjectDetector

# Utility imports
import os
import logging
from datetime import datetime


class RCPlaneTracker:
    """Main tracking application class"""
    
    def __init__(self, args):
        self.args = args
        
        # Core components
        self.camera_controller = None
        self.servo_controller = None
        self.object_detector = None
        
        # State variables
        self.running = False
        self.tracking_active = False
        self.auto_record_active = False
        
        # Tracking state
        self.target_position = None
        self.last_target_time = 0
        self.frames_without_target = 0
        
        # Performance monitoring
        self.frame_count = 0
        self.start_time = time.time()
        self.last_fps_time = time.time()
        self.current_fps = 0
        
        # Threading
        self.main_thread = None
        self.display_thread = None
        
        # Emergency stop
        self.emergency_stop = False
        
        # Setup logging
        self._setup_logging()
        
        # Setup signal handlers
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)
        
        self.logger.info("RC Plane Tracker initialized")
        
    def _setup_logging(self):
        """Setup logging configuration"""
        log_level = getattr(logging, config.LOG_LEVEL.upper())
        
        # Create logger
        self.logger = logging.getLogger('RCTracker')
        self.logger.setLevel(log_level)
        
        # Create formatter
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        
        # Console handler
        console_handler = logging.StreamHandler()
        console_handler.setFormatter(formatter)
        self.logger.addHandler(console_handler)
        
        # File handler if enabled
        if config.LOG_TO_FILE:
            try:
                os.makedirs(os.path.dirname(config.LOG_FILE), exist_ok=True)
                file_handler = logging.FileHandler(config.LOG_FILE)
                file_handler.setFormatter(formatter)
                self.logger.addHandler(file_handler)
            except Exception as e:
                self.logger.warning(f"Could not setup file logging: {e}")
                
    def _signal_handler(self, signum, frame):
        """Handle shutdown signals"""
        self.logger.info(f"Received signal {signum}, shutting down...")
        self.shutdown()
        
    def initialize(self) -> bool:
        """Initialize all components"""
        self.logger.info("Initializing components...")
        
        try:
            # Initialize camera
            self.camera_controller = CameraController()
            if not self.camera_controller.start():
                self.logger.error("Failed to start camera")
                return False
                
            # Initialize servo controller
            self.servo_controller = ServoController()
            self.servo_controller.start()
            
            # Initialize object detector
            self.object_detector = ObjectDetector()
            
            # Auto-calibrate if enabled
            if config.AUTO_CALIBRATE_ON_START:
                self._auto_calibrate()
                
            self.logger.info("All components initialized successfully")
            return True
            
        except Exception as e:
            self.logger.error(f"Error during initialization: {e}")
            return False
            
    def _auto_calibrate(self):
        """Perform automatic calibration"""
        self.logger.info("Starting auto-calibration...")
        
        # Collect background frames for calibration
        calibration_frames = []
        
        for i in range(config.CALIBRATION_FRAMES):
            frame = self.camera_controller.get_frame()
            if frame is not None:
                calibration_frames.append(frame)
                
            time.sleep(0.1)
            
        # Calibrate background subtractor
        if calibration_frames:
            self.object_detector.calibrate_background(calibration_frames)
            
        self.logger.info("Auto-calibration complete")
        
    def start(self):
        """Start the tracking system"""
        if not self.initialize():
            self.logger.error("Initialization failed")
            return False
            
        self.running = True
        self.tracking_active = True
        
        # Start main tracking thread
        self.main_thread = threading.Thread(target=self._main_loop, daemon=True)
        self.main_thread.start()
        
        # Start display thread if debug window enabled
        if config.SHOW_DEBUG_WINDOW:
            self.display_thread = threading.Thread(target=self._display_loop, daemon=True)
            self.display_thread.start()
            
        self.logger.info("RC Plane Tracker started")
        return True
        
    def stop(self):
        """Stop the tracking system"""
        self.logger.info("Stopping RC Plane Tracker...")
        
        self.running = False
        self.tracking_active = False
        
        # Wait for threads to finish
        if self.main_thread and self.main_thread.is_alive():
            self.main_thread.join(timeout=2.0)
            
        if self.display_thread and self.display_thread.is_alive():
            self.display_thread.join(timeout=1.0)
            
        self.logger.info("RC Plane Tracker stopped")
        
    def shutdown(self):
        """Shutdown all components"""
        self.stop()
        
        # Shutdown components
        if self.camera_controller:
            self.camera_controller.stop()
            
        if self.servo_controller:
            self.servo_controller.stop()
            
        # Close any OpenCV windows
        cv2.destroyAllWindows()
        
        self.logger.info("Shutdown complete")
        
    def _main_loop(self):
        """Main tracking loop"""
        self.logger.info("Main tracking loop started")
        
        last_frame_time = time.time()
        
        while self.running:
            try:
                current_time = time.time()
                
                # Get frame from camera
                frame = self.camera_controller.get_frame()
                if frame is None:
                    time.sleep(0.01)
                    continue
                    
                # Skip frames if configured
                if self.frame_count % (config.SKIP_FRAMES + 1) != 0:
                    self.frame_count += 1
                    continue
                    
                # Detect objects in frame
                detected_objects = self.object_detector.detect_objects(frame)
                
                # Process detections
                self._process_detections(detected_objects, current_time)
                
                # Update servo positions
                self._update_servo_positions()
                
                # Handle auto-recording
                self._handle_auto_recording(detected_objects)
                
                # Update performance metrics
                self._update_performance_metrics(current_time)
                
                # Frame rate limiting
                frame_time = time.time() - current_time
                target_frame_time = 1.0 / config.TARGET_FPS
                if frame_time < target_frame_time:
                    time.sleep(target_frame_time - frame_time)
                    
                self.frame_count += 1
                
            except Exception as e:
                self.logger.error(f"Error in main loop: {e}")
                time.sleep(0.1)
                
        self.logger.info("Main tracking loop ended")
        
    def _process_detections(self, detected_objects, current_time):
        """Process detected objects and update tracking"""
        if detected_objects and self.tracking_active:
            # Get primary target (highest confidence)
            primary_target = max(detected_objects, key=lambda obj: obj.confidence)
            
            self.target_position = primary_target.center
            self.last_target_time = current_time
            self.frames_without_target = 0
            
            self.logger.debug(f"Target detected at {self.target_position} "
                            f"with confidence {primary_target.confidence:.2f}")
                            
        else:
            # No target detected
            self.frames_without_target += 1
            
            # Use prediction if available
            if config.ENABLE_PREDICTION:
                predicted_pos = self.object_detector.predict_next_position()
                if predicted_pos:
                    self.target_position = predicted_pos
                    self.logger.debug(f"Using predicted position: {predicted_pos}")
                    
            # Auto-home if no target for too long
            if (current_time - self.last_target_time > config.AUTO_HOME_TIMEOUT and 
                self.frames_without_target > config.TARGET_FPS * 2):
                self._auto_home()
                
    def _update_servo_positions(self):
        """Update servo positions based on target"""
        if not self.target_position or self.emergency_stop:
            return
            
        # Calculate frame center
        frame_center_x = config.CAMERA_WIDTH // 2
        frame_center_y = config.CAMERA_HEIGHT // 2
        
        # Calculate error from center
        error_x = self.target_position[0] - frame_center_x
        error_y = self.target_position[1] - frame_center_y
        
        # Convert pixel error to angle error
        # Assuming field of view of ~60 degrees horizontally
        fov_h = 60.0  # degrees
        fov_v = fov_h * config.CAMERA_HEIGHT / config.CAMERA_WIDTH
        
        angle_per_pixel_h = fov_h / config.CAMERA_WIDTH
        angle_per_pixel_v = fov_v / config.CAMERA_HEIGHT
        
        angle_error_pan = error_x * angle_per_pixel_h
        angle_error_tilt = -error_y * angle_per_pixel_v  # Negative for correct direction
        
        # Apply smoothing
        smoothing = config.TRACKING_SMOOTHING
        angle_error_pan *= (1.0 - smoothing)
        angle_error_tilt *= (1.0 - smoothing)
        
        # Get current servo positions
        current_pan, current_tilt = self.servo_controller.get_current_angles()
        
        # Calculate new target positions
        new_pan = current_pan + angle_error_pan
        new_tilt = current_tilt + angle_error_tilt
        
        # Set servo targets
        self.servo_controller.set_target(new_pan, new_tilt)
        
        self.logger.debug(f"Servo targets: pan={new_pan:.1f}°, tilt={new_tilt:.1f}°")
        
    def _handle_auto_recording(self, detected_objects):
        """Handle automatic recording based on detection"""
        if not config.AUTO_RECORD_ON_DETECTION:
            return
            
        has_objects = len(detected_objects) > 0
        
        # Start recording if objects detected and not already recording
        if has_objects and not self.camera_controller.is_recording:
            if self.camera_controller.start_recording():
                self.auto_record_active = True
                self.logger.info("Auto-recording started")
                
        # Stop recording if no objects for a while or max time reached
        elif self.camera_controller.is_recording:
            recording_time = time.time() - self.camera_controller.recording_start_time
            
            if (not has_objects and self.frames_without_target > config.TARGET_FPS * 5) or \
               recording_time > config.MAX_RECORDING_TIME:
                
                filename = self.camera_controller.stop_recording()
                if filename:
                    self.logger.info(f"Auto-recording stopped: {filename}")
                self.auto_record_active = False
                
    def _auto_home(self):
        """Return servos to home position"""
        self.logger.info("Auto-homing servos")
        self.servo_controller.home()
        self.target_position = None
        
    def _update_performance_metrics(self, current_time):
        """Update performance tracking metrics"""
        if current_time - self.last_fps_time >= 1.0:
            self.current_fps = self.frame_count / (current_time - self.start_time)
            self.last_fps_time = current_time
            
    def _display_loop(self):
        """Display loop for debug window"""
        self.logger.info("Display loop started")
        
        while self.running:
            try:
                # Get current frame
                frame = self.camera_controller.get_frame()
                if frame is None:
                    time.sleep(0.1)
                    continue
                    
                # Get detected objects
                detected_objects = []  # Would need to store this from main loop
                
                # Add visualization
                if hasattr(self.object_detector, 'visualize_detection'):
                    vis_frame = self.object_detector.visualize_detection(frame, detected_objects)
                else:
                    vis_frame = frame.copy()
                    
                # Add status information
                self._add_status_overlay(vis_frame)
                
                # Display frame
                cv2.imshow("RC Plane Tracker", vis_frame)
                
                # Handle keyboard input
                key = cv2.waitKey(1) & 0xFF
                self._handle_keyboard_input(key)
                
            except Exception as e:
                self.logger.error(f"Error in display loop: {e}")
                time.sleep(0.1)
                
        cv2.destroyAllWindows()
        self.logger.info("Display loop ended")
        
    def _add_status_overlay(self, frame):
        """Add status information overlay to frame"""
        try:
            # Status text
            status_lines = [
                f"FPS: {self.current_fps:.1f}",
                f"Tracking: {'ON' if self.tracking_active else 'OFF'}",
                f"Recording: {'ON' if self.camera_controller.is_recording else 'OFF'}",
                f"Target: {self.target_position if self.target_position else 'None'}"
            ]
            
            # Servo positions
            if self.servo_controller:
                pan, tilt = self.servo_controller.get_current_angles()
                status_lines.append(f"Pan: {pan:.1f}° Tilt: {tilt:.1f}°")
                
            # Draw status text
            y_offset = 30
            for line in status_lines:
                cv2.putText(frame, line, (10, y_offset),
                          cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
                y_offset += 25
                
        except Exception as e:
            self.logger.error(f"Error adding status overlay: {e}")
            
    def _handle_keyboard_input(self, key):
        """Handle keyboard input from display window"""
        if key == ord('q'):
            self.logger.info("Quit requested via keyboard")
            self.shutdown()
            
        elif key == ord('t'):
            self.tracking_active = not self.tracking_active
            self.logger.info(f"Tracking {'enabled' if self.tracking_active else 'disabled'}")
            
        elif key == ord('r'):
            if self.camera_controller.is_recording:
                filename = self.camera_controller.stop_recording()
                self.logger.info(f"Recording stopped: {filename}")
            else:
                if self.camera_controller.start_recording():
                    self.logger.info("Recording started")
                    
        elif key == ord('s'):
            filename = self.camera_controller.save_frame()
            self.logger.info(f"Frame saved: {filename}")
            
        elif key == ord('h'):
            self._auto_home()
            
        elif key == ord('c'):
            # Reset object detection
            self.object_detector.reset_tracking()
            self.logger.info("Tracking reset")
            
    def get_status(self) -> dict:
        """Get current system status"""
        status = {
            'running': self.running,
            'tracking_active': self.tracking_active,
            'target_position': self.target_position,
            'fps': self.current_fps,
            'frames_processed': self.frame_count,
            'uptime': time.time() - self.start_time
        }
        
        if self.camera_controller:
            status['camera'] = self.camera_controller.get_camera_info()
            
        if self.servo_controller:
            status['servo_position'] = self.servo_controller.get_current_angles()
            status['servo_target'] = self.servo_controller.get_target_angles()
            
        if self.object_detector:
            status['detection'] = self.object_detector.get_tracking_info()
            
        return status


def parse_arguments():
    """Parse command line arguments"""
    parser = argparse.ArgumentParser(description="RC Plane Tracker")
    
    parser.add_argument('--sensitivity', type=float, default=config.DETECTION_SENSITIVITY,
                       help='Detection sensitivity (0.1-1.0)')
    
    parser.add_argument('--record-video', action='store_true',
                       help='Start recording immediately')
    
    parser.add_argument('--no-display', action='store_true',
                       help='Disable debug display window')
    
    parser.add_argument('--log-level', choices=['DEBUG', 'INFO', 'WARNING', 'ERROR'],
                       default=config.LOG_LEVEL, help='Logging level')
    
    parser.add_argument('--config-file', type=str,
                       help='Custom configuration file')
    
    parser.add_argument('--calibrate', action='store_true',
                       help='Run servo calibration and exit')
    
    parser.add_argument('--test-detection', action='store_true',
                       help='Test object detection and exit')
    
    return parser.parse_args()


def main():
    """Main entry point"""
    args = parse_arguments()
    
    # Update config based on arguments
    if args.sensitivity:
        config.DETECTION_SENSITIVITY = args.sensitivity
        
    if args.no_display:
        config.SHOW_DEBUG_WINDOW = False
        
    if args.log_level:
        config.LOG_LEVEL = args.log_level
        
    # Handle special modes
    if args.calibrate:
        from servo_controller import ServoController
        controller = ServoController()
        controller.start()
        try:
            print("Starting servo calibration...")
            # Run calibration for each servo
            pan_data = controller.calibrate_servo("pan")
            tilt_data = controller.calibrate_servo("tilt")
            controller.save_calibration()
            print("Calibration complete!")
        finally:
            controller.stop()
        return
        
    if args.test_detection:
        from object_detector import test_detector
        test_detector()
        return
        
    # Create and run tracker
    tracker = RCPlaneTracker(args)
    
    try:
        if tracker.start():
            # Start recording if requested
            if args.record_video and tracker.camera_controller:
                tracker.camera_controller.start_recording()
                
            print("RC Plane Tracker is running...")
            print("Press Ctrl+C to stop, or 'q' in the display window")
            
            # Keep main thread alive
            while tracker.running:
                time.sleep(1)
                
                # Print status periodically
                if hasattr(tracker, 'logger'):
                    status = tracker.get_status()
                    tracker.logger.debug(f"Status: FPS={status['fps']:.1f}, "
                                       f"Target={status['target_position']}")
                
    except KeyboardInterrupt:
        print("\nShutdown requested...")
        
    finally:
        tracker.shutdown()
        print("RC Plane Tracker stopped")


if __name__ == "__main__":
    main()