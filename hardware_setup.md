# Hardware Setup Guide

This guide provides detailed instructions for setting up the hardware components of the RC Plane Tracker.

## Component Overview

### Required Hardware
1. **Raspberry Pi 4B** (or 3B+)
2. **Camera Module** (Pi Camera v2 or USB camera)
3. **Servo Motors** (2x SG90 or MG90S)
4. **Servo Driver** (PCA9685 or direct GPIO)
5. **Power Supply** (5V 3A minimum)
6. **MicroSD Card** (32GB Class 10)
7. **Jumper Wires** (Male-to-Female, Male-to-Male)

### Optional Hardware
- Servo mounting bracket/gimbal
- External battery pack
- Heat sinks for Raspberry Pi
- Case for Raspberry Pi

## Wiring Diagrams

### Option 1: Using PCA9685 Servo Driver (Recommended)

```
Raspberry Pi 4B GPIO Pinout:
┌─────────────────────┬─────────────────────┐
│ 3V3  (1) ● ● (2)  5V│  5V   ● ● (4)  5V   │
│ GPIO2(3) ● ● (4)  5V│  GND  ● ● (6)  GND  │
│ GPIO3(5) ● ● (6) GND│ GPIO14● ●(8)GPIO15  │
│ GND  (7) ● ● (8)GPIO│ GND   ● ●(10)GPIO16 │
│GPIO10(9) ● ●(10)GPIO│GPIO17 ●●(12)GPIO18  │
│GPIO11   ● ●(12)GPIO │GPIO27 ●●(14) GND    │
│ 3V3     ● ●(14) GND │GPIO22 ●●(16)GPIO23  │
│GPIO17   ● ●(16)GPIO │ 3V3   ●●(18)GPIO24  │
│GPIO10   ● ●(18)GPIO │GPIO10 ●●(20) GND    │
│ GPIO9   ● ●(20) GND │GPIO11 ●●(22)GPIO25  │
│GPIO11   ● ●(22)GPIO │ GPIO8 ●●(24) GPIO7  │
│ GND     ● ●(24) GPIO│ GND   ●●(26) GPIO1  │
│ GPIO0   ● ●(26) GPIO│ GPIO5 ●●(28) GPIO6  │
│ GPIO5   ● ●(28) GPIO│ GPIO13●●(30) GND    │
│ GPIO6   ● ●(30) GND │ GPIO19●●(32)GPIO12  │
│GPIO13   ● ●(32)GPIO │ GND   ●●(34) GND    │
│GPIO19   ● ●(34) GND │GPIO16 ●●(36)GPIO20  │
│GPIO26   ● ●(36)GPIO │GPIO21 ●●(38)GPIO26  │
│ GND     ● ●(38)GPIO │       ●●(40)GPIO21  │
│GPIO21   ● ●(40)GPIO │                     │
└─────────────────────┴─────────────────────┘

PCA9685 to Raspberry Pi:
┌─────────────┬─────────────────┐
│ PCA9685 Pin │ Raspberry Pi    │
├─────────────┼─────────────────┤
│ VCC         │ 3.3V (Pin 1)    │
│ GND         │ GND (Pin 6)     │
│ SDA         │ GPIO2 (Pin 3)   │
│ SCL         │ GPIO3 (Pin 5)   │
└─────────────┴─────────────────┘

Servos to PCA9685:
┌─────────────┬─────────────────┐
│ Servo       │ PCA9685 Channel │
├─────────────┼─────────────────┤
│ Pan Servo   │ Channel 0       │
│ Tilt Servo  │ Channel 1       │
└─────────────┴─────────────────┘

Power Distribution:
- PCA9685 V+ to external 5V supply
- Servo red wires to PCA9685 V+
- All grounds connected together
```

### Option 2: Direct GPIO Control

```
Pan Servo (SG90):
┌─────────────┬─────────────────┐
│ Servo Wire  │ Raspberry Pi    │
├─────────────┼─────────────────┤
│ Red (VCC)   │ 5V (Pin 2)      │
│ Brown (GND) │ GND (Pin 6)     │
│ Orange (PWM)│ GPIO18 (Pin 12) │
└─────────────┴─────────────────┘

Tilt Servo (SG90):
┌─────────────┬─────────────────┐
│ Servo Wire  │ Raspberry Pi    │
├─────────────┼─────────────────┤
│ Red (VCC)   │ 5V (Pin 4)      │
│ Brown (GND) │ GND (Pin 14)    │
│ Orange (PWM)│ GPIO19 (Pin 35) │
└─────────────┴─────────────────┘
```

## Camera Setup

