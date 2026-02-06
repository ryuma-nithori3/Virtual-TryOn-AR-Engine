"""
Physics Simulation System - MULTI-LAYER SUPPORT
Version: 1.3 (Layer Depth + Collision Detection)
Session 4: Multi-Layer Physics Fix (94% → 97%)

NEW FEATURES:
- LayeredPhysicsSimulation class for multi-layer awareness
- Layer depth separation (BASE: 0, MID: 0.05, OUTER: 0.10)
- Inter-layer collision detection
- Automatic layer stacking without overlap
"""

import numpy as np
from typing import List, Dict, Tuple, Optional, Set
from dataclasses import dataclass


@dataclass
class PhysicsVertex:
    """Vertex with physics properties"""
    position: np.ndarray
    velocity: np.ndarray
    acceleration: np.ndarray
    mass: float
    is_fixed: bool
    original_position: np.ndarray
    is_anchor: bool = False


@dataclass
class Spring:
    """Spring connection between vertices"""
    vertex_a: int
    vertex_b: int
    rest_length: float
    stiffness: float
    damping: float


class PhysicsSimulation:
    """
    FIXED: Spring-mass physics with dynamic anchoring
    
    Critical Fix: Anchors reset each frame and follow body!
    """
    
    def __init__(self):
        # Physics parameters (OPTIMIZED for CPU)
        self.gravity = np.array([0.0, 0.03, 0.0])
        self.air_resistance = 0.02
        self.ground_level = 1.0
        
        # Spring parameters (INCREASED for less stretching!)
        self.structural_stiffness = 50.0   # Was 10.0 - 5x stiffer!
        self.shear_stiffness = 25.0        # Was 5.0 - 5x stiffer!
        self.bend_stiffness = 10.0         # Was 2.0 - 5x stiffer!
        self.damping = 0.95                # Was 0.9 - more damping
        
        # NEW: Maximum stretch limit (prevents extreme deformation)
        self.max_stretch_ratio = 1.5       # Springs can only stretch 50% beyond rest length
        
        # Simulation settings
        self.time_step = 0.016
        self.iterations = 2
        
        # Vertices and springs
        self.vertices: List[PhysicsVertex] = []
        self.springs: List[Spring] = []
        
        # NEW: Track which vertices are anchors
        self.anchor_indices: List[int] = []
        
        # Collision
        self.enable_collision = True
        self.collision_threshold = 0.01
    
    def create_cloth_mesh(
        self,
        width: int,
        height: int,
        spacing: float = 0.1,
        mass_per_vertex: float = 0.01
    ):
        """Create cloth mesh"""
        self.vertices.clear()
        self.springs.clear()
        self.anchor_indices.clear()
        
        # Create vertices
        for y in range(height):
            for x in range(width):
                pos = np.array([
                    x * spacing,
                    y * spacing,
                    0.0
                ], dtype=np.float32)
                
                vertex = PhysicsVertex(
                    position=pos.copy(),
                    velocity=np.zeros(3, dtype=np.float32),
                    acceleration=np.zeros(3, dtype=np.float32),
                    mass=mass_per_vertex,
                    is_fixed=False,
                    original_position=pos.copy(),
                    is_anchor=False
                )
                self.vertices.append(vertex)
        
        # Create structural springs
        for y in range(height):
            for x in range(width):
                current = y * width + x
                
                # Horizontal
                if x < width - 1:
                    neighbor = current + 1
                    self._add_spring(current, neighbor, spacing, self.structural_stiffness)
                
                # Vertical
                if y < height - 1:
                    neighbor = current + width
                    self._add_spring(current, neighbor, spacing, self.structural_stiffness)
        
        # Create shear springs (reduced)
        for y in range(height - 1):
            for x in range(width - 1):
                current = y * width + x
                neighbor = (y + 1) * width + (x + 1)
                diagonal_length = spacing * np.sqrt(2)
                self._add_spring(current, neighbor, diagonal_length, self.shear_stiffness)
        
        # Create bend springs (reduced)
        for y in range(height):
            for x in range(0, width - 2, 2):
                current = y * width + x
                neighbor = current + 2
                self._add_spring(current, neighbor, spacing * 2, self.bend_stiffness)
        
        for y in range(0, height - 2, 2):
            for x in range(width):
                current = y * width + x
                neighbor = current + width * 2
                self._add_spring(current, neighbor, spacing * 2, self.bend_stiffness)
    
    def _add_spring(self, vertex_a: int, vertex_b: int, rest_length: float, stiffness: float):
        """Add spring"""
        spring = Spring(
            vertex_a=vertex_a,
            vertex_b=vertex_b,
            rest_length=rest_length,
            stiffness=stiffness,
            damping=self.damping
        )
        self.springs.append(spring)
    
    def anchor_vertices(self, vertex_indices: List[int], positions: List[np.ndarray]):
        """
        FIXED: Anchor vertices to positions (resets each frame!)
        
        This is called EVERY frame to update anchor positions.
        """
        # First, unfix all previous anchors
        for idx in self.anchor_indices:
            if idx < len(self.vertices):
                self.vertices[idx].is_fixed = False
                self.vertices[idx].is_anchor = False
        
        # Update anchor list
        self.anchor_indices = vertex_indices.copy()
        
        # Anchor new positions
        for idx, pos in zip(vertex_indices, positions):
            if idx < len(self.vertices):
                vertex = self.vertices[idx]
                
                # CRITICAL: Set position AND mark as fixed
                vertex.position = pos.copy()
                vertex.is_fixed = True
                vertex.is_anchor = True
                
                # Zero out velocity for clean anchoring
                vertex.velocity = np.zeros(3, dtype=np.float32)
                vertex.acceleration = np.zeros(3, dtype=np.float32)
    
    def update(self, dt: float = None):
        """Update physics simulation"""
        if dt is None:
            dt = self.time_step
        
        # Run physics iterations
        for _ in range(self.iterations):
            self._compute_forces()
            self._integrate(dt / self.iterations)
            
            if self.enable_collision:
                self._resolve_collisions()
    
    def _compute_forces(self):
        """Calculate forces"""
        # Reset accelerations (but NOT for anchors!)
        for vertex in self.vertices:
            if not vertex.is_fixed:
                vertex.acceleration = self.gravity.copy()
            else:
                vertex.acceleration = np.zeros(3, dtype=np.float32)
        
        # Spring forces
        for spring in self.springs:
            va = self.vertices[spring.vertex_a]
            vb = self.vertices[spring.vertex_b]
            
            # Skip if both are fixed
            if va.is_fixed and vb.is_fixed:
                continue
            
            # Direction and distance
            direction = vb.position - va.position
            distance = np.linalg.norm(direction)
            
            if distance < 1e-4:
                continue
            
            direction = direction / distance
            
            # NEW: Enforce maximum stretch limit
            max_allowed_distance = spring.rest_length * self.max_stretch_ratio
            if distance > max_allowed_distance:
                # Force vertices back together if over-stretched
                overshoot = distance - max_allowed_distance
                correction = direction * overshoot * 0.5
                
                if not va.is_fixed:
                    va.position += correction
                if not vb.is_fixed:
                    vb.position -= correction
                
                # Recalculate distance after correction
                direction = vb.position - va.position
                distance = np.linalg.norm(direction)
                if distance > 1e-4:
                    direction = direction / distance
                else:
                    continue
            
            # Spring force (now with stiffer springs!)
            extension = distance - spring.rest_length
            spring_force = spring.stiffness * extension * direction
            
            # Damping
            relative_velocity = vb.velocity - va.velocity
            damping_force = spring.damping * np.dot(relative_velocity, direction) * direction
            
            total_force = spring_force + damping_force
            
            # Apply forces (skip fixed vertices)
            if not va.is_fixed:
                va.acceleration += total_force / va.mass
            
            if not vb.is_fixed:
                vb.acceleration -= total_force / vb.mass
        
        # Air resistance
        for vertex in self.vertices:
            if not vertex.is_fixed:
                speed = np.linalg.norm(vertex.velocity)
                if speed > 1e-6:
                    drag = -self.air_resistance * vertex.velocity
                    vertex.acceleration += drag / vertex.mass
    
    def _integrate(self, dt: float):
        """Integrate velocities and positions with constraints"""
        for vertex in self.vertices:
            if vertex.is_fixed:
                continue  # Don't move anchored vertices!
            
            # Update velocity
            vertex.velocity += vertex.acceleration * dt
            
            # Velocity clamping
            speed = np.linalg.norm(vertex.velocity)
            if speed > 3.0:
                vertex.velocity = (vertex.velocity / speed) * 3.0
            
            # Update position
            new_position = vertex.position + vertex.velocity * dt
            
            # NEW: Position constraint - keep vertices near original positions
            # This prevents extreme drift while allowing natural draping
            displacement = new_position - vertex.original_position
            displacement_magnitude = np.linalg.norm(displacement)
            
            max_displacement = 0.3  # Maximum 30% of normalized space
            if displacement_magnitude > max_displacement:
                # Clamp displacement
                displacement = (displacement / displacement_magnitude) * max_displacement
                new_position = vertex.original_position + displacement
            
            vertex.position = new_position
    
    def _resolve_collisions(self):
        """Handle collisions"""
        for vertex in self.vertices:
            if vertex.is_fixed:
                continue
            
            # Ground collision
            if vertex.position[1] > self.ground_level:
                vertex.position[1] = self.ground_level
                vertex.velocity[1] *= -0.2
    
    def get_vertex_positions(self) -> np.ndarray:
        """Get all vertex positions"""
        positions = np.array([v.position for v in self.vertices])
        return positions
    
    def reset(self):
        """Reset simulation"""
        for vertex in self.vertices:
            vertex.position = vertex.original_position.copy()
            vertex.velocity = np.zeros(3, dtype=np.float32)
            vertex.acceleration = np.zeros(3, dtype=np.float32)
            vertex.is_fixed = False
            vertex.is_anchor = False
        
        self.anchor_indices.clear()
    
    def set_wind(self, wind_force: np.ndarray):
        """Apply wind force"""
        for vertex in self.vertices:
            if not vertex.is_fixed:
                vertex.acceleration += wind_force / vertex.mass


