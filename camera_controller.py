"""
Camera Controller Module for RC Plane Tracker
Handles video capture, recording, and frame processing
"""

import cv2
import numpy as np
import threading
import time
import os
from datetime import datetime
from typing import Optional, Tuple, Any
import config

# Raspberry Pi camera imports
try:
    from picamera import PiCamera
    from picamera.array import PiRGBArray
    import picamera
    PICAMERA_AVAILABLE = True
except ImportError:
    PICAMERA_AVAILABLE = False
    print("PiCamera not available. Using OpenCV camera fallback.")


class CameraController:
    """Main camera controller class"""
    
    def __init__(self):
        self.camera = None
        self.camera_type = config.CAMERA_TYPE
        self.width = config.CAMERA_WIDTH
        self.height = config.CAMERA_HEIGHT
        self.fps = config.CAMERA_FPS
        
        # Frame management
        self.current_frame = None
        self.frame_lock = threading.Lock()
        self.frame_count = 0
        self.last_fps_time = time.time()
        self.actual_fps = 0
        
        # Recording
        self.is_recording = False
        self.video_writer = None
        self.recording_start_time = None
        self.recording_filename = None
        
        # Threading
        self.capture_thread = None
        self.running = False
        
        # Frame buffer for pre-recording
        self.frame_buffer = []
        self.buffer_size = config.RECORD_BUFFER_SECONDS * config.CAMERA_FPS
        
        # Initialize camera
        self._initialize_camera()
        
    def _initialize_camera(self):
        """Initialize camera based on configuration"""
        try:
            if self.camera_type == "pi_camera" and PICAMERA_AVAILABLE:
                self._init_pi_camera()
            else:
                self._init_usb_camera()
        except Exception as e:
            print(f"Error initializing camera: {e}")
            self.camera = None
            
    def _init_pi_camera(self):
        """Initialize Raspberry Pi camera"""
        try:
            self.camera = PiCamera()
            self.camera.resolution = (self.width, self.height)
            self.camera.framerate = self.fps
            self.camera.rotation = config.CAMERA_ROTATION
            
            # Camera settings for better tracking
            self.camera.shutter_speed = 0  # Auto
            self.camera.exposure_mode = 'sports'  # Fast moving objects
            self.camera.awb_mode = 'auto'
            
            # Allow camera to warm up
            time.sleep(2)
            
            print(f"Pi Camera initialized: {self.width}x{self.height}@{self.fps}fps")
            
        except Exception as e:
            print(f"Failed to initialize Pi Camera: {e}")
            self.camera = None
            
    def _init_usb_camera(self):
        """Initialize USB camera"""
        try:
            self.camera = cv2.VideoCapture(config.USB_CAMERA_INDEX)
            
            if not self.camera.isOpened():
                raise Exception("Could not open camera")
                
            # Set camera properties
            self.camera.set(cv2.CAP_PROP_FRAME_WIDTH, self.width)
            self.camera.set(cv2.CAP_PROP_FRAME_HEIGHT, self.height)
            self.camera.set(cv2.CAP_PROP_FPS, self.fps)
            
            # Verify settings
            actual_width = self.camera.get(cv2.CAP_PROP_FRAME_WIDTH)
            actual_height = self.camera.get(cv2.CAP_PROP_FRAME_HEIGHT)
            actual_fps = self.camera.get(cv2.CAP_PROP_FPS)
            
            print(f"USB Camera initialized: {int(actual_width)}x{int(actual_height)}@{actual_fps}fps")
            
        except Exception as e:
            print(f"Failed to initialize USB Camera: {e}")
            self.camera = None
            
    def start(self):
        """Start camera capture"""
        if self.camera is None:
            print("No camera available")
            return False
            
        if self.running:
            return True
            
        self.running = True
        
        # Start capture thread
        self.capture_thread = threading.Thread(target=self._capture_loop, daemon=True)
        self.capture_thread.start()
        
        print("Camera capture started")
        return True
        
    def stop(self):
        """Stop camera capture"""
        self.running = False
        
        # Stop recording if active
        if self.is_recording:
            self.stop_recording()
            
        # Wait for thread to finish
        if self.capture_thread and self.capture_thread.is_alive():
            self.capture_thread.join(timeout=2.0)
            
        # Cleanup camera
        if self.camera:
            if hasattr(self.camera, 'close'):
                self.camera.close()
            else:
                self.camera.release()
                
        print("Camera stopped")
        
    def _capture_loop(self):
        """Main capture loop running in separate thread"""
        if self.camera_type == "pi_camera" and PICAMERA_AVAILABLE:
            self._pi_camera_loop()
        else:
            self._usb_camera_loop()
            
    def _pi_camera_loop(self):
        """Capture loop for Pi Camera"""
        try:
            raw_capture = PiRGBArray(self.camera, size=(self.width, self.height))
            
            for frame in self.camera.capture_continuous(raw_capture, format="bgr", use_video_port=True):
                if not self.running:
                    break
                    
                # Get frame array
                image = frame.array
                
                # Process frame
                self._process_frame(image)
                
                # Clear stream for next frame
                raw_capture.truncate(0)
                
        except Exception as e:
            print(f"Error in Pi camera capture loop: {e}")
            
    def _usb_camera_loop(self):
        """Capture loop for USB Camera"""
        try:
            while self.running:
                ret, frame = self.camera.read()
                
                if not ret:
                    print("Failed to read frame from camera")
                    break
                    
                # Apply rotation if needed
                if config.CAMERA_ROTATION != 0:
                    frame = self._rotate_frame(frame, config.CAMERA_ROTATION)
                    
                # Process frame
                self._process_frame(frame)
                
        except Exception as e:
            print(f"Error in USB camera capture loop: {e}")
            
    def _rotate_frame(self, frame: np.ndarray, angle: int) -> np.ndarray:
        """Rotate frame by specified angle"""
        if angle == 90:
            return cv2.rotate(frame, cv2.ROTATE_90_CLOCKWISE)
        elif angle == 180:
            return cv2.rotate(frame, cv2.ROTATE_180)
        elif angle == 270:
            return cv2.rotate(frame, cv2.ROTATE_90_COUNTERCLOCKWISE)
        else:
            return frame
            
    def _process_frame(self, frame: np.ndarray):
        """Process captured frame"""
        with self.frame_lock:
            self.current_frame = frame.copy()
            self.frame_count += 1
            
            # Calculate FPS
            current_time = time.time()
            if current_time - self.last_fps_time >= 1.0:
                self.actual_fps = self.frame_count / (current_time - self.last_fps_time)
                self.frame_count = 0
                self.last_fps_time = current_time
                
        # Add to buffer for pre-recording
        if len(self.frame_buffer) >= self.buffer_size:
            self.frame_buffer.pop(0)
        self.frame_buffer.append(frame.copy())
        
        # Write to video file if recording
        if self.is_recording and self.video_writer:
            self.video_writer.write(frame)
            
    def get_frame(self) -> Optional[np.ndarray]:
        """Get the latest frame"""
        with self.frame_lock:
            if self.current_frame is not None:
                return self.current_frame.copy()
            return None
            
    def get_fps(self) -> float:
        """Get actual camera FPS"""
        return self.actual_fps
        
    def start_recording(self, filename: str = None) -> bool:
        """Start video recording"""
        if self.is_recording:
            return True
            
        if filename is None:
            filename = config.get_video_path()
            
        try:
            # Create output directory
            os.makedirs(os.path.dirname(filename), exist_ok=True)
            
            # Initialize video writer
            fourcc = cv2.VideoWriter_fourcc(*self._get_codec())
            self.video_writer = cv2.VideoWriter(
                filename,
                fourcc,
                self.fps,
                (self.width, self.height)
            )
            
            if not self.video_writer.isOpened():
                print("Failed to initialize video writer")
                return False
                
            self.is_recording = True
            self.recording_filename = filename
            self.recording_start_time = time.time()
            
            # Write pre-recorded buffer if available
            if config.RECORD_BUFFER_SECONDS > 0 and self.frame_buffer:
                for buffered_frame in self.frame_buffer:
                    self.video_writer.write(buffered_frame)
                    
            print(f"Started recording to {filename}")
            return True
            
        except Exception as e:
            print(f"Error starting recording: {e}")
            return False
            
    def stop_recording(self) -> Optional[str]:
        """Stop video recording"""
        if not self.is_recording:
            return None
            
        filename = self.recording_filename
        
        try:
            self.is_recording = False
            
            if self.video_writer:
                self.video_writer.release()
                self.video_writer = None
                
            recording_duration = time.time() - self.recording_start_time
            print(f"Stopped recording. Duration: {recording_duration:.1f}s")
            print(f"Video saved: {filename}")
            
            return filename
            
        except Exception as e:
            print(f"Error stopping recording: {e}")
            return None
            
    def save_frame(self, filename: str = None) -> bool:
        """Save current frame as image"""
        frame = self.get_frame()
        
        if frame is None:
            print("No frame available to save")
            return False
            
        if filename is None:
            filename = config.get_photo_path()
            
        try:
            os.makedirs(os.path.dirname(filename), exist_ok=True)
            cv2.imwrite(filename, frame)
            print(f"Frame saved: {filename}")
            return True
            
        except Exception as e:
            print(f"Error saving frame: {e}")
            return False
            
    def _get_codec(self) -> str:
        """Get video codec based on configuration"""
        if config.VIDEO_CODEC == "H264":
            return "H264"
        elif config.VIDEO_CODEC == "MJPG":
            return "MJPG"
        else:
            return "XVID"  # Fallback
            
    def is_camera_available(self) -> bool:
        """Check if camera is available"""
        return self.camera is not None
        
    def get_camera_info(self) -> dict:
        """Get camera information"""
        return {
            'type': self.camera_type,
            'width': self.width,
            'height': self.height,
            'fps': self.fps,
            'actual_fps': self.actual_fps,
            'available': self.is_camera_available(),
            'recording': self.is_recording
        }
        
    def set_camera_settings(self, **settings):
        """Update camera settings"""
        if not self.camera:
            return False
            
        try:
            if self.camera_type == "pi_camera" and PICAMERA_AVAILABLE:
                # Pi Camera settings
                for key, value in settings.items():
                    if hasattr(self.camera, key):
                        setattr(self.camera, key, value)
                        
            else:
                # USB Camera settings
                setting_map = {
                    'brightness': cv2.CAP_PROP_BRIGHTNESS,
                    'contrast': cv2.CAP_PROP_CONTRAST,
                    'saturation': cv2.CAP_PROP_SATURATION,
                    'exposure': cv2.CAP_PROP_EXPOSURE,
                    'gain': cv2.CAP_PROP_GAIN
                }
                
                for key, value in settings.items():
                    if key in setting_map:
                        self.camera.set(setting_map[key], value)
                        
            return True
            
        except Exception as e:
            print(f"Error setting camera parameters: {e}")
            return False
            
    def auto_adjust_settings(self, frame: np.ndarray):
        """Automatically adjust camera settings based on frame analysis"""
        if not self.camera or self.camera_type != "pi_camera":
            return
            
        try:
            # Analyze frame brightness
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            brightness = np.mean(gray)
            
            # Adjust exposure based on brightness
            if brightness < 80:  # Too dark
                if hasattr(self.camera, 'shutter_speed') and self.camera.shutter_speed > 1000:
                    self.camera.shutter_speed = max(1000, self.camera.shutter_speed - 1000)
            elif brightness > 170:  # Too bright
                if hasattr(self.camera, 'shutter_speed'):
                    self.camera.shutter_speed = min(10000, self.camera.shutter_speed + 1000)
                    
        except Exception as e:
            print(f"Error in auto-adjustment: {e}")


# Convenience function for testing
def test_camera_controller():
    """Test the camera controller"""
    controller = CameraController()
    
    if not controller.start():
        print("Failed to start camera")
        return
        
    try:
        print("Testing camera for 10 seconds...")
        print("Press 's' to save frame, 'r' to toggle recording, 'q' to quit")
        
        start_time = time.time()
        
        while time.time() - start_time < 10:
            frame = controller.get_frame()
            
            if frame is not None:
                # Display frame (if running on system with display)
                cv2.imshow("Camera Test", frame)
                
                key = cv2.waitKey(1) & 0xFF
                if key == ord('q'):
                    break
                elif key == ord('s'):
                    controller.save_frame()
                elif key == ord('r'):
                    if controller.is_recording:
                        controller.stop_recording()
                    else:
                        controller.start_recording()
                        
            time.sleep(0.1)
            
        cv2.destroyAllWindows()
        
        # Print camera info
        info = controller.get_camera_info()
        print(f"Camera Info: {info}")
        
    finally:
        controller.stop()


if __name__ == "__main__":
    test_camera_controller()