### Pi Camera Module v2
```
Camera to Raspberry Pi:
1. Connect camera ribbon cable to CSI port
2. Ensure silver contacts face away from ethernet port
3. Enable camera in raspi-config:
   sudo raspi-config -> Interface Options -> Camera -> Enable
```

### USB Camera
```
USB Camera to Raspberry Pi:
1. Connect USB camera to any USB port
2. Verify detection: lsusb
3. Test capture: fswebcam test.jpg
```

## Mechanical Assembly

### Servo Mounting

```
Recommended Gimbal Configuration:
         [Camera]
             |
    ┌────────┴────────┐
    │   Tilt Servo    │ (Vertical movement)
    │                 │
    └────────┬────────┘
             │
    ┌────────┴────────┐
    │   Pan Servo     │ (Horizontal movement)
    │                 │
    └────────┬────────┘
             │
        [Base Mount]
```

### Mounting Steps

1. **Base Mount**: Secure pan servo to stable base or tripod
2. **Pan Assembly**: Attach servo horn to pan servo
3. **Tilt Mount**: Mount tilt servo to pan servo horn
4. **Camera Mount**: Attach camera to tilt servo horn
5. **Cable Management**: Secure all cables to prevent interference

## Power Requirements

### Power Specifications
```
Component Power Consumption:
┌──────────────────┬─────────┬──────────┐
│ Component        │ Voltage │ Current  │
├──────────────────┼─────────┼──────────┤
│ Raspberry Pi 4B  │ 5V      │ 1.2A     │
│ Pi Camera v2     │ 5V      │ 0.25A    │
│ SG90 Servo (x2)  │ 5V      │ 0.5A ea  │
│ PCA9685 Driver   │ 5V      │ 0.05A    │
├──────────────────┼─────────┼──────────┤
│ Total            │ 5V      │ 2.5A     │
└──────────────────┴─────────┴──────────┘
```

### Power Supply Options

1. **Wall Adapter**: 5V 3A USB-C (recommended for stationary use)
2. **Power Bank**: 20,000mAh with 5V 3A output (portable use)
3. **LiPo Battery**: 7.4V with 5V regulator (advanced users)

## Safety Considerations

### Electrical Safety
- Always power off before making connections
- Double-check polarity on all connections
- Use proper gauge wires for current requirements
- Implement fuses for over-current protection

### Mechanical Safety
- Secure all moving parts
- Limit servo travel to prevent damage
- Use proper mounting hardware
- Consider emergency stop functionality

## Testing Procedures

### Initial Power-On Test
```bash
# 1. Power on Raspberry Pi only (no servos)
# 2. Verify SSH/VNC connection
# 3. Check camera detection
vcgencmd get_camera

# 4. Test I2C communication (if using PCA9685)
sudo i2cdetect -y 1

# 5. Connect servos and test movement
python3 test_servos.py
```

### Calibration Steps
```bash
# 1. Find servo limits
python3 calibrate_servos.py

# 2. Set center positions
python3 set_servo_center.py

# 3. Test full range of movement
python3 test_servo_range.py
```

## Troubleshooting

### Common Wiring Issues

| Problem | Symptom | Solution |
|---------|---------|----------|
| No servo movement | Servos don't respond | Check power and PWM connections |
| Erratic movement | Jittery servo motion | Improve power supply stability |
| Camera not detected | No video feed | Verify camera enable and connections |
| I2C errors | PCA9685 not found | Check SDA/SCL wiring and pull-ups |

### Debugging Commands
```bash
# Check GPIO states
gpio readall

# Monitor I2C bus
sudo i2cdetect -y 1

# Test PWM output
python3 -c "import RPi.GPIO as GPIO; GPIO.setmode(GPIO.BCM); GPIO.setup(18, GPIO.OUT); pwm = GPIO.PWM(18, 50); pwm.start(7.5); input('Press Enter'); pwm.stop(); GPIO.cleanup()"

# Camera test
raspistill -o test.jpg
```

## Advanced Configuration

### Servo Specifications

```
SG90 Servo Specifications:
- Operating Voltage: 4.8V - 6V
- Operating Speed: 0.1s/60° at 4.8V
- Torque: 1.8kg/cm at 4.8V
- Dead Band: 10μs
- Control Signal: PWM (50Hz)
- Pulse Width: 1ms - 2ms
```

### PWM Signal Details

```
PWM Control for SG90:
Position    Pulse Width
-90°        1.0ms
  0°        1.5ms
+90°        2.0ms

Frequency: 50Hz (20ms period)
```

This completes the hardware setup guide. Ensure all connections are secure before proceeding to software installation.