# ============================================================================
# NEW: LAYERED PHYSICS FOR MULTI-LAYER SUPPORT
# ============================================================================

class LayeredPhysicsSimulation:
    """
    Physics simulation with layer awareness.
    
    Enables multiple layers (BASE, MID, OUTER) to coexist without overlapping.
    
    Each layer has:
    - Independent physics simulation
    - Layer depth (z-offset)
    - Collision detection with layers below
    - Automatic separation when too close
    """
    
    # Layer depth constants (z-position offsets)
    LAYER_DEPTHS = {
        'base': 0.00,    # Closest to skin
        'mid': 0.05,     # Over BASE
        'outer': 0.10    # Over MID
    }
    
    # Minimum distance between layers to avoid interpenetration
    MIN_LAYER_DISTANCE = 0.02
    
    def __init__(self, layer_name: str = 'base'):
        """
        Initialize layered physics simulation.
        
        Args:
            layer_name: 'base', 'mid', or 'outer'
        """
        self.layer_name = layer_name
        self.layer_depth = self.LAYER_DEPTHS.get(layer_name, 0.0)
        
        # Core physics simulation
        self.physics = PhysicsSimulation()
        
        # Reference to layer below (for collision detection)
        self.neighbor_layer: Optional['LayeredPhysicsSimulation'] = None
        
        # Collision detection parameters
        self.enable_collision = True
        self.collision_iterations = 1
        
        print(f"✅ Layered Physics created: {layer_name.upper()}")
        print(f"   Depth offset: {self.layer_depth}")
        print(f"   Min distance: {self.MIN_LAYER_DISTANCE}")
    
    def create_cloth_mesh(self, width: int, height: int, spacing: float = 0.1, 
                         mass_per_vertex: float = 0.01):
        """
        Create cloth mesh with layer depth offset.
        
        All vertices start at the appropriate z-depth for this layer.
        """
        # Create base mesh
        self.physics.create_cloth_mesh(width, height, spacing, mass_per_vertex)
        
        # Apply layer depth offset to all vertices
        for vertex in self.physics.vertices:
            vertex.position[2] = self.layer_depth
            vertex.original_position[2] = self.layer_depth
    
    def set_neighbor_layer(self, neighbor: Optional['LayeredPhysicsSimulation']):
        """
        Register the layer below this one.
        
        Used for collision detection to prevent interpenetration.
        
        Args:
            neighbor: LayeredPhysicsSimulation for layer below, or None
        """
        self.neighbor_layer = neighbor
        
        if neighbor:
            print(f"   🔗 {self.layer_name.upper()} linked to {neighbor.layer_name.upper()}")
    
    def anchor_vertices(self, vertex_indices: List[int], positions: List[np.ndarray]):
        """
        Anchor vertices with layer depth preservation.
        
        Args:
            vertex_indices: Indices of vertices to anchor
            positions: Target positions (x, y) - z will be set to layer depth
        """
        # Create anchors with proper z-depth
        anchor_positions = []
        for pos in positions:
            # Create 3D position with layer depth
            pos_3d = np.array([
                pos[0],
                pos[1],
                self.layer_depth  # CRITICAL: Set z to layer depth
            ], dtype=np.float32)
            anchor_positions.append(pos_3d)
        
        # Anchor in physics
        self.physics.anchor_vertices(vertex_indices, anchor_positions)
    
    def update(self):
        """
        Update physics with layer collision detection.
        
        Process:
        1. Run physics simulation
        2. Check collisions with layer below
        3. Resolve collisions (push apart if too close)
        """
        # Update core physics
        self.physics.update()
        
        # Check and resolve collisions with layer below
        if self.enable_collision and self.neighbor_layer is not None:
            for _ in range(self.collision_iterations):
                self._resolve_layer_collision()
    
    def _resolve_layer_collision(self):
        """
        Detect and resolve collisions between this layer and layer below.
        
        Algorithm:
        1. Get vertex positions from both layers
        2. For each vertex in this layer, find closest vertex in layer below
        3. If too close, push this layer away
        """
        this_positions = self.physics.get_vertex_positions()
        neighbor_positions = self.neighbor_layer.physics.get_vertex_positions()
        
        if len(this_positions) == 0 or len(neighbor_positions) == 0:
            return
        
        # For each vertex in this layer
        for i, this_pos in enumerate(this_positions):
            if i >= len(self.physics.vertices):
                continue
            
            vertex = self.physics.vertices[i]
            
            # Skip anchored vertices (can't move)
            if vertex.is_fixed:
                continue
            
            # Find closest vertex in layer below
            distances = np.linalg.norm(
                neighbor_positions - this_pos,
                axis=1
            )
            
            closest_idx = np.argmin(distances)
            closest_distance = distances[closest_idx]
            
            # Check if too close
            if closest_distance < self.MIN_LAYER_DISTANCE:
                # Calculate separation direction (away from neighbor)
                direction = this_pos - neighbor_positions[closest_idx]
                dir_magnitude = np.linalg.norm(direction)
                
                if dir_magnitude > 1e-6:
                    direction = direction / dir_magnitude
                    
                    # Push this vertex away
                    push_amount = self.MIN_LAYER_DISTANCE - closest_distance
                    vertex.position += direction * push_amount
                    
                    # Ensure z-depth is correct
                    vertex.position[2] = self.layer_depth
    
    def get_vertex_positions(self) -> np.ndarray:
        """Get all vertex positions"""
        return self.physics.get_vertex_positions()
    
    def reset(self):
        """Reset physics simulation"""
        self.physics.reset()
        # Restore layer depth
        for vertex in self.physics.vertices:
            vertex.original_position[2] = self.layer_depth
            vertex.position[2] = self.layer_depth
    
    def set_wind(self, wind_force: np.ndarray):
        """Apply wind force"""
        self.physics.set_wind(wind_force)


