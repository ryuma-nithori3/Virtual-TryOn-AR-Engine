"""
MEASUREMENT SYSTEM
By CASS 🪽

Calculates body measurements and size recommendations
"""

import numpy as np
from collections import deque


class MeasurementSystem:
    """
    Calculates body measurements from BodyGraph.
    Provides size recommendations and fit analysis.
    """
    
    def __init__(self, body_graph):
        self.body_graph = body_graph
        self.measurement_buffer = deque(maxlen=10)  # Smoothing
        self.current_measurements = {}
    
    def update(self):
        """Update measurements from body graph"""
        if not self.body_graph.is_valid():
            return False
        
        landmarks = self.body_graph.get_all_landmarks()
        if landmarks is None:
            return False
        
        # Calculate raw measurements
        measurements = self._calculate_measurements(landmarks)
        
        # Add to smoothing buffer
        self.measurement_buffer.append(measurements)
        
        # Compute smoothed measurements
        if len(self.measurement_buffer) > 0:
            smoothed = {}
            for key in measurements.keys():
                smoothed[key] = sum(m[key] for m in self.measurement_buffer) / len(self.measurement_buffer)
            self.current_measurements = smoothed
        else:
            self.current_measurements = measurements
        
        return True
    
    def _calculate_measurements(self, landmarks):
        """Calculate body measurements from landmarks"""
        measurements = {}
        
        # Shoulder width (landmarks 11-12)
        shoulder_width_norm = self._calculate_3d_distance(landmarks[11], landmarks[12])
        
        # Chest width (landmarks 23-24, hips)
        chest_width_norm = self._calculate_3d_distance(landmarks[23], landmarks[24])
        
        # Torso height
        left_torso = self._calculate_3d_distance(landmarks[11], landmarks[23])
        right_torso = self._calculate_3d_distance(landmarks[12], landmarks[24])
        torso_height_norm = (left_torso + right_torso) / 2
        
        # Convert to inches (approximate scale)
        # Assume normalized shoulder width 0.3 ≈ 18 inches
        scale_factor = 18.0 / 0.3 if shoulder_width_norm > 0 else 1.0
        
        measurements['shoulder_width'] = shoulder_width_norm * scale_factor
        measurements['chest_width'] = chest_width_norm * scale_factor
        measurements['torso_height'] = torso_height_norm * scale_factor
        
        return measurements
    
    def _calculate_3d_distance(self, lm1, lm2):
        """Calculate 3D distance between two landmarks"""
        return np.sqrt(
            (lm1.x - lm2.x)**2 +
            (lm1.y - lm2.y)**2 +
            (lm1.z - lm2.z)**2
        )
    
    def recommend_size(self):
        """Recommend clothing size based on measurements"""
        if not self.current_measurements:
            return "M"  # Default
        
        shoulder = self.current_measurements.get('shoulder_width', 18)
        
        if shoulder < 16:
            return "XS"
        elif shoulder < 17.5:
            return "S"
        elif shoulder < 19:
            return "M"
        elif shoulder < 20.5:
            return "L"
        elif shoulder < 22:
            return "XL"
        else:
            return "XXL"
    
    def calculate_fit(self, garment_layer):
        """
        Calculate fit for a specific garment.
        Considers garment style (slim/regular/oversized)
        """
        if not self.current_measurements:
            return "Perfect"
        
        shoulder = self.current_measurements.get('shoulder_width', 18)
        size = self.recommend_size()
        
        # Size chart (shoulder width in inches)
        size_chart = {
            "XS": 15.5, "S": 17, "M": 18.5,
            "L": 20, "XL": 21.5, "XXL": 23
        }
        
        ideal = size_chart.get(size, 18.5)
        
        # Adjust for garment fit style (if garment has this property)
        # For now, assume regular fit
        # TODO: Add fit_style property to GarmentLayer
        
        diff = abs(shoulder - ideal)
        
        if diff < 1.0:
            return "Perfect"
        elif shoulder > ideal:
            return "Tight"
        else:
            return "Loose"
    
    def get_measurements(self):
        """Get current smoothed measurements"""
        return self.current_measurements
    
    def has_measurements(self):
        """Check if measurements are available"""
        return len(self.current_measurements) > 0