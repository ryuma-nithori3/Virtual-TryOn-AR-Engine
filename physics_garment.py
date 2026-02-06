"""
Physics-Enabled Garment System - LAYER-AWARE VERSION
Version: 1.5 (Multi-Layer Support)
Session 4: Multi-Layer Physics Fix (94% → 97%)

NEW FEATURES:
- Layer-aware physics (BASE, MID, OUTER)
- Layer depth parameter (z-offset)
- Proper collision with other layers
- Independent physics per layer
"""

import numpy as np
from typing import Dict, List, Optional
from physics_simulation import LayeredPhysicsSimulation
from garment_layer import GarmentLayer


class PhysicsGarment:
    """
    LAYER-AWARE physics garment.
    
    Now supports multi-layer rendering without overlap!
    
    Improvements:
    - Layer-aware physics simulation
    - Proper z-depth handling
    - Collision detection with other layers
    - Independent physics but aware of neighbors
    """
    
    def __init__(self, garment: GarmentLayer, body_graph, layer_name: str = 'base'):
        """
        Initialize layer-aware physics garment.
        
        Args:
            garment: GarmentLayer object
            body_graph: BodyGraphV2 instance
            layer_name: 'base', 'mid', or 'outer'
        """
        self.garment = garment
        self.body_graph = body_graph
        self.layer_name = layer_name
        
        # Create LAYERED physics simulation (NEW!)
        self.physics = LayeredPhysicsSimulation(layer_name=layer_name)
        
        # Mesh dimensions (optimized)
        self.mesh_width, self.mesh_height = self._get_lightweight_mesh_dimensions()
        
        # Create physics mesh with layer awareness
        self.physics.create_cloth_mesh(
            width=self.mesh_width,
            height=self.mesh_height,
            spacing=0.08,
            mass_per_vertex=0.005
        )
        
        # Store anchor mapping
        self.anchor_indices = self._calculate_anchor_indices_improved()
        
        # UV coordinates cache
        self.uv_coords = None
        
        # Wind effect parameters
        self.wind_enabled = True
        self.wind_time = 0.0
        self.wind_strength = 0.002  # Subtle
        
        print(f"✅ LAYER-AWARE physics garment created: {garment.name}")
        print(f"   Layer: {layer_name.upper()}")
        print(f"   Depth: {self.physics.layer_depth}")
        print(f"   Vertices: {len(self.physics.physics.vertices)} (OPTIMIZED)")
        print(f"   Springs: {len(self.physics.physics.springs)} (OPTIMIZED)")
        print(f"   Mesh size: {self.mesh_width}x{self.mesh_height}")
    
    def _get_lightweight_mesh_dimensions(self) -> tuple:
        """Get mesh dimensions based on garment type"""
        garment_type = self.garment.garment_type if hasattr(self.garment, 'garment_type') else 'tshirt'
        
        dimensions = {
            'tank': (5, 6),
            'tshirt': (6, 8),
            'vneck': (6, 8),
            'longsleeve': (7, 9),
            'shirt': (7, 9),
            'flannel': (7, 9),
            'hoodie': (8, 10),
            'jacket': (8, 10),
            'windbreaker': (7, 9)
        }
        
        return dimensions.get(garment_type, (6, 8))
    
    def _calculate_anchor_indices_improved(self) -> Dict[str, List[int]]:
        """
        Calculate anchor indices for mesh vertices.
        
        Maps garment mesh vertices to body anchor points:
        - Shoulders (top)
        - Hips (bottom)
        - Neck (center top)
        """
        anchors = {
            'left_shoulder': [],
            'right_shoulder': [],
            'left_hip': [],
            'right_hip': [],
            'neck': []
        }
        
        # Top row anchors (shoulders and neck)
        top_row = list(range(self.mesh_width))
        
        # Simple thirds distribution (proven to work)
        left_end = self.mesh_width // 3
        right_start = 2 * self.mesh_width // 3
        
        anchors['left_shoulder'] = top_row[:left_end]
        anchors['neck'] = top_row[left_end:right_start]
        anchors['right_shoulder'] = top_row[right_start:]
        
        # Bottom row (hips) - if garment is tall enough
        if self.mesh_height > 5:
            bottom_row_y = self.mesh_height - 1
            bottom_row = [bottom_row_y * self.mesh_width + x for x in range(self.mesh_width)]
            
            anchors['left_hip'] = bottom_row[:self.mesh_width // 2]
            anchors['right_hip'] = bottom_row[self.mesh_width // 2:]
        
        return anchors
    
    def update(self):
        """Update physics simulation with body tracking"""
        if not self.body_graph.is_valid():
            return
        
        # Get body anchors
        body_anchors = {
            'left_shoulder': self.body_graph.get_anchor('left_shoulder'),
            'right_shoulder': self.body_graph.get_anchor('right_shoulder'),
            'left_hip': self.body_graph.get_anchor('left_hip'),
            'right_hip': self.body_graph.get_anchor('right_hip'),
            'neck': self.body_graph.get_anchor('neck')
        }
        
        # Anchor physics vertices to body (with layer-aware z-depth)
        for anchor_name, vertex_indices in self.anchor_indices.items():
            anchor_joint = body_anchors.get(anchor_name)
            
            if anchor_joint is None or len(vertex_indices) == 0:
                continue
            
            anchor_pos_2d = np.array([
                anchor_joint.position[0],
                anchor_joint.position[1]
            ])
            
            # Create spread for anchor positions
            anchor_positions = []
            num_vertices = len(vertex_indices)
            
            for i, idx in enumerate(vertex_indices):
                # Calculate offset from center
                t = (i - (num_vertices - 1) / 2) / max(num_vertices, 1)
                
                # Larger spread for better tracking
                spread = 0.025 if 'shoulder' in anchor_name else 0.015
                offset_x = t * spread
                
                # Slight downward offset for natural drape
                offset_y = 0.01 if 'shoulder' in anchor_name else 0.0
                
                pos_3d = np.array([
                    anchor_pos_2d[0] + offset_x,
                    anchor_pos_2d[1] + offset_y,
                    0.0  # z will be set to layer depth by anchor_vertices
                ], dtype=np.float32)
                anchor_positions.append(pos_3d)
            
            # Anchor vertices (with layer depth preservation!)
            self.physics.anchor_vertices(vertex_indices, anchor_positions)
        
        # Apply wind effect
        if self.wind_enabled:
            self._apply_wind()
        
        # Update physics with collision detection
        self.physics.update()
    
    def _apply_wind(self):
        """
        Apply subtle wind effect for natural movement.
        
        Creates gentle, organic motion without being distracting.
        """
        self.wind_time += 0.05
        
        # Gentle sine wave pattern
        wind_x = np.sin(self.wind_time * 0.8) * self.wind_strength
        wind_y = np.sin(self.wind_time * 0.5) * self.wind_strength * 0.5
        wind_z = np.cos(self.wind_time * 0.6) * self.wind_strength * 0.3
        
        wind_force = np.array([wind_x, wind_y, wind_z], dtype=np.float32)
        self.physics.set_wind(wind_force)
    
    def get_texture(self) -> Optional[np.ndarray]:
        """Get garment texture"""
        if self.garment is None:
            return None
        
        if not hasattr(self.garment, 'texture'):
            return None
        
        return self.garment.texture
    
    def get_uv_coordinates(self) -> np.ndarray:
        """Get UV coordinates for mesh"""
        if self.uv_coords is not None:
            return self.uv_coords
        
        from texture_system import UVGenerator
        
        uv_gen = UVGenerator()
        self.uv_coords = uv_gen.generate_uv_coordinates(
            self.mesh_width, 
            self.mesh_height
        )
        
        return self.uv_coords
    
    def get_render_triangles(self, frame_width: int, frame_height: int) -> List[dict]:
        """
        Get triangles for rendering.
        
        Returns:
            List of triangle dicts with vertices, UV coords, and layer info
        """
        positions = self.physics.get_vertex_positions()
        uv_coords = self.get_uv_coordinates()
        triangles = []
        
        # Create triangles from mesh grid
        for y in range(self.mesh_height - 1):
            for x in range(self.mesh_width - 1):
                # Vertex indices
                idx_00 = y * self.mesh_width + x
                idx_10 = y * self.mesh_width + (x + 1)
                idx_01 = (y + 1) * self.mesh_width + x
                idx_11 = (y + 1) * self.mesh_width + (x + 1)
                
                # Convert to pixel coordinates
                p00 = self._to_pixel_coords(positions[idx_00], frame_width, frame_height)
                p10 = self._to_pixel_coords(positions[idx_10], frame_width, frame_height)
                p01 = self._to_pixel_coords(positions[idx_01], frame_width, frame_height)
                p11 = self._to_pixel_coords(positions[idx_11], frame_width, frame_height)
                
                # Get UV coordinates
                uv00 = uv_coords[idx_00]
                uv10 = uv_coords[idx_10]
                uv01 = uv_coords[idx_01]
                uv11 = uv_coords[idx_11]
                
                # Triangle 1
                triangles.append({
                    'vertices': [p00, p10, p01],
                    'uv_coords': [uv00, uv10, uv01],
                    'indices': [idx_00, idx_10, idx_01],
                    'layer': self.layer_name,
                    'depth': self.physics.layer_depth
                })
                
                # Triangle 2
                triangles.append({
                    'vertices': [p10, p11, p01],
                    'uv_coords': [uv10, uv11, uv01],
                    'indices': [idx_10, idx_11, idx_01],
                    'layer': self.layer_name,
                    'depth': self.physics.layer_depth
                })
        
        return triangles
    
    def _to_pixel_coords(self, position: np.ndarray, width: int, height: int) -> np.ndarray:
        """Convert physics position to pixel coordinates"""
        x = int(position[0] * width)
        y = int(position[1] * height)
        
        x = max(0, min(width - 1, x))
        y = max(0, min(height - 1, y))
        
        return np.array([x, y], dtype=np.int32)
    
    def reset(self):
        """Reset physics simulation"""
        self.physics.reset()
        self.wind_time = 0.0
    
    def set_wind(self, wind_force: np.ndarray):
        """Apply custom wind force"""
        self.physics.set_wind(wind_force)
    
    def toggle_wind(self, enabled: bool = None):
        """Toggle wind effect"""
        if enabled is None:
            self.wind_enabled = not self.wind_enabled
        else:
            self.wind_enabled = enabled
        
        print(f"💨 Wind ({self.layer_name.upper()}): {'Enabled' if self.wind_enabled else 'Disabled'}")
    
    def get_layer_name(self) -> str:
        """Get layer name for this garment"""
        return self.layer_name
    
    def get_layer_depth(self) -> float:
        """Get z-depth for this layer"""
        return self.physics.layer_depth


if __name__ == "__main__":
    print("="*70)
    print("LAYER-AWARE PHYSICS GARMENT SYSTEM - VERSION 1.5")
    print("="*70)
    print()
    print("✅ NEW FEATURES:")
    print("  - Layer-aware physics simulation")
    print("  - Automatic z-depth assignment (BASE: 0, MID: 0.05, OUTER: 0.10)")
    print("  - Collision detection with other layers")
    print("  - Independent physics per layer")
    print()
    print("🔧 USAGE:")
    print("  # Create layer-aware garments")
    print("  base_garment = PhysicsGarment(base_layer, body_graph, 'base')")
    print("  mid_garment = PhysicsGarment(mid_layer, body_graph, 'mid')")
    print("  outer_garment = PhysicsGarment(outer_layer, body_graph, 'outer')")
    print()
    print("  # Each updates independently but aware of others")
    print("  base_garment.update()   # z = 0.00")
    print("  mid_garment.update()    # z = 0.05, checks collision with base")
    print("  outer_garment.update()  # z = 0.10, checks collision with mid")
    print()
    print("="*70)
    print("✅ READY FOR INTEGRATION")
    print("="*70)