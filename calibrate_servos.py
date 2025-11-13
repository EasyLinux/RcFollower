#!/usr/bin/env python3
"""
Servo Calibration Utility
Interactive tool to calibrate servo positions and limits
"""

import sys
import time
import json
import os
from typing import Dict, Any

# Add parent directory to path to import our modules
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import config
from servo_controller import ServoController


def get_user_input(prompt: str, input_type: type = str, default: Any = None):
    """Get user input with type validation"""
    while True:
        try:
            if default is not None:
                user_input = input(f"{prompt} [{default}]: ").strip()
                if not user_input:
                    return default
            else:
                user_input = input(f"{prompt}: ").strip()
                
            if input_type == bool:
                if user_input.lower() in ['y', 'yes', 'true', '1']:
                    return True
                elif user_input.lower() in ['n', 'no', 'false', '0']:
                    return False
                else:
                    print("Please enter y/n or yes/no")
                    continue
                    
            return input_type(user_input)
            
        except ValueError:
            print(f"Please enter a valid {input_type.__name__}")
            continue
        except KeyboardInterrupt:
            print("\nCalibration cancelled")
            sys.exit(0)


def print_instructions():
    """Print calibration instructions"""
    print("\n" + "="*60)
    print("SERVO CALIBRATION UTILITY")
    print("="*60)
    print("\nThis utility will help you calibrate your servo motors.")
    print("\nDuring calibration, you can use these controls:")
    print("  'w' or '+' - Move servo in positive direction")
    print("  's' or '-' - Move servo in negative direction")
    print("  'a'       - Decrease step size")
    print("  'd'       - Increase step size")
    print("  'c'       - Center servo (0 degrees)")
    print("  'h'       - Go to home position")
    print("  'r'       - Record current position")
    print("  'q'       - Finish calibrating this servo")
    print("  'x'       - Emergency stop and exit")
    print("\nMake sure your servo is properly connected before starting!")
    print("="*60)


def calibrate_servo_interactive(controller: ServoController, servo_name: str) -> Dict[str, float]:
    """
    Interactive servo calibration
    
    Args:
        controller: ServoController instance
        servo_name: Name of servo ('pan' or 'tilt')
        
    Returns:
        Dictionary with calibration data
    """
    print(f"\n--- CALIBRATING {servo_name.upper()} SERVO ---")
    
    # Get initial parameters
    if servo_name.lower() == 'pan':
        current_angle = config.PAN_CENTER_ANGLE
        min_limit = config.PAN_MIN_ANGLE
        max_limit = config.PAN_MAX_ANGLE
    else:
        current_angle = config.TILT_CENTER_ANGLE
        min_limit = config.TILT_MIN_ANGLE
        max_limit = config.TILT_MAX_ANGLE
    
    # Calibration data
    cal_data = {
        'center_angle': current_angle,
        'min_angle': min_limit,
        'max_angle': max_limit,
        'positions': {}  # Store recorded positions
    }
    
    step_size = 5.0  # Initial step size
    
    print(f"\nStarting position: {current_angle}°")
    print(f"Current limits: {min_limit}° to {max_limit}°")
    print("\nUse controls to move servo and find limits...")
    
    # Move to starting position
    if servo_name.lower() == 'pan':
        controller.set_target(current_angle, config.TILT_CENTER_ANGLE)
    else:
        controller.set_target(config.PAN_CENTER_ANGLE, current_angle)
    
    time.sleep(1)  # Allow movement
    
    try:
        import getch
        get_char = getch.getch
    except ImportError:
        print("\nWarning: 'getch' module not available.")
        print("Install with: pip install getch")
        print("Using input() instead (press Enter after each command)\n")
        
        def get_char():
            return input("Command: ").strip().lower()
    
    while True:
        print(f"\nCurrent {servo_name} angle: {current_angle:.1f}° (step: {step_size:.1f}°)")
        
        try:
            key = get_char().lower()
        except KeyboardInterrupt:
            print("\nCalibration cancelled")
            break
            
        if key in ['x', 'exit']:
            print("Emergency stop!")
            break
            
        elif key in ['q', 'quit']:
            print(f"Finished calibrating {servo_name}")
            break
            
        elif key in ['w', '+']:
            current_angle = min(180, current_angle + step_size)
            cal_data['max_angle'] = max(cal_data['max_angle'], current_angle)
            
        elif key in ['s', '-']:
            current_angle = max(-180, current_angle - step_size)
            cal_data['min_angle'] = min(cal_data['min_angle'], current_angle)
            
        elif key == 'a':
            step_size = max(0.5, step_size - 0.5)
            print(f"Step size: {step_size:.1f}°")
            continue
            
        elif key == 'd':
            step_size = min(20.0, step_size + 0.5)
            print(f"Step size: {step_size:.1f}°")
            continue
            
        elif key == 'c':
            current_angle = 0
            cal_data['center_angle'] = current_angle
            print("Servo centered")
            
        elif key == 'h':
            if servo_name.lower() == 'pan':
                current_angle = config.PAN_CENTER_ANGLE
            else:
                current_angle = config.TILT_CENTER_ANGLE
            print("Servo at home position")
            
        elif key == 'r':
            position_name = input("Position name: ").strip()
            if position_name:
                cal_data['positions'][position_name] = current_angle
                print(f"Recorded position '{position_name}': {current_angle:.1f}°")
            continue
            
        elif key in ['?', 'help']:
            print("\nCommands:")
            print("  w/+ : Move positive  s/- : Move negative")
            print("  a   : Smaller steps  d   : Larger steps")
            print("  c   : Center         h   : Home")
            print("  r   : Record pos     q   : Quit")
            continue
            
        else:
            print(f"Unknown command: '{key}'. Type '?' for help.")
            continue
        
        # Move servo to new position
        if servo_name.lower() == 'pan':
            controller.set_target(current_angle, config.TILT_CENTER_ANGLE)
        else:
            controller.set_target(config.PAN_CENTER_ANGLE, current_angle)
            
        time.sleep(0.1)  # Small delay for servo movement
    
    return cal_data


