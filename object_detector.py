"""
Object Detection Module for RC Plane Tracker
Handles RC plane detection using various computer vision techniques
"""

import cv2
import numpy as np
import time
import threading
from typing import List, Tuple, Optional, Dict, Any
from dataclasses import dataclass
from collections import deque
import config


@dataclass
class DetectedObject:
    """Represents a detected object"""
    x: int
    y: int
    width: int
    height: int
    center_x: int
    center_y: int
    confidence: float
    area: int
    timestamp: float
    
    @property
    def bbox(self) -> Tuple[int, int, int, int]:
        """Get bounding box as (x, y, w, h)"""
        return (self.x, self.y, self.width, self.height)
        
    @property
    def center(self) -> Tuple[int, int]:
        """Get center point"""
        return (self.center_x, self.center_y)


class MovementTracker:
    """Track object movement for prediction"""
    
    def __init__(self, max_history: int = 10):
        self.max_history = max_history
        self.position_history = deque(maxlen=max_history)
        self.time_history = deque(maxlen=max_history)
        
    def update(self, center: Tuple[int, int], timestamp: float):
        """Update position history"""
        self.position_history.append(center)
        self.time_history.append(timestamp)
        
    def predict_position(self, frames_ahead: int = 1) -> Optional[Tuple[int, int]]:
        """Predict future position based on movement history"""
        if len(self.position_history) < 2:
            return None
            
        try:
            # Calculate velocity from recent positions
            recent_positions = list(self.position_history)[-3:]
            recent_times = list(self.time_history)[-3:]
            
            if len(recent_positions) < 2:
                return recent_positions[-1]
                
            # Simple linear prediction
            dx = recent_positions[-1][0] - recent_positions[-2][0]
            dy = recent_positions[-1][1] - recent_positions[-2][1]
            dt = recent_times[-1] - recent_times[-2]
            
            if dt <= 0:
                return recent_positions[-1]
                
            # Predict position
            time_ahead = frames_ahead / config.TARGET_FPS
            pred_x = recent_positions[-1][0] + (dx / dt) * time_ahead
            pred_y = recent_positions[-1][1] + (dy / dt) * time_ahead
            
            return (int(pred_x), int(pred_y))
            
        except Exception:
            return None
            
    def get_velocity(self) -> Tuple[float, float]:
        """Get current velocity in pixels per second"""
        if len(self.position_history) < 2:
            return (0.0, 0.0)
            
        try:
            pos1, pos2 = self.position_history[-2], self.position_history[-1]
            t1, t2 = self.time_history[-2], self.time_history[-1]
            
            dt = t2 - t1
            if dt <= 0:
                return (0.0, 0.0)
                
            vx = (pos2[0] - pos1[0]) / dt
            vy = (pos2[1] - pos1[1]) / dt
            
            return (vx, vy)
            
        except Exception:
            return (0.0, 0.0)


