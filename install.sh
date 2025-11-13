#!/bin/bash
# RC Plane Tracker Installation Script
# Automated setup script for Raspberry Pi

set -e  # Exit on any error

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Configuration
PROJECT_NAME="RcFollower"
INSTALL_DIR="/home/pi/$PROJECT_NAME"
VENV_NAME="rc_tracker_env"
SERVICE_NAME="rc-tracker"

# Function to print colored output
print_status() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Function to check if running on Raspberry Pi
check_raspberry_pi() {
    if [[ -f /proc/device-tree/model ]] && grep -q "Raspberry Pi" /proc/device-tree/model; then
        return 0
    else
        return 1
    fi
}

# Function to detect OS and distribution
detect_os() {
    if [[ -f /etc/os-release ]]; then
        . /etc/os-release
        OS_NAME=$NAME
        OS_VERSION=$VERSION_ID
    elif [[ -f /etc/debian_version ]]; then
        OS_NAME="Debian"
        OS_VERSION=$(cat /etc/debian_version)
    else
        OS_NAME="Unknown"
        OS_VERSION="Unknown"
    fi
    
    print_status "Detected OS: $OS_NAME $OS_VERSION"
}

# Function to update system packages
update_system() {
    print_status "Updating system packages..."
    
    sudo apt update -y
    sudo apt upgrade -y
    
    print_success "System packages updated"
}

# Function to install system dependencies
install_system_dependencies() {
    print_status "Installing system dependencies..."
    
    # Essential packages
    local packages=(
        "python3"
        "python3-pip"
        "python3-venv"
        "python3-dev"
        "git"
        "cmake"
        "build-essential"
        "pkg-config"
        "libjpeg-dev"
        "libtiff5-dev"
        "libpng-dev"
        "libavcodec-dev"
        "libavformat-dev"
        "libswscale-dev"
        "libv4l-dev"
        "libxvidcore-dev"
        "libx264-dev"
        "libgtk-3-dev"
        "libcanberra-gtk-module"
        "libcanberra-gtk3-module"
        "libatlas-base-dev"
        "gfortran"
        "libhdf5-dev"
        "libhdf5-serial-dev"
        "libhdf5-103"
        "libqt5gui5"
        "libqt5webkit5"
        "libqt5test5"
        "python3-pyqt5"
    )
    
    # Raspberry Pi specific packages
    if check_raspberry_pi; then
        packages+=(
            "raspberrypi-kernel-headers"
            "i2c-tools"
            "python3-rpi.gpio"
            "python3-pigpio"
            "pigpio"
        )
    fi
    
    # Install packages
    for package in "${packages[@]}"; do
        if ! dpkg -l | grep -q "^ii  $package "; then
            print_status "Installing $package..."
            sudo apt install -y "$package"
        else
            print_status "$package is already installed"
        fi
    done
    
    print_success "System dependencies installed"
}

# Function to enable Raspberry Pi specific features
enable_pi_features() {
    if ! check_raspberry_pi; then
        print_warning "Not running on Raspberry Pi, skipping Pi-specific configuration"
        return
    fi
    
    print_status "Enabling Raspberry Pi features..."
    
    # Enable camera
    if ! grep -q "start_x=1" /boot/config.txt; then
        print_status "Enabling camera in /boot/config.txt"
        echo "start_x=1" | sudo tee -a /boot/config.txt
        echo "gpu_mem=128" | sudo tee -a /boot/config.txt
    fi
    
    # Enable I2C
    if ! grep -q "i2c-dev" /etc/modules; then
        print_status "Enabling I2C"
        echo "i2c-dev" | sudo tee -a /etc/modules
        sudo sed -i 's/#dtparam=i2c_arm=on/dtparam=i2c_arm=on/' /boot/config.txt
    fi
    
    # Enable SPI (if needed)
    sudo sed -i 's/#dtparam=spi=on/dtparam=spi=on/' /boot/config.txt
    
    # Add user to required groups
    sudo usermod -aG i2c,spi,gpio,video "$USER"
    
    # Start pigpio daemon
    sudo systemctl enable pigpiod
    sudo systemctl start pigpiod
    
    print_success "Raspberry Pi features enabled"
}