def test_servo_range(controller: ServoController, servo_name: str, cal_data: Dict[str, float]):
    """Test the full range of servo movement"""
    print(f"\n--- TESTING {servo_name.upper()} SERVO RANGE ---")
    
    min_angle = cal_data['min_angle']
    max_angle = cal_data['max_angle'] 
    center_angle = cal_data['center_angle']
    
    print(f"Testing range: {min_angle:.1f}° to {max_angle:.1f}°")
    
    test_positions = [
        ("Center", center_angle),
        ("Minimum", min_angle),
        ("Maximum", max_angle),
        ("Center", center_angle)
    ]
    
    for name, angle in test_positions:
        print(f"Moving to {name} position: {angle:.1f}°")
        
        if servo_name.lower() == 'pan':
            controller.set_target(angle, config.TILT_CENTER_ANGLE)
        else:
            controller.set_target(config.PAN_CENTER_ANGLE, angle)
            
        time.sleep(2)  # Allow movement and observation
    
    print("Range test completed")


def save_calibration_data(pan_data: Dict[str, float], tilt_data: Dict[str, float]):
    """Save calibration data to file"""
    calibration = {
        'timestamp': time.strftime('%Y-%m-%d %H:%M:%S'),
        'pan': pan_data,
        'tilt': tilt_data,
        'notes': "Generated by servo calibration utility"
    }
    
    filename = config.CALIBRATION_SAVE_FILE
    
    try:
        with open(filename, 'w') as f:
            json.dump(calibration, f, indent=2)
        
        print(f"\nCalibration saved to: {filename}")
        
        # Also save a backup with timestamp
        backup_filename = f"calibration_backup_{int(time.time())}.json"
        with open(backup_filename, 'w') as f:
            json.dump(calibration, f, indent=2)
            
        print(f"Backup saved to: {backup_filename}")
        
    except Exception as e:
        print(f"Error saving calibration: {e}")


def load_existing_calibration() -> Dict[str, Any]:
    """Load existing calibration if available"""
    filename = config.CALIBRATION_SAVE_FILE
    
    if not os.path.exists(filename):
        return {}
        
    try:
        with open(filename, 'r') as f:
            return json.load(f)
    except Exception as e:
        print(f"Error loading existing calibration: {e}")
        return {}


def main():
    """Main calibration routine"""
    print_instructions()
    
    # Load existing calibration
    existing_cal = load_existing_calibration()
    if existing_cal:
        print(f"\nFound existing calibration from {existing_cal.get('timestamp', 'unknown')}")
        overwrite = get_user_input("Overwrite existing calibration?", bool, False)
        if not overwrite:
            print("Calibration cancelled")
            return
    
    # Initialize servo controller
    print("\nInitializing servo controller...")
    controller = ServoController()
    
    try:
        controller.start()
        print("Servo controller started successfully")
        
        # Move to home position
        print("Moving to home position...")
        controller.home()
        time.sleep(2)
        
        # Calibrate servos
        calibrate_pan = get_user_input("Calibrate PAN servo?", bool, True)
        pan_data = {}
        
        if calibrate_pan:
            pan_data = calibrate_servo_interactive(controller, 'pan')
            
            if get_user_input("Test PAN servo range?", bool, True):
                test_servo_range(controller, 'pan', pan_data)
        
        calibrate_tilt = get_user_input("Calibrate TILT servo?", bool, True)
        tilt_data = {}
        
        if calibrate_tilt:
            tilt_data = calibrate_servo_interactive(controller, 'tilt')
            
            if get_user_input("Test TILT servo range?", bool, True):
                test_servo_range(controller, 'tilt', tilt_data)
        
        # Save calibration
        if pan_data or tilt_data:
            # Use existing data for servos not calibrated
            if not pan_data and existing_cal.get('pan'):
                pan_data = existing_cal['pan']
            if not tilt_data and existing_cal.get('tilt'):
                tilt_data = existing_cal['tilt']
                
            save_calibration_data(pan_data, tilt_data)
            
            print("\n" + "="*60)
            print("CALIBRATION COMPLETE!")
            print("="*60)
            print("\nCalibration Summary:")
            
            if pan_data:
                print(f"PAN Servo:")
                print(f"  Range: {pan_data['min_angle']:.1f}° to {pan_data['max_angle']:.1f}°")
                print(f"  Center: {pan_data['center_angle']:.1f}°")
                
            if tilt_data:
                print(f"TILT Servo:")
                print(f"  Range: {tilt_data['min_angle']:.1f}° to {tilt_data['max_angle']:.1f}°")
                print(f"  Center: {tilt_data['center_angle']:.1f}°")
                
            print(f"\nUpdate your config.py file with these values!")
            print("="*60)
        
    except KeyboardInterrupt:
        print("\nCalibration interrupted")
        
    except Exception as e:
        print(f"Error during calibration: {e}")
        
    finally:
        print("\nStopping servo controller...")
        controller.stop()
        print("Calibration utility finished")


if __name__ == "__main__":
    main()