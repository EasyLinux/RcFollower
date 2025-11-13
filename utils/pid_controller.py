"""
PID Controller implementation for smooth servo movement
"""

import time
from typing import Tuple


class PIDController:
    """
    PID (Proportional-Integral-Derivative) Controller
    
    This controller provides smooth and stable servo movement by calculating
    an output based on the error between desired and actual position.
    """
    
    def __init__(self, kp: float, ki: float, kd: float, 
                 output_min: float = None, output_max: float = None):
        """
        Initialize PID controller
        
        Args:
            kp: Proportional gain
            ki: Integral gain  
            kd: Derivative gain
            output_min: Minimum output value (optional)
            output_max: Maximum output value (optional)
        """
        self.kp = kp
        self.ki = ki
        self.kd = kd
        
        self.output_min = output_min
        self.output_max = output_max
        
        # Internal state
        self.previous_error = 0.0
        self.integral = 0.0
        self.last_time = time.time()
        
        # Statistics
        self.iterations = 0
        
    def compute(self, setpoint: float, current_value: float) -> float:
        """
        Compute PID output
        
        Args:
            setpoint: Desired value
            current_value: Current actual value
            
        Returns:
            PID output value
        """
        current_time = time.time()
        dt = current_time - self.last_time
        
        # Prevent division by zero
        if dt <= 0:
            dt = 0.001
            
        # Calculate error
        error = setpoint - current_value
        
        # Proportional term
        proportional = self.kp * error
        
        # Integral term (with windup protection)
        self.integral += error * dt
        
        # Prevent integral windup
        if self.output_max is not None and self.output_min is not None:
            max_integral = (self.output_max - proportional) / self.ki if self.ki != 0 else float('inf')
            min_integral = (self.output_min - proportional) / self.ki if self.ki != 0 else float('-inf')
            self.integral = max(min_integral, min(max_integral, self.integral))
            
        integral = self.ki * self.integral
        
        # Derivative term
        derivative = self.kd * (error - self.previous_error) / dt
        
        # Calculate total output
        output = proportional + integral + derivative
        
        # Apply output limits
        if self.output_max is not None:
            output = min(self.output_max, output)
        if self.output_min is not None:
            output = max(self.output_min, output)
            
        # Update state for next iteration
        self.previous_error = error
        self.last_time = current_time
        self.iterations += 1
        
        return output
        
    def reset(self):
        """Reset controller state"""
        self.previous_error = 0.0
        self.integral = 0.0
        self.last_time = time.time()
        self.iterations = 0
        
    def set_gains(self, kp: float = None, ki: float = None, kd: float = None):
        """Update PID gains"""
        if kp is not None:
            self.kp = kp
        if ki is not None:
            self.ki = ki
        if kd is not None:
            self.kd = kd
            
    def set_output_limits(self, output_min: float, output_max: float):
        """Set output limits"""
        self.output_min = output_min
        self.output_max = output_max
        
    def get_components(self, setpoint: float, current_value: float) -> Tuple[float, float, float]:
        """
        Get individual P, I, D components (for debugging)
        
        Returns:
            Tuple of (proportional, integral, derivative) components
        """
        current_time = time.time()
        dt = current_time - self.last_time
        
        if dt <= 0:
            dt = 0.001
            
        error = setpoint - current_value
        
        proportional = self.kp * error
        integral = self.ki * self.integral
        derivative = self.kd * (error - self.previous_error) / dt
        
        return proportional, integral, derivative
        
    def __str__(self) -> str:
        """String representation"""
        return f"PID(kp={self.kp}, ki={self.ki}, kd={self.kd})"