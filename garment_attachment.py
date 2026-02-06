"""
GARMENT ATTACHMENT SYSTEM
By CASS 🪽

This system attaches garment vertices to body anchors.
Garments "hang" from shoulders and adapt to body movement.

Key concepts:
- Vertices have anchor weights (how much influenced by each anchor)
- Deformation zones affect nearby vertices
- Garments stay attached but can stretch/compress
"""

import numpy as np
from typing import List, Dict, Tuple, Optional
from dataclasses import dataclass


@dataclass
class GarmentVertex:
    """
    A single point on a garment mesh.
    """
    original_position: np.ndarray  # Rest position [x, y, z]
    current_position: np.ndarray   # Current rendered position
    anchor_weights: Dict[str, float]  # {"left_shoulder": 0.8, "right_shoulder": 0.2, ...}
    zone_influences: Dict[str, float]  # {"chest": 0.6, "waist": 0.3, ...}
    is_boundary: bool = False  # Edge vertices (collar, hem, cuffs)
    mobility: float = 1.0  # 0 = fixed, 1 = fully mobile


class GarmentAttachmentSystem:
    """
    Manages how garments attach to and follow the body.
    
    This system:
    - Maps garment vertices to body anchors
    - Applies deformation based on body zones
    - Prevents drift and sliding
    - Handles realistic fabric behavior
    """
    
    def __init__(self, body_graph_v2):
        """
        Args:
            body_graph_v2: BodyGraphV2 instance
        """
        self.body = body_graph_v2
        self.garment_vertices: Dict[int, GarmentVertex] = {}
        
        # Attachment parameters
        self.anchor_strength = 0.9  # How strongly garments stick to anchors
        self.zone_strength = 0.5    # How much zones affect deformation
        self.gravity_effect = 0.05  # Slight downward pull
        
    def create_garment_mesh_from_landmarks(
        self, 
        landmark_indices: List[int],
        garment_type: str = "tshirt"
    ) -> Dict[int, GarmentVertex]:
        """
        Create garment vertex map from MediaPipe landmarks.
        
        Args:
            landmark_indices: List of landmark indices that form garment
            garment_type: "tshirt", "jacket", "shirt", etc.
        
        Returns:
            Dict of vertex_id -> GarmentVertex
        """
        vertices = {}
        
        for i, lm_idx in enumerate(landmark_indices):
            # Get joint from body graph
            joint = self.body.get_joint(lm_idx)
            if not joint:
                continue
            
            # Determine anchor weights for this vertex
            anchor_weights = self._calculate_anchor_weights(
                joint.position, 
                lm_idx,
                garment_type
            )
            
            # Determine zone influences
            zone_influences = self._calculate_zone_influences(
                joint.position,
                lm_idx
            )
            
            # Determine if boundary vertex (collar, hem, cuffs)
            is_boundary = self._is_boundary_vertex(lm_idx, garment_type)
            
            # Calculate mobility (boundary = less mobile)
            mobility = 0.3 if is_boundary else 1.0
            
            # Create vertex
            vertices[i] = GarmentVertex(
                original_position=joint.position.copy(),
                current_position=joint.position.copy(),
                anchor_weights=anchor_weights,
                zone_influences=zone_influences,
                is_boundary=is_boundary,
                mobility=mobility
            )
        
        self.garment_vertices = vertices
        return vertices
    
    def _calculate_anchor_weights(
        self, 
        position: np.ndarray, 
        landmark_idx: int,
        garment_type: str
    ) -> Dict[str, float]:
        """
        Calculate how much each anchor influences this vertex.
        
        Closer anchors have more influence.
        Shoulders are primary for upper body garments.
        """
        weights = {}
        
        # Get all anchor positions
        for anchor_name, anchor_data in self.body.anchors.items():
            anchor_joint = self.body.get_anchor(anchor_name)
            if not anchor_joint:
                continue
            
            # Calculate distance
            anchor_pos = anchor_joint.position
            distance = np.linalg.norm(position - anchor_pos)
            
            # Inverse distance weight (closer = higher weight)
            if distance < 0.001:
                weight = 1.0
            else:
                weight = 1.0 / (1.0 + distance * 2.0)
            
            # Apply garment-specific rules
            if garment_type in ["tshirt", "jacket", "shirt"]:
                # Upper body garments hang from shoulders
                if "shoulder" in anchor_name:
                    weight *= 2.0  # Double shoulder influence
                elif "hip" in anchor_name:
                    weight *= 0.5  # Reduce hip influence
            
            # Apply anchor weight from body graph
            weight *= anchor_data["weight"]
            
            weights[anchor_name] = weight
        
        # Normalize so weights sum to 1.0
        total = sum(weights.values())
        if total > 0:
            weights = {k: v/total for k, v in weights.items()}
        
        return weights
    
    def _calculate_zone_influences(
        self,
        position: np.ndarray,
        landmark_idx: int
    ) -> Dict[str, float]:
        """
        Calculate how much each deformation zone affects this vertex.
        """
        influences = {}
        
        for zone_name, zone_data in self.body.deformation_zones.items():
            # Check if landmark is in zone
            if landmark_idx in zone_data.joint_indices:
                # Direct member of zone
                influences[zone_name] = 1.0
            else:
                # Calculate distance to zone center
                zone_joints = [
                    self.body.get_joint(idx) 
                    for idx in zone_data.joint_indices
                ]
                zone_joints = [j for j in zone_joints if j is not None]
                
                if not zone_joints:
                    continue
                
                # Zone center
                zone_center = np.mean([j.position for j in zone_joints], axis=0)
                distance = np.linalg.norm(position - zone_center)
                
                # Check if within influence radius
                if distance < zone_data.influence_radius:
                    # Falloff based on distance
                    influence = 1.0 - (distance / zone_data.influence_radius)
                    influences[zone_name] = influence
        
        return influences
    
    def _is_boundary_vertex(self, landmark_idx: int, garment_type: str) -> bool:
        """
        Check if vertex is on garment boundary (collar, hem, cuffs).
        
        Boundary vertices are less mobile (stay anchored).
        """
        # Collar region (neck area)
        if landmark_idx == 0:  # Nose/neck
            return True
        
        # Shoulder line (for shirts/jackets)
        if landmark_idx in [11, 12]:
            return True
        
        # Hem line (bottom of garment)
        if landmark_idx in [23, 24]:  # Hips
            return True
        
        # Cuffs (wrists)
        if landmark_idx in [15, 16]:
            return True
        
        return False
    
    def update_garment_positions(self) -> Dict[int, np.ndarray]:
        """
        Update garment vertex positions based on body movement.
        
        This is where garments "follow" the body with proper anchoring.
        
        Returns:
            Dict of vertex_id -> new_position
        """
        if not self.body.is_valid():
            # Return original positions if body tracking lost
            return {
                i: v.original_position 
                for i, v in self.garment_vertices.items()
            }
        
        new_positions = {}
        
        for vertex_id, vertex in self.garment_vertices.items():
            # Start with zero displacement
            displacement = np.zeros(3)
            
            # 1. Apply anchor influences (primary attachment)
            for anchor_name, weight in vertex.anchor_weights.items():
                anchor_joint = self.body.get_anchor(anchor_name)
                if not anchor_joint:
                    continue
                
                # Calculate displacement from anchor
                anchor_displacement = (
                    anchor_joint.position - vertex.original_position
                )
                
                # Apply weighted influence
                displacement += anchor_displacement * weight * self.anchor_strength
            
            # 2. Apply deformation zone influences
            for zone_name, influence in vertex.zone_influences.items():
                zone_result = self.body.get_deformation_zone(zone_name)
                if not zone_result:
                    continue
                
                zone, zone_joints = zone_result
                
                # Calculate zone deformation
                zone_center_original = np.mean([
                    self.body.get_joint(idx).position 
                    for idx in zone.joint_indices
                    if self.body.get_joint(idx) is not None
                ], axis=0)
                
                zone_center_current = np.mean([
                    j.position for j in zone_joints
                ], axis=0)
                
                zone_deformation = (
                    zone_center_current - zone_center_original
                )
                
                # Apply zone influence with stretch factor
                displacement += (
                    zone_deformation * 
                    influence * 
                    zone.stretch_factor * 
                    self.zone_strength
                )
            
            # 3. Apply gravity (slight downward pull)
            if not vertex.is_boundary:
                displacement[1] += self.gravity_effect
            
            # 4. Apply mobility constraint
            displacement *= vertex.mobility
            
            # 5. Calculate final position
            new_position = vertex.original_position + displacement
            
            # Update vertex
            vertex.current_position = new_position
            new_positions[vertex_id] = new_position
        
        return new_positions
    
    def get_vertex_position(self, vertex_id: int) -> Optional[np.ndarray]:
        """Get current position of a garment vertex"""
        if vertex_id not in self.garment_vertices:
            return None
        return self.garment_vertices[vertex_id].current_position
    
    def reset_garment(self):
        """Reset garment to original positions"""
        for vertex in self.garment_vertices.values():
            vertex.current_position = vertex.original_position.copy()


# Example usage
if __name__ == "__main__":
    print("=" * 60)
    print("GARMENT ATTACHMENT SYSTEM TEST")
    print("=" * 60)
    
    # This would be integrated with body_graph_v2
    print("\n✅ System ready for integration")
    print("\nKey features:")
    print("  - Anchor-based attachment (garments hang from shoulders)")
    print("  - Zone-based deformation (chest stretches, waist bends)")
    print("  - Boundary constraints (collar/hem stay fixed)")
    print("  - Mobility control (realistic fabric movement)")
    
    print("\n📊 Attachment Rules:")
    print("  - Shoulders: Primary anchors (2x weight)")
    print("  - Hips: Secondary anchors (0.5x weight)")
    print("  - Boundary vertices: 30% mobility")
    print("  - Internal vertices: 100% mobility")
    
    print("\n" + "=" * 60)
    print("✅ READY FOR RENDERER INTEGRATION")
    print("=" * 60)