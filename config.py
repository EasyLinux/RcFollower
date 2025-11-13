"""
Configuration settings for RC Plane Tracker
Edit these parameters to customize the tracking behavior
"""

import os

# =============================================================================
# HARDWARE CONFIGURATION
# =============================================================================

# Camera Settings
CAMERA_TYPE = "pi_camera"  # Options: "pi_camera", "usb_camera"
CAMERA_WIDTH = 640
CAMERA_HEIGHT = 480
CAMERA_FPS = 30
CAMERA_ROTATION = 0  # Rotation in degrees (0, 90, 180, 270)

# USB Camera specific (only used if CAMERA_TYPE = "usb_camera")
USB_CAMERA_INDEX = 0  # Usually 0 for first USB camera

# Servo Configuration
SERVO_DRIVER = "pca9685"  # Options: "pca9685", "gpio"

# PCA9685 Settings (only used if SERVO_DRIVER = "pca9685")
I2C_ADDRESS = 0x40
PWM_FREQUENCY = 50  # Hz

# GPIO Settings (only used if SERVO_DRIVER = "gpio")
PAN_SERVO_PIN = 18   # GPIO pin for pan servo
TILT_SERVO_PIN = 19  # GPIO pin for tilt servo

# Servo Channels (for PCA9685)
PAN_SERVO_CHANNEL = 0
TILT_SERVO_CHANNEL = 1

# Servo Physical Limits (in degrees)
PAN_MIN_ANGLE = -90
PAN_MAX_ANGLE = 90
PAN_CENTER_ANGLE = 0

TILT_MIN_ANGLE = -45
TILT_MAX_ANGLE = 45
TILT_CENTER_ANGLE = 0

# Servo PWM Pulse Widths (microseconds)
# Adjust these values during calibration
SERVO_MIN_PULSE = 500
SERVO_MAX_PULSE = 2500
SERVO_CENTER_PULSE = 1500

# =============================================================================
# TRACKING CONFIGURATION
# =============================================================================

# Object Detection
DETECTION_METHOD = "contour"  # Options: "contour", "cascade", "template"

# Contour Detection Settings
MIN_CONTOUR_AREA = 500
MAX_CONTOUR_AREA = 50000
CONTOUR_ASPECT_RATIO_MIN = 0.5
CONTOUR_ASPECT_RATIO_MAX = 5.0

# Color Detection (HSV values for plane detection)
# Default values for detecting dark objects against sky
LOWER_HSV = [0, 0, 0]      # Lower bound [H, S, V]
UPPER_HSV = [180, 255, 100] # Upper bound [H, S, V]

# Tracking Sensitivity
DETECTION_SENSITIVITY = 0.7  # 0.1 (low) to 1.0 (high)
TRACKING_SMOOTHING = 0.8     # 0.1 (responsive) to 0.9 (smooth)

# Target Zone (center area where tracking is optimal)
TARGET_ZONE_WIDTH = 0.3   # Fraction of frame width
TARGET_ZONE_HEIGHT = 0.3  # Fraction of frame height

# =============================================================================
# MOVEMENT CONTROL
# =============================================================================

# PID Controller Parameters
PID_PAN_P = 1.2    # Proportional gain for pan
PID_PAN_I = 0.1    # Integral gain for pan
PID_PAN_D = 0.05   # Derivative gain for pan

PID_TILT_P = 1.0   # Proportional gain for tilt
PID_TILT_I = 0.08  # Integral gain for tilt
PID_TILT_D = 0.04  # Derivative gain for tilt

# Movement Limits
MAX_SERVO_SPEED = 5.0      # Max degrees per frame
MIN_MOVEMENT_THRESHOLD = 2  # Minimum error before movement (degrees)

# Servo Update Rate
SERVO_UPDATE_RATE = 20  # Hz (updates per second)

# =============================================================================
# VIDEO RECORDING
# =============================================================================

# Recording Settings
RECORD_VIDEO = True
VIDEO_CODEC = "H264"      # Options: "H264", "MJPG"
VIDEO_QUALITY = 23        # H264 quality (10-40, lower = better)
VIDEO_BITRATE = 2000000   # Bitrate in bps

# File Settings
OUTPUT_DIRECTORY = "/home/pi/rc_tracker_recordings"
VIDEO_FILENAME_FORMAT = "rc_track_%Y%m%d_%H%M%S.mp4"
PHOTO_FILENAME_FORMAT = "rc_photo_%Y%m%d_%H%M%S.jpg"

# Auto-recording
AUTO_RECORD_ON_DETECTION = True
RECORD_BUFFER_SECONDS = 5  # Pre-record buffer time
MAX_RECORDING_TIME = 300   # Max recording time in seconds (5 minutes)

# =============================================================================
# SYSTEM SETTINGS
# =============================================================================

# Performance
TARGET_FPS = 30           # Target processing frame rate
SKIP_FRAMES = 1          # Process every Nth frame (1 = every frame)
THREADING_ENABLED = True  # Use threading for better performance

