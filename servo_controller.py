"""
Servo Controller Module for RC Plane Tracker
Handles precise servo movement and positioning for pan/tilt tracking
"""

import time
import threading
import json
import os
from typing import Tuple, Optional
import config

# Import appropriate libraries based on configuration
if config.SERVO_DRIVER == "pca9685":
    try:
        import board
        import busio
        from adafruit_servokit import ServoKit
        PCA9685_AVAILABLE = True
    except ImportError:
        print("Warning: Adafruit libraries not found. Install with: pip install adafruit-circuitpython-servokit")
        PCA9685_AVAILABLE = False

if config.SERVO_DRIVER == "gpio":
    try:
        import RPi.GPIO as GPIO
        GPIO_AVAILABLE = True
    except ImportError:
        print("Warning: RPi.GPIO not available. Running in simulation mode.")
        GPIO_AVAILABLE = False


class PIDController:
    """PID Controller for smooth servo movement"""
    
    def __init__(self, kp: float, ki: float, kd: float):
        self.kp = kp
        self.ki = ki
        self.kd = kd
        
        self.previous_error = 0
        self.integral = 0
        self.last_time = time.time()
        
    def compute(self, setpoint: float, current: float) -> float:
        """Compute PID output"""
        current_time = time.time()
        dt = current_time - self.last_time
        
        if dt <= 0:
            dt = 0.01  # Prevent division by zero
            
        error = setpoint - current
        
        # Proportional term
        proportional = self.kp * error
        
        # Integral term
        self.integral += error * dt
        integral = self.ki * self.integral
        
        # Derivative term
        derivative = self.kd * (error - self.previous_error) / dt
        
        # Calculate output
        output = proportional + integral + derivative
        
        # Update for next iteration
        self.previous_error = error
        self.last_time = current_time
        
        return output
    
    def reset(self):
        """Reset PID controller state"""
        self.previous_error = 0
        self.integral = 0
        self.last_time = time.time()


