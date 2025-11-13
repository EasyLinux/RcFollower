"""
Logging utilities for RC Plane Tracker
"""

import logging
import logging.handlers
import os
from datetime import datetime
from typing import Optional


class ColoredFormatter(logging.Formatter):
    """Colored console formatter"""
    
    # ANSI color codes
    COLORS = {
        'DEBUG': '\033[36m',    # Cyan
        'INFO': '\033[32m',     # Green
        'WARNING': '\033[33m',  # Yellow
        'ERROR': '\033[31m',    # Red
        'CRITICAL': '\033[35m', # Magenta
    }
    RESET = '\033[0m'
    
    def format(self, record):
        # Add color to levelname
        levelname = record.levelname
        if levelname in self.COLORS:
            record.levelname = f"{self.COLORS[levelname]}{levelname}{self.RESET}"
        
        return super().format(record)


def setup_logger(name: str, 
                log_level: str = 'INFO',
                log_file: Optional[str] = None,
                console_output: bool = True,
                max_file_size: int = 10 * 1024 * 1024,  # 10MB
                backup_count: int = 5) -> logging.Logger:
    """
    Setup logger with console and optional file output
    
    Args:
        name: Logger name
        log_level: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        log_file: Path to log file (optional)
        console_output: Enable console output
        max_file_size: Maximum log file size in bytes
        backup_count: Number of backup files to keep
        
    Returns:
        Configured logger instance
    """
    
    # Create logger
    logger = logging.getLogger(name)
    logger.setLevel(getattr(logging, log_level.upper()))
    
    # Remove existing handlers
    logger.handlers = []
    
    # Create formatter
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    
    # Console handler
    if console_output:
        console_handler = logging.StreamHandler()
        console_formatter = ColoredFormatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            datefmt='%H:%M:%S'
        )
        console_handler.setFormatter(console_formatter)
        logger.addHandler(console_handler)
    
    # File handler with rotation
    if log_file:
        try:
            # Create log directory if it doesn't exist
            log_dir = os.path.dirname(log_file)
            if log_dir:
                os.makedirs(log_dir, exist_ok=True)
            
            # Rotating file handler
            file_handler = logging.handlers.RotatingFileHandler(
                log_file, 
                maxBytes=max_file_size, 
                backupCount=backup_count
            )
            file_handler.setFormatter(formatter)
            logger.addHandler(file_handler)
            
        except Exception as e:
            logger.warning(f"Could not setup file logging: {e}")
    
    return logger


def log_system_info(logger: logging.Logger):
    """Log system information"""
    import platform
    import sys
    
    logger.info("="*50)
    logger.info("RC Plane Tracker System Information")
    logger.info("="*50)
    logger.info(f"Platform: {platform.platform()}")
    logger.info(f"Python: {sys.version}")
    logger.info(f"Architecture: {platform.architecture()}")
    logger.info(f"Processor: {platform.processor()}")
    
    try:
        import cv2
        logger.info(f"OpenCV: {cv2.__version__}")
    except ImportError:
        logger.warning("OpenCV not available")
        
    try:
        import numpy
        logger.info(f"NumPy: {numpy.__version__}")
    except ImportError:
        logger.warning("NumPy not available")
        
    logger.info("="*50)


def create_session_logger(base_name: str = "rc_tracker") -> logging.Logger:
    """
    Create a session-specific logger with timestamped filename
    
    Args:
        base_name: Base name for the log file
        
    Returns:
        Logger instance
    """
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    log_filename = f"{base_name}_{timestamp}.log"
    log_path = os.path.join("/tmp", log_filename)
    
    return setup_logger(
        name=f"{base_name}_session",
        log_file=log_path,
        log_level='DEBUG'
    )


class PerformanceLogger:
    """Logger for performance metrics"""
    
    def __init__(self, logger: logging.Logger):
        self.logger = logger
        self.timers = {}
        
    def start_timer(self, name: str):
        """Start a named timer"""
        self.timers[name] = datetime.now()
        
    def end_timer(self, name: str) -> float:
        """End a named timer and return duration"""
        if name not in self.timers:
            self.logger.warning(f"Timer '{name}' not started")
            return 0.0
            
        start_time = self.timers[name]
        duration = (datetime.now() - start_time).total_seconds()
        
        self.logger.debug(f"Timer '{name}': {duration:.3f}s")
        del self.timers[name]
        
        return duration
        
    def log_fps(self, fps: float, component: str = ""):
        """Log FPS information"""
        component_str = f" ({component})" if component else ""
        self.logger.info(f"FPS{component_str}: {fps:.2f}")
        
    def log_memory_usage(self):
        """Log current memory usage"""
        try:
            import psutil
            process = psutil.Process()
            memory_mb = process.memory_info().rss / 1024 / 1024
            cpu_percent = process.cpu_percent()
            
            self.logger.debug(f"Memory: {memory_mb:.1f} MB, CPU: {cpu_percent:.1f}%")
            
        except ImportError:
            self.logger.debug("psutil not available for memory logging")


# Global logger instance (can be used throughout the application)
_global_logger = None

def get_logger(name: str = "rc_tracker") -> logging.Logger:
    """Get or create global logger instance"""
    global _global_logger
    
    if _global_logger is None:
        _global_logger = setup_logger(
            name=name,
            log_level='INFO',
            console_output=True
        )
    
    return _global_logger


def set_log_level(level: str):
    """Set global log level"""
    global _global_logger
    
    if _global_logger:
        _global_logger.setLevel(getattr(logging, level.upper()))


# Context manager for timing operations
class TimedOperation:
    """Context manager for timing operations"""
    
    def __init__(self, logger: logging.Logger, operation_name: str):
        self.logger = logger
        self.operation_name = operation_name
        self.start_time = None
        
    def __enter__(self):
        self.start_time = datetime.now()
        self.logger.debug(f"Starting: {self.operation_name}")
        return self
        
    def __exit__(self, exc_type, exc_val, exc_tb):
        duration = (datetime.now() - self.start_time).total_seconds()
        
        if exc_type is None:
            self.logger.debug(f"Completed: {self.operation_name} ({duration:.3f}s)")
        else:
            self.logger.error(f"Failed: {self.operation_name} ({duration:.3f}s) - {exc_val}")


# Example usage
if __name__ == "__main__":
    # Setup logger
    logger = setup_logger("test_logger", "DEBUG", "/tmp/test.log")
    
    # Log some test messages
    logger.debug("This is a debug message")
    logger.info("This is an info message") 
    logger.warning("This is a warning message")
    logger.error("This is an error message")
    
    # Test performance logger
    perf_logger = PerformanceLogger(logger)
    
    perf_logger.start_timer("test_operation")
    import time
    time.sleep(0.1)
    duration = perf_logger.end_timer("test_operation")
    
    # Test timed operation
    with TimedOperation(logger, "example operation"):
        time.sleep(0.05)
    
    logger.info("Logging test complete")