# Logging
LOG_LEVEL = "INFO"  # Options: "DEBUG", "INFO", "WARNING", "ERROR"
LOG_TO_FILE = True
LOG_FILE = "/var/log/rc_tracker.log"
LOG_MAX_SIZE = 10 * 1024 * 1024  # 10MB

# Debug Display
SHOW_DEBUG_WINDOW = True    # Show live video with tracking overlay
SHOW_DETECTION_BOXES = True # Draw bounding boxes around detected objects
SHOW_TARGET_ZONE = True     # Show target zone overlay
SHOW_TRACKING_INFO = True   # Show tracking statistics

# =============================================================================
# CALIBRATION SETTINGS
# =============================================================================

# Servo Calibration
SERVO_CALIBRATION_STEP = 5    # Degrees per calibration step
CALIBRATION_DELAY = 0.5       # Seconds between movements during calibration

# Detection Calibration
CALIBRATION_FRAMES = 100      # Frames to capture for background subtraction
BACKGROUND_LEARNING_RATE = 0.01

# Auto-calibration
AUTO_CALIBRATE_ON_START = False
CALIBRATION_SAVE_FILE = "calibration_data.json"

# =============================================================================
# ADVANCED SETTINGS
# =============================================================================

# Multi-target Tracking
MAX_TARGETS = 3              # Maximum number of objects to track
TARGET_TIMEOUT = 2.0         # Seconds before losing a target
TARGET_MERGE_DISTANCE = 50   # Pixel distance to merge targets

# Prediction (for fast-moving objects)
ENABLE_PREDICTION = True
PREDICTION_FRAMES = 3        # Frames to look ahead
PREDICTION_WEIGHT = 0.3      # How much to trust prediction (0-1)

# Noise Filtering
ENABLE_NOISE_FILTER = True
NOISE_FILTER_KERNEL_SIZE = 5
GAUSSIAN_BLUR_SIGMA = 1.0

# Emergency Settings
EMERGENCY_STOP_PIN = 21      # GPIO pin for emergency stop button
AUTO_HOME_TIMEOUT = 30       # Seconds before auto-homing when no target
WATCHDOG_TIMEOUT = 5         # Seconds before watchdog reset

# =============================================================================
# HELPER FUNCTIONS
# =============================================================================

def ensure_output_directory():
    """Create output directory if it doesn't exist"""
    if not os.path.exists(OUTPUT_DIRECTORY):
        os.makedirs(OUTPUT_DIRECTORY)

def get_video_path(timestamp=None):
    """Generate video file path with timestamp"""
    if timestamp is None:
        from datetime import datetime
        timestamp = datetime.now()
    ensure_output_directory()
    filename = timestamp.strftime(VIDEO_FILENAME_FORMAT)
    return os.path.join(OUTPUT_DIRECTORY, filename)

def get_photo_path(timestamp=None):
    """Generate photo file path with timestamp"""
    if timestamp is None:
        from datetime import datetime
        timestamp = datetime.now()
    ensure_output_directory()
    filename = timestamp.strftime(PHOTO_FILENAME_FORMAT)
    return os.path.join(OUTPUT_DIRECTORY, filename)

# =============================================================================
# VALIDATION
# =============================================================================

def validate_config():
    """Validate configuration parameters"""
    errors = []
    
    # Check servo angles
    if PAN_MIN_ANGLE >= PAN_MAX_ANGLE:
        errors.append("PAN_MIN_ANGLE must be less than PAN_MAX_ANGLE")
    
    if TILT_MIN_ANGLE >= TILT_MAX_ANGLE:
        errors.append("TILT_MIN_ANGLE must be less than TILT_MAX_ANGLE")
    
    # Check center angles are within limits
    if not (PAN_MIN_ANGLE <= PAN_CENTER_ANGLE <= PAN_MAX_ANGLE):
        errors.append("PAN_CENTER_ANGLE must be within servo limits")
    
    if not (TILT_MIN_ANGLE <= TILT_CENTER_ANGLE <= TILT_MAX_ANGLE):
        errors.append("TILT_CENTER_ANGLE must be within servo limits")
    
    # Check PID values are positive
    pid_params = [PID_PAN_P, PID_PAN_I, PID_PAN_D, PID_TILT_P, PID_TILT_I, PID_TILT_D]
    if any(p < 0 for p in pid_params):
        errors.append("PID parameters must be non-negative")
    
    # Check camera settings
    if CAMERA_FPS <= 0:
        errors.append("CAMERA_FPS must be positive")
    
    if CAMERA_WIDTH <= 0 or CAMERA_HEIGHT <= 0:
        errors.append("Camera resolution must be positive")
    
    return errors

# Validate configuration on import
_config_errors = validate_config()
if _config_errors:
    print("Configuration errors found:")
    for error in _config_errors:
        print(f"  - {error}")
    print("Please fix these errors before running the tracker.")