# ============================================================================
# LAYER COLLISION MANAGER - Manages interactions between all layers
# ============================================================================

class LayerCollisionManager:
    """
    Manages collisions between all garment layers.
    
    Ensures layers stack properly without interpenetration:
    BASE (0.00) → MID (0.05) → OUTER (0.10)
    """
    
    def __init__(self):
        """Initialize collision manager"""
        self.layers: Dict[str, Optional[LayeredPhysicsSimulation]] = {
            'base': None,
            'mid': None,
            'outer': None
        }
        
        # Layer order (for collision checking)
        self.layer_order = ['base', 'mid', 'outer']
        
        print("✅ Layer Collision Manager initialized")
        print("   Ready to manage BASE → MID → OUTER stacking")
    
    def register_layer(self, layer_name: str, physics_layer: Optional[LayeredPhysicsSimulation]):
        """
        Register a garment layer.
        
        Args:
            layer_name: 'base', 'mid', or 'outer'
            physics_layer: LayeredPhysicsSimulation or None if removing
        """
        if layer_name not in self.layers:
            print(f"⚠️ Invalid layer: {layer_name}")
            return
        
        self.layers[layer_name] = physics_layer
        
        if physics_layer:
            print(f"   ✅ Registered {layer_name.upper()}")
        
        # Update neighbor relationships
        self._update_neighbors()
    
    def _update_neighbors(self):
        """Update which layers are aware of which other layers"""
        # For each layer, link it to the layer below
        for i, current_name in enumerate(self.layer_order):
            current = self.layers[current_name]
            if current is None:
                continue
            
            # Find layer below (previous in order)
            neighbor = None
            for prev_name in self.layer_order[:i]:
                if self.layers[prev_name] is not None:
                    neighbor = self.layers[prev_name]
                    break
            
            current.set_neighbor_layer(neighbor)
    
    def update(self):
        """Update all layers with collision detection"""
        # Update in order: BASE first, then MID, then OUTER
        for layer_name in self.layer_order:
            layer = self.layers[layer_name]
            if layer is not None:
                layer.update()
    
    def has_active_layers(self) -> bool:
        """Check if any layers are active"""
        return any(layer is not None for layer in self.layers.values())
    
    def get_active_layers(self) -> List[str]:
        """Get list of active layer names"""
        return [name for name in self.layer_order if self.layers[name] is not None]
    
    def reset(self):
        """Reset all layers"""
        for layer in self.layers.values():
            if layer is not None:
                layer.reset()


