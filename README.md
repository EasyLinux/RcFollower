# RC Plane Tracker

An autonomous RC plane tracking system using Raspberry Pi with dual-servo head tracking and video recording capabilities.

## Overview

This project creates an intelligent tracking system that can automatically follow and record RC planes using computer vision. The system uses two servos for pan and tilt movement, providing a full range of motion to keep the aircraft in frame.

## Features

- **Autonomous Tracking**: Automatically detects and follows RC planes using OpenCV
- **Dual-Servo Control**: Pan and tilt servos for 360° horizontal and 180° vertical movement
- **Video Recording**: High-quality video recording of tracked aircraft
- **Real-time Processing**: Low-latency tracking for fast-moving objects
- **Configurable Detection**: Adjustable sensitivity and detection parameters
- **Smooth Movement**: PID-controlled servo movements for stable tracking

## Hardware Requirements

### Core Components
- Raspberry Pi 4B (recommended) or 3B+
- Raspberry Pi Camera Module v2 or USB camera
- 2x SG90 or MG90S servo motors (pan and tilt)
- Servo driver board (PCA9685) or direct GPIO control
- MicroSD card (32GB+ recommended)
- Power supply (5V 3A for Pi + servos)

### Optional Components
- Servo mounting bracket/gimbal
- Tripod or mounting base
- External battery pack for portable operation
- Heat sinks for Raspberry Pi

## Software Requirements

- Python 3.7+
- OpenCV 4.0+
- NumPy
- RPi.GPIO or pigpio
- picamera (for Pi Camera) or cv2 (for USB cameras)
- adafruit-circuitpython-servokit (for PCA9685)

## Quick Start

### 1. Hardware Setup
```bash
# See hardware_setup.md for detailed wiring instructions
```

### 2. Software Installation
```bash
# Clone or download this repository
git clone <repository-url>
cd RcFollower

# Run the installation script
chmod +x install.sh
./install.sh

# Or install manually
pip3 install -r requirements.txt
```

### 3. Configuration
```bash
# Edit configuration file
nano config.py

# Calibrate servos
python3 calibrate_servos.py
```

### 4. Run the Tracker
```bash
# Start tracking
python3 main.py

# With custom settings
python3 main.py --sensitivity 0.8 --record-video
```

## Usage

### Basic Operation
1. Power on the Raspberry Pi and ensure camera is connected
2. Run `python3 main.py`
3. The system will automatically detect and track RC planes in view
4. Press 'q' to quit, 's' to save current frame, 'r' to toggle recording

### Configuration Options
- **Sensitivity**: Adjust detection sensitivity (0.1-1.0)
- **Servo Speed**: Control movement speed (1-10)
- **Video Quality**: Set recording resolution and framerate
- **Detection Area**: Define active tracking zone

### Calibration
- Run `python3 calibrate_servos.py` to set servo limits
- Use `python3 test_detection.py` to verify object detection
- Adjust parameters in `config.py` for optimal performance

## Project Structure

```
RcFollower/
├── README.md                 # This file
├── hardware_setup.md         # Hardware wiring guide
├── requirements.txt          # Python dependencies
├── install.sh               # Installation script
├── main.py                  # Main tracking application
├── servo_controller.py      # Servo control module
├── object_detector.py       # Object detection module
├── camera_controller.py     # Camera control module
├── config.py               # Configuration settings
├── calibrate_servos.py     # Servo calibration utility
├── test_detection.py       # Detection testing utility
└── utils/                  # Helper utilities
    ├── pid_controller.py   # PID control for smooth movement
    └── logger.py          # Logging utilities
```

## Troubleshooting

### Common Issues

1. **No video feed**: Check camera connection and permissions
2. **Servos not moving**: Verify power supply and wiring
3. **Poor detection**: Adjust lighting conditions and sensitivity
4. **Jerky movement**: Tune PID parameters in config.py

### Debug Mode
```bash
python3 main.py --debug
```

### Logs
Check `/var/log/rc_tracker.log` for detailed operation logs.

## Contributing

1. Fork the repository
2. Create a feature branch
3. Commit your changes
4. Push to the branch
5. Create a Pull Request

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Acknowledgments

- OpenCV community for computer vision libraries
- Raspberry Pi Foundation for the hardware platform
- RC community for inspiration and testing

## Support

For issues and questions:
- Check the troubleshooting section
- Review hardware_setup.md for wiring help
- Open an issue on GitHub