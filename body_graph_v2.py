"""
BODY GRAPH V2 - ENHANCED TOPOLOGY SYSTEM
By CASS 🪽

This is the REAL body understanding system with:
- Hierarchical body structure (skeleton tree)
- Proper anchor points (load-bearing joints)
- Deformation zones (flexible regions)
- Garment attachment system
- Stability and confidence scoring

This replaces body_graph_system.py with production-grade topology.
"""

import numpy as np
from collections import deque
from dataclasses import dataclass
from typing import List, Dict, Tuple, Optional


@dataclass
class Joint:
    """Represents a body joint with 3D position and metadata"""
    landmark_idx: int
    position: np.ndarray  # [x, y, z]
    velocity: np.ndarray  # [dx, dy, dz]
    visibility: float
    confidence: float
    is_anchor: bool = False
    parent_idx: Optional[int] = None
    children_idx: List[int] = None
    
    def __post_init__(self):
        if self.children_idx is None:
            self.children_idx = []


@dataclass
class DeformationZone:
    """Defines a flexible body region that garments adapt to"""
    name: str
    joint_indices: List[int]
    zone_type: str  # "elastic" | "flexible" | "rigid"
    stretch_factor: float  # 0.0 = no stretch, 1.0 = full elastic
    primary_axis: str  # "horizontal" | "vertical" | "radial"
    influence_radius: float  # How far this zone affects nearby vertices