class ObjectDetector:
    """Main object detection class"""
    
    def __init__(self):
        self.detection_method = config.DETECTION_METHOD
        
        # Background subtraction for motion detection
        self.bg_subtractor = cv2.createBackgroundSubtractorMOG2(
            detectShadows=True,
            varThreshold=32,
            history=500
        )
        
        # Tracking
        self.movement_tracker = MovementTracker()
        self.last_detection = None
        self.detection_confidence = 0.0
        
        # Performance tracking
        self.detection_times = deque(maxlen=30)
        self.frame_count = 0
        
        # Object tracking with Kalman filter (optional)
        self.kalman_tracker = None
        self._init_kalman_filter()
        
        # Template matching (if using template method)
        self.templates = []
        self._load_templates()
        
        print(f"Object detector initialized with method: {self.detection_method}")
        
    def _init_kalman_filter(self):
        """Initialize Kalman filter for object tracking"""
        try:
            self.kalman_tracker = cv2.KalmanFilter(4, 2)
            
            # State transition matrix (constant velocity model)
            self.kalman_tracker.transitionMatrix = np.array([
                [1, 0, 1, 0],
                [0, 1, 0, 1],
                [0, 0, 1, 0],
                [0, 0, 0, 1]
            ], dtype=np.float32)
            
            # Measurement matrix
            self.kalman_tracker.measurementMatrix = np.array([
                [1, 0, 0, 0],
                [0, 1, 0, 0]
            ], dtype=np.float32)
            
            # Process noise
            self.kalman_tracker.processNoiseCov = 0.03 * np.eye(4, dtype=np.float32)
            
            # Measurement noise
            self.kalman_tracker.measurementNoiseCov = 0.1 * np.eye(2, dtype=np.float32)
            
            # Error covariance
            self.kalman_tracker.errorCovPost = 0.1 * np.eye(4, dtype=np.float32)
            
        except Exception as e:
            print(f"Failed to initialize Kalman filter: {e}")
            self.kalman_tracker = None
            
    def _load_templates(self):
        """Load template images for template matching"""
        # This could be expanded to load actual template images
        # For now, we'll skip template matching unless templates are provided
        pass
        
    def detect_objects(self, frame: np.ndarray) -> List[DetectedObject]:
        """Main detection method - detect objects in frame"""
        start_time = time.time()
        
        try:
            if self.detection_method == "contour":
                objects = self._detect_by_contours(frame)
            elif self.detection_method == "template":
                objects = self._detect_by_template(frame)
            elif self.detection_method == "cascade":
                objects = self._detect_by_cascade(frame)
            else:
                objects = self._detect_by_contours(frame)  # Default
                
            # Filter objects by size and confidence
            objects = self._filter_objects(objects)
            
            # Update tracking
            if objects:
                best_object = max(objects, key=lambda obj: obj.confidence)
                self._update_tracking(best_object)
                
            detection_time = time.time() - start_time
            self.detection_times.append(detection_time)
            self.frame_count += 1
            
            return objects
            
        except Exception as e:
            print(f"Error in object detection: {e}")
            return []
            
    def _detect_by_contours(self, frame: np.ndarray) -> List[DetectedObject]:
        """Detect objects using contour analysis"""
        objects = []
        
        try:
            # Apply background subtraction
            fg_mask = self.bg_subtractor.apply(frame)
            
            # Noise reduction
            if config.ENABLE_NOISE_FILTER:
                kernel = np.ones((config.NOISE_FILTER_KERNEL_SIZE, config.NOISE_FILTER_KERNEL_SIZE), np.uint8)
                fg_mask = cv2.morphologyEx(fg_mask, cv2.MORPH_OPEN, kernel)
                fg_mask = cv2.morphologyEx(fg_mask, cv2.MORPH_CLOSE, kernel)
            
            # Find contours
            contours, _ = cv2.findContours(fg_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            
            for contour in contours:
                # Filter by area
                area = cv2.contourArea(contour)
                if area < config.MIN_CONTOUR_AREA or area > config.MAX_CONTOUR_AREA:
                    continue
                    
                # Get bounding rectangle
                x, y, w, h = cv2.boundingRect(contour)
                
                # Filter by aspect ratio
                aspect_ratio = w / h if h > 0 else 0
                if not (config.CONTOUR_ASPECT_RATIO_MIN <= aspect_ratio <= config.CONTOUR_ASPECT_RATIO_MAX):
                    continue
                    
                # Calculate confidence based on area and compactness
                perimeter = cv2.arcLength(contour, True)
                compactness = (4 * np.pi * area) / (perimeter * perimeter) if perimeter > 0 else 0
                confidence = min(1.0, (area / config.MAX_CONTOUR_AREA) * compactness)
                
                # Create detected object
                obj = DetectedObject(
                    x=x, y=y, width=w, height=h,
                    center_x=x + w // 2, center_y=y + h // 2,
                    confidence=confidence,
                    area=area,
                    timestamp=time.time()
                )
                
                objects.append(obj)
                
        except Exception as e:
            print(f"Error in contour detection: {e}")
            
        return objects
        
    def _detect_by_template(self, frame: np.ndarray) -> List[DetectedObject]:
        """Detect objects using template matching"""
        objects = []
        
        if not self.templates:
            return objects
            
        try:
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            
            for template in self.templates:
                result = cv2.matchTemplate(gray, template, cv2.TM_CCOEFF_NORMED)
                
                # Find matches above threshold
                threshold = config.DETECTION_SENSITIVITY
                locations = np.where(result >= threshold)
                
                for pt in zip(*locations[::-1]):
                    confidence = result[pt[1], pt[0]]
                    h, w = template.shape
                    
                    obj = DetectedObject(
                        x=pt[0], y=pt[1], width=w, height=h,
                        center_x=pt[0] + w // 2, center_y=pt[1] + h // 2,
                        confidence=confidence,
                        area=w * h,
                        timestamp=time.time()
                    )
                    
                    objects.append(obj)
                    
        except Exception as e:
            print(f"Error in template matching: {e}")
            
        return objects
        
    def _detect_by_cascade(self, frame: np.ndarray) -> List[DetectedObject]:
        """Detect objects using Haar cascade (placeholder)"""
        # This would require training a cascade classifier for RC planes
        # For now, fall back to contour detection
        return self._detect_by_contours(frame)
        
    def _filter_objects(self, objects: List[DetectedObject]) -> List[DetectedObject]:
        """Filter detected objects based on various criteria"""
        if not objects:
            return objects
            
        filtered = []
        
        for obj in objects:
            # Filter by confidence
            if obj.confidence < (1.0 - config.DETECTION_SENSITIVITY):
                continue
                
            # Filter by position (avoid edge detections)
            frame_margin = 10
            if (obj.x < frame_margin or obj.y < frame_margin or 
                obj.x + obj.width > config.CAMERA_WIDTH - frame_margin or
                obj.y + obj.height > config.CAMERA_HEIGHT - frame_margin):
                continue
                
            filtered.append(obj)
            
        # Sort by confidence and area
        filtered.sort(key=lambda obj: obj.confidence * obj.area, reverse=True)
        
        # Limit to maximum targets
        return filtered[:config.MAX_TARGETS]
        
    def _update_tracking(self, detected_object: DetectedObject):
        """Update tracking information"""
        self.last_detection = detected_object
        self.detection_confidence = detected_object.confidence
        
        # Update movement tracker
        self.movement_tracker.update(
            detected_object.center,
            detected_object.timestamp
        )
        
        # Update Kalman filter if available
        if self.kalman_tracker is not None:
            try:
                measurement = np.array([[detected_object.center_x], [detected_object.center_y]], dtype=np.float32)
                self.kalman_tracker.correct(measurement)
            except Exception:
                pass
                
    def predict_next_position(self, frames_ahead: int = 1) -> Optional[Tuple[int, int]]:
        """Predict next object position"""
        if config.ENABLE_PREDICTION:
            # Try movement-based prediction first
            prediction = self.movement_tracker.predict_position(frames_ahead)
            if prediction:
                return prediction
                
            # Fall back to Kalman filter prediction
            if self.kalman_tracker is not None:
                try:
                    prediction = self.kalman_tracker.predict()
                    return (int(prediction[0]), int(prediction[1]))
                except Exception:
                    pass
                    
        # Fall back to last known position
        if self.last_detection:
            return self.last_detection.center
            
        return None
        
    def get_tracking_info(self) -> Dict[str, Any]:
        """Get current tracking information"""
        info = {
            'last_detection': self.last_detection,
            'confidence': self.detection_confidence,
            'velocity': self.movement_tracker.get_velocity(),
            'avg_detection_time': np.mean(self.detection_times) if self.detection_times else 0,
            'frame_count': self.frame_count
        }
        
        return info
        
    def reset_tracking(self):
        """Reset tracking state"""
        self.last_detection = None
        self.detection_confidence = 0.0
        self.movement_tracker = MovementTracker()
        
        if self.kalman_tracker is not None:
            self._init_kalman_filter()
            
    def calibrate_background(self, frames: List[np.ndarray]):
        """Calibrate background subtractor with multiple frames"""
        print("Calibrating background model...")
        
        for frame in frames:
            self.bg_subtractor.apply(frame, learningRate=config.BACKGROUND_LEARNING_RATE)
            
        print("Background calibration complete")
        
    def set_detection_sensitivity(self, sensitivity: float):
        """Update detection sensitivity"""
        config.DETECTION_SENSITIVITY = max(0.1, min(1.0, sensitivity))
        
    def visualize_detection(self, frame: np.ndarray, objects: List[DetectedObject]) -> np.ndarray:
        """Add detection visualization to frame"""
        vis_frame = frame.copy()
        
        try:
            # Draw target zone
            if config.SHOW_TARGET_ZONE:
                center_x = config.CAMERA_WIDTH // 2
                center_y = config.CAMERA_HEIGHT // 2
                zone_w = int(config.CAMERA_WIDTH * config.TARGET_ZONE_WIDTH / 2)
                zone_h = int(config.CAMERA_HEIGHT * config.TARGET_ZONE_HEIGHT / 2)
                
                cv2.rectangle(vis_frame,
                            (center_x - zone_w, center_y - zone_h),
                            (center_x + zone_w, center_y + zone_h),
                            (0, 255, 255), 2)
                
            # Draw detected objects
            if config.SHOW_DETECTION_BOXES:
                for i, obj in enumerate(objects):
                    # Bounding box
                    color = (0, 255, 0) if i == 0 else (0, 150, 255)  # Green for primary target
                    cv2.rectangle(vis_frame, (obj.x, obj.y), 
                                (obj.x + obj.width, obj.y + obj.height), color, 2)
                    
                    # Center point
                    cv2.circle(vis_frame, obj.center, 5, color, -1)
                    
                    # Confidence text
                    text = f"{obj.confidence:.2f}"
                    cv2.putText(vis_frame, text, (obj.x, obj.y - 5),
                              cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 1)
                              
            # Draw prediction
            if config.ENABLE_PREDICTION and objects:
                prediction = self.predict_next_position(config.PREDICTION_FRAMES)
                if prediction:
                    cv2.circle(vis_frame, prediction, 8, (255, 0, 255), 2)
                    cv2.putText(vis_frame, "PRED", (prediction[0] + 10, prediction[1]),
                              cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 0, 255), 1)
                              
            # Draw tracking info
            if config.SHOW_TRACKING_INFO:
                info = self.get_tracking_info()
                y_offset = 20
                
                cv2.putText(vis_frame, f"FPS: {1.0/info['avg_detection_time']:.1f}",
                          (10, y_offset), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
                y_offset += 20
                
                cv2.putText(vis_frame, f"Objects: {len(objects)}",
                          (10, y_offset), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
                y_offset += 20
                
                if info['velocity']:
                    vx, vy = info['velocity']
                    cv2.putText(vis_frame, f"Vel: ({vx:.1f}, {vy:.1f})",
                              (10, y_offset), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
                              
        except Exception as e:
            print(f"Error in visualization: {e}")
            
        return vis_frame


# Utility functions
def test_detector():
    """Test the object detector with webcam"""
    detector = ObjectDetector()
    cap = cv2.VideoCapture(0)
    
    if not cap.isOpened():
        print("Could not open camera")
        return
        
    try:
        while True:
            ret, frame = cap.read()
            if not ret:
                break
                
            # Detect objects
            objects = detector.detect_objects(frame)
            
            # Visualize
            vis_frame = detector.visualize_detection(frame, objects)
            
            cv2.imshow("Object Detection Test", vis_frame)
            
            key = cv2.waitKey(1) & 0xFF
            if key == ord('q'):
                break
            elif key == ord('r'):
                detector.reset_tracking()
                
    finally:
        cap.release()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    test_detector()