# Function to create project directory
create_project_directory() {
    print_status "Creating project directory..."
    
    if [[ -d "$INSTALL_DIR" ]]; then
        print_warning "Directory $INSTALL_DIR already exists"
        read -p "Do you want to remove it and continue? (y/N): " -n 1 -r
        echo
        if [[ $REPLY =~ ^[Yy]$ ]]; then
            rm -rf "$INSTALL_DIR"
        else
            print_error "Installation cancelled"
            exit 1
        fi
    fi
    
    mkdir -p "$INSTALL_DIR"
    cd "$INSTALL_DIR"
    
    print_success "Project directory created at $INSTALL_DIR"
}

# Function to setup Python virtual environment
setup_python_environment() {
    print_status "Setting up Python virtual environment..."
    
    cd "$INSTALL_DIR"
    
    # Create virtual environment
    python3 -m venv "$VENV_NAME"
    
    # Activate virtual environment
    source "$VENV_NAME/bin/activate"
    
    # Upgrade pip
    pip install --upgrade pip setuptools wheel
    
    print_success "Python virtual environment created"
}

# Function to install Python dependencies
install_python_dependencies() {
    print_status "Installing Python dependencies..."
    
    cd "$INSTALL_DIR"
    source "$VENV_NAME/bin/activate"
    
    # Install OpenCV (this can take a while on Pi)
    print_status "Installing OpenCV... This may take 10-30 minutes on Raspberry Pi"
    
    if check_raspberry_pi; then
        # For Raspberry Pi, use pre-compiled wheel if available
        pip install opencv-contrib-python==4.8.1.78
    else
        pip install opencv-python==4.8.1.78
    fi
    
    # Install other requirements
    if [[ -f "requirements.txt" ]]; then
        pip install -r requirements.txt
    else
        print_warning "requirements.txt not found, installing essential packages manually"
        pip install numpy scipy picamera RPi.GPIO adafruit-circuitpython-servokit
    fi
    
    print_success "Python dependencies installed"
}