class BodyGraphV2:
    """
    Enhanced body understanding with hierarchical topology.
    
    This system understands:
    - Body as a kinematic chain (parent-child relationships)
    - Load-bearing anchor points (shoulders, hips)
    - Deformation zones (chest expands, waist bends)
    - Temporal stability (velocity, acceleration)
    """
    
    def __init__(self):
        # Core data
        self.joints: Dict[int, Joint] = {}
        self.skeleton_tree: Dict[int, List[int]] = {}
        
        # Smoothing buffers
        self.position_buffer = deque(maxlen=5)
        self.velocity_buffer = deque(maxlen=3)
        
        # Frame tracking
        self.frame_count = 0
        self.last_update_time = 0
        self.is_initialized = False
        
        # Define skeleton hierarchy (parent-child relationships)
        self._build_skeleton_hierarchy()
        
        # Define anchor points (load-bearing joints)
        self._define_anchor_points()
        
        # Define deformation zones
        self._define_deformation_zones()
    
    def _build_skeleton_hierarchy(self):
        """
        Build hierarchical skeleton tree.
        
        MediaPipe Pose uses these key landmarks:
        0=nose, 11=left_shoulder, 12=right_shoulder,
        13=left_elbow, 14=right_elbow, 15=left_wrist, 16=right_wrist,
        23=left_hip, 24=right_hip, 25=left_knee, 26=right_knee
        """
        
        # Define parent-child relationships
        # Format: child_idx -> parent_idx
        self.parent_map = {
            # Torso (spine chain)
            11: 0,   # Left shoulder -> nose (neck approximation)
            12: 0,   # Right shoulder -> nose
            23: 11,  # Left hip -> left shoulder (spine)
            24: 12,  # Right hip -> right shoulder (spine)
            
            # Left arm chain
            13: 11,  # Left elbow -> left shoulder
            15: 13,  # Left wrist -> left elbow
            
            # Right arm chain
            14: 12,  # Right elbow -> right shoulder
            16: 14,  # Right wrist -> right elbow
            
            # Left leg chain
            25: 23,  # Left knee -> left hip
            
            # Right leg chain
            26: 24,  # Right knee -> right hip
        }
        
        # Build children map (parent -> [children])
        self.skeleton_tree = {i: [] for i in range(33)}
        for child, parent in self.parent_map.items():
            self.skeleton_tree[parent].append(child)
        
        # Define bone connections for visualization
        self.bones = [
            (0, 11), (0, 12),           # Neck
            (11, 12),                    # Shoulders
            (11, 23), (12, 24),         # Spine
            (23, 24),                    # Hips
            (11, 13), (13, 15),         # Left arm
            (12, 14), (14, 16),         # Right arm
            (23, 25), (24, 26),         # Legs
        ]
    
    def _define_anchor_points(self):
        """
        Define primary anchor points for garment attachment.
        
        Anchors are load-bearing joints where garments "hang" from.
        """
        self.anchors = {
            "left_shoulder": {
                "landmark_idx": 11,
                "type": "primary",
                "weight": 1.0,
                "load_bearing": True
            },
            "right_shoulder": {
                "landmark_idx": 12,
                "type": "primary",
                "weight": 1.0,
                "load_bearing": True
            },
            "left_hip": {
                "landmark_idx": 23,
                "type": "secondary",
                "weight": 0.7,
                "load_bearing": True
            },
            "right_hip": {
                "landmark_idx": 24,
                "type": "secondary",
                "weight": 0.7,
                "load_bearing": True
            },
            "neck": {
                "landmark_idx": 0,
                "type": "tertiary",
                "weight": 0.5,
                "load_bearing": False
            }
        }
    
    def _define_deformation_zones(self):
        """
        Define body regions that deform (stretch, compress, bend).
        
        These zones tell garments how to adapt to body movement.
        """
        self.deformation_zones = {
            "chest": DeformationZone(
                name="chest",
                joint_indices=[11, 12, 23, 24],  # Shoulders + hips
                zone_type="elastic",
                stretch_factor=0.3,  # 30% stretch on breathing
                primary_axis="horizontal",
                influence_radius=0.25  # 25% of body height
            ),
            
            "waist": DeformationZone(
                name="waist",
                joint_indices=[23, 24],  # Hips
                zone_type="flexible",
                stretch_factor=0.5,  # 50% flexibility on bending
                primary_axis="vertical",
                influence_radius=0.2
            ),
            
            "left_arm": DeformationZone(
                name="left_arm",
                joint_indices=[11, 13, 15],  # Shoulder, elbow, wrist
                zone_type="rigid",
                stretch_factor=0.1,  # 10% stretch (mostly rigid)
                primary_axis="radial",
                influence_radius=0.15
            ),
            
            "right_arm": DeformationZone(
                name="right_arm",
                joint_indices=[12, 14, 16],
                zone_type="rigid",
                stretch_factor=0.1,
                primary_axis="radial",
                influence_radius=0.15
            ),
            
            "left_shoulder": DeformationZone(
                name="left_shoulder",
                joint_indices=[11, 13],
                zone_type="flexible",
                stretch_factor=0.4,
                primary_axis="radial",
                influence_radius=0.18
            ),
            
            "right_shoulder": DeformationZone(
                name="right_shoulder",
                joint_indices=[12, 14],
                zone_type="flexible",
                stretch_factor=0.4,
                primary_axis="radial",
                influence_radius=0.18
            )
        }
    
    def update(self, landmarks, timestamp=None):
        """
        Update body graph from new landmarks.
        
        Args:
            landmarks: MediaPipe pose landmarks (33 points)
            timestamp: Frame timestamp (optional)
        
        Returns:
            bool: True if update successful
        """
        if landmarks is None or len(landmarks) < 33:
            return False
        
        # Store current time
        current_time = timestamp if timestamp else self.frame_count
        dt = current_time - self.last_update_time if self.last_update_time > 0 else 1.0
        self.last_update_time = current_time
        
        # Convert landmarks to joints
        new_joints = {}
        for idx, lm in enumerate(landmarks):
            # Get position
            pos = np.array([lm.x, lm.y, lm.z])
            
            # Calculate velocity if we have previous frame
            velocity = np.zeros(3)
            if idx in self.joints:
                old_pos = self.joints[idx].position
                velocity = (pos - old_pos) / max(dt, 0.001)
            
            # Check if this is an anchor point
            is_anchor = any(
                anchor["landmark_idx"] == idx 
                for anchor in self.anchors.values()
            )
            
            # Get parent
            parent_idx = self.parent_map.get(idx, None)
            
            # Create joint
            new_joints[idx] = Joint(
                landmark_idx=idx,
                position=pos,
                velocity=velocity,
                visibility=lm.visibility,
                confidence=lm.visibility,  # Use visibility as confidence proxy
                is_anchor=is_anchor,
                parent_idx=parent_idx,
                children_idx=self.skeleton_tree.get(idx, [])
            )
        
        # Apply smoothing
        self.position_buffer.append(new_joints)
        if len(self.position_buffer) >= 3:
            new_joints = self._smooth_joints(new_joints)
        
        # Update joints
        self.joints = new_joints
        self.frame_count += 1
        self.is_initialized = True
        
        return True
    
    def _smooth_joints(self, current_joints):
        """
        Apply temporal smoothing to reduce jitter.
        
        Uses exponential moving average over buffer.
        """
        if len(self.position_buffer) < 2:
            return current_joints
        
        smoothed = {}
        alpha = 0.3  # Smoothing factor (0 = no smoothing, 1 = raw data)
        
        for idx, joint in current_joints.items():
            # Get historical positions
            positions = [
                self.position_buffer[i][idx].position 
                for i in range(len(self.position_buffer))
                if idx in self.position_buffer[i]
            ]
            
            if len(positions) < 2:
                smoothed[idx] = joint
                continue
            
            # Exponential moving average
            smooth_pos = positions[0]
            for pos in positions[1:]:
                smooth_pos = alpha * pos + (1 - alpha) * smooth_pos
            
            # Create smoothed joint
            smoothed[idx] = Joint(
                landmark_idx=idx,
                position=smooth_pos,
                velocity=joint.velocity,
                visibility=joint.visibility,
                confidence=joint.confidence,
                is_anchor=joint.is_anchor,
                parent_idx=joint.parent_idx,
                children_idx=joint.children_idx
            )
        
        return smoothed
    
    def get_anchor(self, anchor_name: str) -> Optional[Joint]:
        """
        Get anchor joint by name.
        
        Args:
            anchor_name: "left_shoulder", "right_shoulder", etc.
        
        Returns:
            Joint or None
        """
        if anchor_name not in self.anchors:
            return None
        
        idx = self.anchors[anchor_name]["landmark_idx"]
        return self.joints.get(idx, None)
    
    def get_deformation_zone(self, zone_name: str) -> Optional[Tuple[DeformationZone, List[Joint]]]:
        """
        Get deformation zone with its joints.
        
        Args:
            zone_name: "chest", "waist", "left_arm", etc.
        
        Returns:
            (DeformationZone, List[Joint]) or None
        """
        if zone_name not in self.deformation_zones:
            return None
        
        zone = self.deformation_zones[zone_name]
        joints = [
            self.joints[idx] 
            for idx in zone.joint_indices 
            if idx in self.joints
        ]
        
        return (zone, joints)
    
    def calculate_bone_vector(self, joint1_idx: int, joint2_idx: int) -> np.ndarray:
        """
        Calculate vector between two joints (bone direction).
        
        Args:
            joint1_idx: Start joint index
            joint2_idx: End joint index
        
        Returns:
            Normalized vector [x, y, z]
        """
        if joint1_idx not in self.joints or joint2_idx not in self.joints:
            return np.array([0, 1, 0])  # Default up vector
        
        j1 = self.joints[joint1_idx].position
        j2 = self.joints[joint2_idx].position
        
        vec = j2 - j1
        length = np.linalg.norm(vec)
        
        if length < 0.001:
            return np.array([0, 1, 0])
        
        return vec / length
    
    def calculate_body_metrics(self) -> Dict[str, float]:
        """
        Calculate key body metrics.
        
        Returns:
            Dict with measurements in normalized coordinates
        """
        metrics = {}
        
        # Shoulder width
        if 11 in self.joints and 12 in self.joints:
            left = self.joints[11].position
            right = self.joints[12].position
            metrics["shoulder_width"] = np.linalg.norm(right - left)
        
        # Torso height (shoulder to hip)
        if 11 in self.joints and 23 in self.joints:
            shoulder = self.joints[11].position
            hip = self.joints[23].position
            metrics["torso_height"] = abs(shoulder[1] - hip[1])
        
        # Hip width
        if 23 in self.joints and 24 in self.joints:
            left = self.joints[23].position
            right = self.joints[24].position
            metrics["hip_width"] = np.linalg.norm(right - left)
        
        # Chest depth (approximation from shoulder-hip distance)
        if 11 in self.joints and 23 in self.joints:
            shoulder = self.joints[11].position
            hip = self.joints[23].position
            metrics["chest_depth"] = abs(shoulder[2] - hip[2])
        
        return metrics
    
    def get_body_confidence(self) -> float:
        """
        Calculate overall body tracking confidence.
        
        Returns:
            Confidence score 0.0 - 1.0
        """
        if not self.is_initialized or not self.joints:
            return 0.0
        
        # Average visibility of key joints
        key_joints = [0, 11, 12, 23, 24]  # Neck, shoulders, hips
        visibilities = [
            self.joints[idx].visibility 
            for idx in key_joints 
            if idx in self.joints
        ]
        
        if not visibilities:
            return 0.0
        
        return sum(visibilities) / len(visibilities)
    
    def is_valid(self) -> bool:
        """Check if body graph has valid, confident data"""
        return (
            self.is_initialized and 
            len(self.joints) >= 10 and 
            self.get_body_confidence() > 0.5
        )
    
    def get_all_joints(self) -> Dict[int, Joint]:
        """Get all joints"""
        return self.joints
    
    def get_all_landmarks(self):
        """
        Get landmarks in MediaPipe format (backward compatibility).
        
        Returns list of objects with .x, .y, .z, .visibility attributes
        """
        class LandmarkCompat:
            def __init__(self, joint):
                self.x = joint.position[0]
                self.y = joint.position[1]
                self.z = joint.position[2]
                self.visibility = joint.visibility
        
        # Convert joints to landmark format
        landmarks = []
        for i in range(33):
            if i in self.joints:
                landmarks.append(LandmarkCompat(self.joints[i]))
            else:
                # Create dummy landmark for missing joints
                class DummyLandmark:
                    x = 0.0
                    y = 0.0
                    z = 0.0
                    visibility = 0.0
                landmarks.append(DummyLandmark())
        
        return landmarks
    
    def get_joint(self, idx: int) -> Optional[Joint]:
        """Get specific joint by index"""
        return self.joints.get(idx, None)