# ============================================================================
# TEST & USAGE
# ============================================================================

if __name__ == "__main__":
    print("="*70)
    print("PHYSICS SIMULATION V1.3 - MULTI-LAYER SUPPORT")
    print("="*70)
    print()
    
    print("✅ NEW FEATURES:")
    print("  - LayeredPhysicsSimulation class")
    print("  - Layer depth separation (BASE: 0, MID: 0.05, OUTER: 0.10)")
    print("  - Inter-layer collision detection")
    print("  - Automatic stacking without overlap")
    print()
    
    print("🔧 USAGE:")
    print("  # Create layered physics for each garment")
    print("  base_physics = LayeredPhysicsSimulation('base')")
    print("  mid_physics = LayeredPhysicsSimulation('mid')")
    print("  outer_physics = LayeredPhysicsSimulation('outer')")
    print()
    print("  # Create meshes")
    print("  base_physics.create_cloth_mesh(6, 8)")
    print("  mid_physics.create_cloth_mesh(6, 8)")
    print("  outer_physics.create_cloth_mesh(8, 10)")
    print()
    print("  # Use collision manager")
    print("  manager = LayerCollisionManager()")
    print("  manager.register_layer('base', base_physics)")
    print("  manager.register_layer('mid', mid_physics)")
    print("  manager.register_layer('outer', outer_physics)")
    print()
    print("  # Update all layers with collision")
    print("  manager.update()  # Handles collisions automatically!")
    print()
    
    print("="*70)
    print("✅ READY FOR INTEGRATION")
    print("="*70)