# Function to copy project files
copy_project_files() {
    print_status "Copying project files..."
    
    # If running from the project directory, copy files
    local source_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
    
    if [[ "$source_dir" != "$INSTALL_DIR" ]]; then
        cp -r "$source_dir"/* "$INSTALL_DIR/"
    fi
    
    # Make scripts executable
    chmod +x "$INSTALL_DIR"/*.py
    chmod +x "$INSTALL_DIR"/*.sh
    
    print_success "Project files copied"
}

# Function to create systemd service
create_systemd_service() {
    print_status "Creating systemd service..."
    
    cat << EOF | sudo tee /etc/systemd/system/${SERVICE_NAME}.service
[Unit]
Description=RC Plane Tracker Service
After=network.target

[Service]
Type=simple
User=pi
Group=pi
WorkingDirectory=$INSTALL_DIR
Environment=PATH=$INSTALL_DIR/$VENV_NAME/bin
ExecStart=$INSTALL_DIR/$VENV_NAME/bin/python $INSTALL_DIR/main.py --no-display
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
EOF

    # Reload systemd and enable service
    sudo systemctl daemon-reload
    sudo systemctl enable ${SERVICE_NAME}.service
    
    print_success "Systemd service created"
}

# Function to create desktop shortcut
create_desktop_shortcut() {
    print_status "Creating desktop shortcut..."
    
    local desktop_dir="/home/pi/Desktop"
    
    if [[ -d "$desktop_dir" ]]; then
        cat << EOF > "$desktop_dir/RC Plane Tracker.desktop"
[Desktop Entry]
Version=1.0
Type=Application
Name=RC Plane Tracker
Comment=RC Plane Tracking System
Exec=$INSTALL_DIR/$VENV_NAME/bin/python $INSTALL_DIR/main.py
Icon=camera
Terminal=true
Categories=Application;Development;
EOF
        
        chmod +x "$desktop_dir/RC Plane Tracker.desktop"
        print_success "Desktop shortcut created"
    else
        print_warning "Desktop directory not found, skipping shortcut creation"
    fi
}

# Function to setup log rotation
setup_log_rotation() {
    print_status "Setting up log rotation..."
    
    cat << EOF | sudo tee /etc/logrotate.d/rc-tracker
/var/log/rc_tracker.log {
    daily
    rotate 7
    compress
    delaycompress
    missingok
    notifempty
    create 644 pi pi
}
EOF
    
    print_success "Log rotation configured"
}

# Function to run tests
run_tests() {
    print_status "Running system tests..."
    
    cd "$INSTALL_DIR"
    source "$VENV_NAME/bin/activate"
    
    # Test Python imports
    print_status "Testing Python imports..."
    python3 -c "import cv2; print('OpenCV version:', cv2.__version__)"
    python3 -c "import numpy; print('NumPy version:', numpy.__version__)"
    
    if check_raspberry_pi; then
        python3 -c "import RPi.GPIO; print('RPi.GPIO imported successfully')" || print_warning "RPi.GPIO test failed"
        
        # Test I2C
        if command -v i2cdetect >/dev/null; then
            print_status "Testing I2C bus..."
            i2cdetect -y 1 || print_warning "I2C test failed"
        fi
        
        # Test camera (if connected)
        if [[ -e /dev/video0 ]] || vcgencmd get_camera 2>/dev/null | grep -q "supported=1"; then
            print_status "Camera detected"
        else
            print_warning "No camera detected"
        fi
    fi
    
    print_success "System tests completed"
}

# Function to display final instructions
show_final_instructions() {
    print_success "Installation completed successfully!"
    echo
    echo "=================================="
    echo "RC PLANE TRACKER INSTALLATION"
    echo "=================================="
    echo
    echo "Installation directory: $INSTALL_DIR"
    echo "Virtual environment: $INSTALL_DIR/$VENV_NAME"
    echo
    echo "To start the tracker manually:"
    echo "  cd $INSTALL_DIR"
    echo "  source $VENV_NAME/bin/activate"
    echo "  python main.py"
    echo
    echo "To start as a service:"
    echo "  sudo systemctl start $SERVICE_NAME"
    echo "  sudo systemctl status $SERVICE_NAME"
    echo
    echo "Configuration file: $INSTALL_DIR/config.py"
    echo "Hardware setup guide: $INSTALL_DIR/hardware_setup.md"
    echo
    echo "Useful commands:"
    echo "  python main.py --calibrate     # Calibrate servos"
    echo "  python main.py --test-detection # Test object detection"
    echo "  python main.py --help          # Show all options"
    echo
    
    if check_raspberry_pi; then
        echo "IMPORTANT: Reboot required to enable camera and I2C!"
        echo "Run: sudo reboot"
    fi
    
    echo
    print_success "Setup complete! Check hardware_setup.md for wiring instructions."
}

# Main installation function
main() {
    echo "=================================="
    echo "RC PLANE TRACKER INSTALLER"
    echo "=================================="
    echo
    
    # Check if running as root
    if [[ $EUID -eq 0 ]]; then
        print_error "This script should not be run as root (don't use sudo)"
        exit 1
    fi
    
    # Detect system
    detect_os
    
    # Confirm installation
    echo "This will install the RC Plane Tracker system."
    echo "Installation directory: $INSTALL_DIR"
    read -p "Do you want to continue? (y/N): " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        print_error "Installation cancelled"
        exit 1
    fi
    
    # Run installation steps
    update_system
    install_system_dependencies
    enable_pi_features
    create_project_directory
    copy_project_files
    setup_python_environment
    install_python_dependencies
    create_systemd_service
    create_desktop_shortcut
    setup_log_rotation
    run_tests
    show_final_instructions
}

# Handle command line arguments
case "${1:-}" in
    --help|-h)
        echo "RC Plane Tracker Installation Script"
        echo
        echo "Usage: $0 [OPTIONS]"
        echo
        echo "Options:"
        echo "  --help, -h     Show this help message"
        echo "  --test         Run installation tests only"
        echo "  --uninstall    Uninstall the system"
        echo
        exit 0
        ;;
    --test)
        cd "$INSTALL_DIR" 2>/dev/null || {
            print_error "Project not installed. Run installer first."
            exit 1
        }
        run_tests
        exit 0
        ;;
    --uninstall)
        print_status "Uninstalling RC Plane Tracker..."
        
        # Stop and disable service
        sudo systemctl stop $SERVICE_NAME 2>/dev/null || true
        sudo systemctl disable $SERVICE_NAME 2>/dev/null || true
        sudo rm -f /etc/systemd/system/${SERVICE_NAME}.service
        sudo systemctl daemon-reload
        
        # Remove project directory
        rm -rf "$INSTALL_DIR"
        
        # Remove desktop shortcut
        rm -f "/home/pi/Desktop/RC Plane Tracker.desktop"
        
        # Remove log rotation
        sudo rm -f /etc/logrotate.d/rc-tracker
        
        print_success "Uninstallation complete"
        exit 0
        ;;
    *)
        main
        ;;
esac