# Example usage and testing
if __name__ == "__main__":
    print("=" * 60)
    print("BODY GRAPH V2 - TOPOLOGY SYSTEM TEST")
    print("=" * 60)
    
    # Create body graph
    body = BodyGraphV2()
    
    print("\n✅ Initialized")
    print(f"   - Hierarchy: {len(body.parent_map)} parent-child relationships")
    print(f"   - Anchors: {len(body.anchors)} load-bearing points")
    print(f"   - Deformation zones: {len(body.deformation_zones)}")
    
    print("\n📊 Anchor Points:")
    for name, anchor in body.anchors.items():
        print(f"   - {name}: landmark {anchor['landmark_idx']}, "
              f"weight {anchor['weight']}, load_bearing={anchor['load_bearing']}")
    
    print("\n🔧 Deformation Zones:")
    for name, zone in body.deformation_zones.items():
        print(f"   - {name}: {zone.zone_type}, "
              f"stretch={zone.stretch_factor}, axis={zone.primary_axis}")
    
    print("\n🦴 Skeleton Hierarchy (sample):")
    print("   - Left arm chain: shoulder(11) → elbow(13) → wrist(15)")
    print("   - Right arm chain: shoulder(12) → elbow(14) → wrist(16)")
    print("   - Torso: neck(0) → shoulders(11,12) → hips(23,24)")
    
    print("\n" + "=" * 60)
    print("✅ BODY GRAPH V2 READY FOR INTEGRATION")
    print("=" * 60)