class ServoController:
    """Main servo controller class"""
    
    def __init__(self):
        self.pan_angle = config.PAN_CENTER_ANGLE
        self.tilt_angle = config.TILT_CENTER_ANGLE
        
        # Initialize PID controllers
        self.pan_pid = PIDController(config.PID_PAN_P, config.PID_PAN_I, config.PID_PAN_D)
        self.tilt_pid = PIDController(config.PID_TILT_P, config.PID_TILT_I, config.PID_TILT_D)
        
        # Target angles
        self.target_pan = self.pan_angle
        self.target_tilt = self.tilt_angle
        
        # Movement constraints
        self.max_speed = config.MAX_SERVO_SPEED
        self.min_threshold = config.MIN_MOVEMENT_THRESHOLD
        
        # Threading for smooth movement
        self.movement_thread = None
        self.running = False
        self.lock = threading.Lock()
        
        # Initialize hardware
        self.servo_driver = None
        self._initialize_hardware()
        
        # Load calibration if available
        self._load_calibration()
        
    def _initialize_hardware(self):
        """Initialize servo hardware based on configuration"""
        try:
            if config.SERVO_DRIVER == "pca9685" and PCA9685_AVAILABLE:
                self._init_pca9685()
            elif config.SERVO_DRIVER == "gpio" and GPIO_AVAILABLE:
                self._init_gpio()
            else:
                print("Warning: Running in simulation mode (no hardware control)")
                self.servo_driver = None
        except Exception as e:
            print(f"Error initializing servo hardware: {e}")
            self.servo_driver = None
            
    def _init_pca9685(self):
        """Initialize PCA9685 servo driver"""
        try:
            i2c = busio.I2C(board.SCL, board.SDA)
            self.servo_driver = ServoKit(channels=16, i2c=i2c, address=config.I2C_ADDRESS)
            
            # Configure servo parameters
            for channel in [config.PAN_SERVO_CHANNEL, config.TILT_SERVO_CHANNEL]:
                self.servo_driver.servo[channel].set_pulse_width_range(
                    config.SERVO_MIN_PULSE, config.SERVO_MAX_PULSE
                )
                
            print("PCA9685 servo driver initialized successfully")
            
        except Exception as e:
            print(f"Failed to initialize PCA9685: {e}")
            self.servo_driver = None
            
    def _init_gpio(self):
        """Initialize GPIO servo control"""
        try:
            GPIO.setmode(GPIO.BCM)
            GPIO.setwarnings(False)
            
            # Setup PWM pins
            GPIO.setup(config.PAN_SERVO_PIN, GPIO.OUT)
            GPIO.setup(config.TILT_SERVO_PIN, GPIO.OUT)
            
            self.pan_pwm = GPIO.PWM(config.PAN_SERVO_PIN, config.PWM_FREQUENCY)
            self.tilt_pwm = GPIO.PWM(config.TILT_SERVO_PIN, config.PWM_FREQUENCY)
            
            self.pan_pwm.start(0)
            self.tilt_pwm.start(0)
            
            print("GPIO servo control initialized successfully")
            
        except Exception as e:
            print(f"Failed to initialize GPIO: {e}")
            self.servo_driver = None
            
    def _angle_to_duty_cycle(self, angle: float) -> float:
        """Convert angle to PWM duty cycle for GPIO control"""
        # Map angle to pulse width
        pulse_width = config.SERVO_CENTER_PULSE + (angle / 90.0) * (config.SERVO_MAX_PULSE - config.SERVO_CENTER_PULSE) / 2
        
        # Convert to duty cycle (pulse_width in microseconds, period is 20ms = 20000 microseconds)
        duty_cycle = (pulse_width / 20000.0) * 100.0
        return duty_cycle
        
    def _move_servo_hardware(self, pan_angle: float, tilt_angle: float):
        """Move servos to specified angles"""
        if self.servo_driver is None:
            return
            
        try:
            # Constrain angles to limits
            pan_angle = max(config.PAN_MIN_ANGLE, min(config.PAN_MAX_ANGLE, pan_angle))
            tilt_angle = max(config.TILT_MIN_ANGLE, min(config.TILT_MAX_ANGLE, tilt_angle))
            
            if config.SERVO_DRIVER == "pca9685":
                self.servo_driver.servo[config.PAN_SERVO_CHANNEL].angle = pan_angle + 90  # ServoKit expects 0-180
                self.servo_driver.servo[config.TILT_SERVO_CHANNEL].angle = tilt_angle + 90
                
            elif config.SERVO_DRIVER == "gpio":
                pan_duty = self._angle_to_duty_cycle(pan_angle)
                tilt_duty = self._angle_to_duty_cycle(tilt_angle)
                
                self.pan_pwm.ChangeDutyCycle(pan_duty)
                self.tilt_pwm.ChangeDutyCycle(tilt_duty)
                
        except Exception as e:
            print(f"Error moving servos: {e}")
            
    def start(self):
        """Start the servo controller"""
        if self.running:
            return
            
        self.running = True
        
        # Start movement thread
        if config.THREADING_ENABLED:
            self.movement_thread = threading.Thread(target=self._movement_loop, daemon=True)
            self.movement_thread.start()
            
        # Move to center position
        self.home()
        
        print("Servo controller started")
        
    def stop(self):
        """Stop the servo controller"""
        self.running = False
        
        if self.movement_thread and self.movement_thread.is_alive():
            self.movement_thread.join(timeout=1.0)
            
        # Cleanup hardware
        if config.SERVO_DRIVER == "gpio" and hasattr(self, 'pan_pwm'):
            self.pan_pwm.stop()
            self.tilt_pwm.stop()
            GPIO.cleanup()
            
        print("Servo controller stopped")
        
    def _movement_loop(self):
        """Main movement loop running in separate thread"""
        update_rate = 1.0 / config.SERVO_UPDATE_RATE
        
        while self.running:
            try:
                with self.lock:
                    current_time = time.time()
                    
                    # Calculate PID output
                    pan_output = self.pan_pid.compute(self.target_pan, self.pan_angle)
                    tilt_output = self.tilt_pid.compute(self.target_tilt, self.tilt_angle)
                    
                    # Limit movement speed
                    pan_output = max(-self.max_speed, min(self.max_speed, pan_output))
                    tilt_output = max(-self.max_speed, min(self.max_speed, tilt_output))
                    
                    # Apply movement if above threshold
                    if abs(pan_output) > self.min_threshold:
                        self.pan_angle += pan_output * update_rate
                        
                    if abs(tilt_output) > self.min_threshold:
                        self.tilt_angle += tilt_output * update_rate
                        
                    # Constrain to limits
                    self.pan_angle = max(config.PAN_MIN_ANGLE, min(config.PAN_MAX_ANGLE, self.pan_angle))
                    self.tilt_angle = max(config.TILT_MIN_ANGLE, min(config.TILT_MAX_ANGLE, self.tilt_angle))
                    
                    # Move hardware
                    self._move_servo_hardware(self.pan_angle, self.tilt_angle)
                    
                time.sleep(update_rate)
                
            except Exception as e:
                print(f"Error in movement loop: {e}")
                time.sleep(0.1)
                
    def set_target(self, pan_angle: float, tilt_angle: float):
        """Set target angles for servos"""
        with self.lock:
            self.target_pan = max(config.PAN_MIN_ANGLE, min(config.PAN_MAX_ANGLE, pan_angle))
            self.target_tilt = max(config.TILT_MIN_ANGLE, min(config.TILT_MAX_ANGLE, tilt_angle))
            
    def set_target_relative(self, delta_pan: float, delta_tilt: float):
        """Set target relative to current position"""
        with self.lock:
            self.set_target(self.target_pan + delta_pan, self.target_tilt + delta_tilt)
            
    def get_current_angles(self) -> Tuple[float, float]:
        """Get current servo angles"""
        with self.lock:
            return self.pan_angle, self.tilt_angle
            
    def get_target_angles(self) -> Tuple[float, float]:
        """Get target servo angles"""
        with self.lock:
            return self.target_pan, self.target_tilt
            
    def home(self):
        """Move servos to center position"""
        self.set_target(config.PAN_CENTER_ANGLE, config.TILT_CENTER_ANGLE)
        
        # If not using threading, move immediately
        if not config.THREADING_ENABLED:
            with self.lock:
                self.pan_angle = config.PAN_CENTER_ANGLE
                self.tilt_angle = config.TILT_CENTER_ANGLE
                self._move_servo_hardware(self.pan_angle, self.tilt_angle)
                
    def is_at_target(self, tolerance: float = 2.0) -> bool:
        """Check if servos are close to target position"""
        with self.lock:
            pan_diff = abs(self.target_pan - self.pan_angle)
            tilt_diff = abs(self.target_tilt - self.tilt_angle)
            return pan_diff < tolerance and tilt_diff < tolerance
            
    def calibrate_servo(self, servo_name: str) -> dict:
        """Interactive servo calibration"""
        print(f"\nCalibrating {servo_name} servo...")
        print("Use keyboard to adjust servo position:")
        print("  '+' or 'w' - increase angle")
        print("  '-' or 's' - decrease angle") 
        print("  'c' - center servo")
        print("  'q' - finish calibration")
        
        if servo_name.lower() == "pan":
            current_angle = config.PAN_CENTER_ANGLE
            min_limit = config.PAN_MIN_ANGLE
            max_limit = config.PAN_MAX_ANGLE
        else:
            current_angle = config.TILT_CENTER_ANGLE
            min_limit = config.TILT_MIN_ANGLE
            max_limit = config.TILT_MAX_ANGLE
            
        calibration_data = {
            'min_angle': current_angle,
            'max_angle': current_angle,
            'center_angle': current_angle
        }
        
        try:
            import getch  # You might need to install this or use alternative
        except ImportError:
            print("For interactive calibration, install getch: pip install getch")
            return calibration_data
            
        while True:
            print(f"\nCurrent {servo_name} angle: {current_angle:.1f}°")
            
            if servo_name.lower() == "pan":
                self.set_target(current_angle, config.TILT_CENTER_ANGLE)
            else:
                self.set_target(config.PAN_CENTER_ANGLE, current_angle)
                
            key = getch.getch().lower()
            
            if key in ['+', 'w']:
                current_angle = min(max_limit, current_angle + config.SERVO_CALIBRATION_STEP)
                calibration_data['max_angle'] = max(calibration_data['max_angle'], current_angle)
                
            elif key in ['-', 's']:
                current_angle = max(min_limit, current_angle - config.SERVO_CALIBRATION_STEP)
                calibration_data['min_angle'] = min(calibration_data['min_angle'], current_angle)
                
            elif key == 'c':
                current_angle = 0
                calibration_data['center_angle'] = current_angle
                
            elif key == 'q':
                break
                
            time.sleep(0.1)
            
        return calibration_data
        
    def save_calibration(self, filename: str = None):
        """Save servo calibration to file"""
        if filename is None:
            filename = config.CALIBRATION_SAVE_FILE
            
        calibration_data = {
            'pan': {
                'min_angle': config.PAN_MIN_ANGLE,
                'max_angle': config.PAN_MAX_ANGLE,
                'center_angle': config.PAN_CENTER_ANGLE
            },
            'tilt': {
                'min_angle': config.TILT_MIN_ANGLE,
                'max_angle': config.TILT_MAX_ANGLE,
                'center_angle': config.TILT_CENTER_ANGLE
            },
            'pwm_settings': {
                'min_pulse': config.SERVO_MIN_PULSE,
                'max_pulse': config.SERVO_MAX_PULSE,
                'center_pulse': config.SERVO_CENTER_PULSE
            }
        }
        
        try:
            with open(filename, 'w') as f:
                json.dump(calibration_data, f, indent=2)
            print(f"Calibration saved to {filename}")
        except Exception as e:
            print(f"Error saving calibration: {e}")
            
    def _load_calibration(self, filename: str = None):
        """Load servo calibration from file"""
        if filename is None:
            filename = config.CALIBRATION_SAVE_FILE
            
        if not os.path.exists(filename):
            return
            
        try:
            with open(filename, 'r') as f:
                calibration_data = json.load(f)
                
            print(f"Calibration loaded from {filename}")
            # Note: In a real implementation, you'd update the config values
            # This is just a placeholder
            
        except Exception as e:
            print(f"Error loading calibration: {e}")


# Convenience function for testing
def test_servo_controller():
    """Test the servo controller"""
    controller = ServoController()
    
    try:
        controller.start()
        print("Testing servo movement...")
        
        # Test sequence
        test_positions = [
            (30, 20),   # Right, up
            (-30, -20), # Left, down
            (0, 0),     # Center
            (45, 0),    # Far right
            (-45, 0),   # Far left
            (0, 30),    # Up
            (0, -30),   # Down
            (0, 0)      # Center
        ]
        
        for pan, tilt in test_positions:
            print(f"Moving to pan={pan}°, tilt={tilt}°")
            controller.set_target(pan, tilt)
            
            # Wait for movement to complete
            timeout = 3.0
            start_time = time.time()
            while not controller.is_at_target() and (time.time() - start_time) < timeout:
                time.sleep(0.1)
                
            current_pan, current_tilt = controller.get_current_angles()
            print(f"Current position: pan={current_pan:.1f}°, tilt={current_tilt:.1f}°")
            time.sleep(1)
            
    finally:
        controller.stop()


if __name__ == "__main__":
    test_servo_controller()