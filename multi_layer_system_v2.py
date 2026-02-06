import numpy as np
import cv2
from physics_simulation import PhysicsSimulation
from garment_layer import GARMENT_LIBRARY, GarmentLayer
import time

class TextureColorCache:
    """Pre-cache fabric colors for performance"""
    FABRIC_COLORS = {
        'Cotton': {
            'White': (255, 255, 255),
            'Black': (0, 0, 0),
            'Red': (0, 0, 255),
            'Blue': (255, 0, 0),
            'Green': (0, 255, 0),
        },
        'Denim': {
            'Light': (100, 150, 200),
            'Medium': (50, 100, 150),
            'Dark': (20, 40, 80),
        },
        'Knit': {
            'Cream': (200, 220, 240),
            'Gray': (120, 120, 120),
            'Navy': (25, 35, 65),
        },
        'Nylon': {
            'Bright': (220, 80, 80),
            'Dark': (60, 60, 60),
        },
        'Smooth': {
            'Silk': (240, 210, 180),
            'Satin': (180, 160, 200),
        }
    }

class MultiLayerSystemV2:
    """Multi-layer virtual try-on system with proper rendering"""
    
    def __init__(self, body_graph, frame_width=640, frame_height=480):
        self.body_graph = body_graph
        self.frame_width = frame_width
        self.frame_height = frame_height
        
        # Physics simulation
        self.physics = PhysicsSimulation()
        
        # Garment layers
        self.base_garment = None
        self.mid_garment = None
        self.outer_garment = None
        
        # Layer z-order (depth)
        self.layer_depths = {
            'BASE': 0.0,
            'MID': 0.05,
            'OUTER': 0.10
        }
        
        # Render state
        self.show_physics = False
        self.show_measurements = False
        
        print("✅ MultiLayerSystemV2 initialized")
    
    def set_garment(self, layer_type, garment_name):
        """Add garment to specific layer"""
        if garment_name not in GARMENT_LIBRARY:
            print(f"❌ Garment '{garment_name}' not found")
            return False
        
        garment_template = GARMENT_LIBRARY[garment_name]
        
        # Create layer-specific garment
        garment = GarmentLayer(
            name=garment_template.name,
            layer=layer_type,
            color=garment_template.color,
            anchor_points=garment_template.anchor_points,
            structure=garment_template.structure
        )
        
        # Add to physics simulation
        garment_vertices = garment_template.structure['vertices'].copy()
        garment_faces = garment_template.structure['faces'].copy()
        
        self.physics.add_cloth(garment_vertices, garment_faces)
        
        # Assign to correct layer
        if layer_type == 'BASE':
            self.base_garment = garment
            print(f"✅ BASE: Added {garment_name}")
        elif layer_type == 'MID':
            self.mid_garment = garment
            print(f"✅ MID: Added {garment_name}")
        elif layer_type == 'OUTER':
            self.outer_garment = garment
            print(f"✅ OUTER: Added {garment_name}")
        
        return True
    
    def clear_layer(self, layer_type):
        """Remove garment from layer"""
        if layer_type == 'BASE':
            self.base_garment = None
        elif layer_type == 'MID':
            self.mid_garment = None
        elif layer_type == 'OUTER':
            self.outer_garment = None
        print(f"✅ Cleared {layer_type} layer")
    
    def update_garment_anchors(self, body_landmarks):
        """Update garment anchor points to follow body"""
        if not body_landmarks:
            return
        
        # Shoulder positions (for all garments)
        left_shoulder = body_landmarks.get(11, [0, 0, 0])
        right_shoulder = body_landmarks.get(12, [0, 0, 0])
        
        # Waist positions
        left_hip = body_landmarks.get(23, [0, 0, 0])
        right_hip = body_landmarks.get(24, [0, 0, 0])
        
        # Neck position
        neck = body_landmarks.get(0, [0, 0, 0])
        
        anchor_positions = {
            'BASE': [
                (left_shoulder[0], left_shoulder[1]),
                (right_shoulder[0], right_shoulder[1]),
                (left_hip[0], left_hip[1]),
                (right_hip[0], right_hip[1])
            ],
            'MID': [
                (left_shoulder[0], left_shoulder[1]),
                (right_shoulder[0], right_shoulder[1]),
                ((left_hip[0] + right_hip[0])/2, (left_hip[1] + right_hip[1])/2)
            ],
            'OUTER': [
                (left_shoulder[0], left_shoulder[1]),
                (right_shoulder[0], right_shoulder[1]),
                ((left_hip[0] + right_hip[0])/2, (left_hip[1] + right_hip[1])/2)
            ]
        }
        
        # Update physics anchors
        self.physics.update_body_position(anchor_positions)
    
    def step_physics(self, dt=0.016):
        """Update physics simulation"""
        self.physics.step(dt)
    
    def render(self, frame, body_landmarks=None):
        """Render garments on frame with proper layering"""
        render_frame = frame.copy()
        
        # Get garments in z-order (back to front)
        garments_to_render = []
        
        if self.base_garment:
            garments_to_render.append(('BASE', self.base_garment, 0.0))
        if self.mid_garment:
            garments_to_render.append(('MID', self.mid_garment, 0.05))
        if self.outer_garment:
            garments_to_render.append(('OUTER', self.outer_garment, 0.10))
        
        # Render each layer
        for layer_type, garment, z_depth in garments_to_render:
            render_frame = self._render_garment(
                render_frame, garment, layer_type, body_landmarks
            )
        
        # Draw debug info
        if self.show_physics:
            render_frame = self._draw_physics_info(render_frame)
        
        if self.show_measurements:
            render_frame = self._draw_measurements(render_frame, body_landmarks)
        
        return render_frame
    
    def _render_garment(self, frame, garment, layer_type, body_landmarks):
        """Render single garment as filled polygons"""
        if garment is None:
            return frame
        
        # Get physics mesh vertices for this garment
        vertices = self.physics.get_cloth_vertices()
        if vertices is None or len(vertices) == 0:
            return frame
        
        # Get faces from garment structure
        faces = garment.structure.get('faces', [])
        if len(faces) == 0:
            return frame
        
        # Get garment color
        color = garment.color if hasattr(garment, 'color') else (100, 150, 200)
        
        # Convert to BGR if RGB
        if isinstance(color, tuple) and len(color) == 3:
            color_bgr = (color[2], color[1], color[0])  # RGB to BGR
        else:
            color_bgr = color
        
        # Render triangles
        for face_idx, face in enumerate(faces):
            if len(face) < 3:
                continue
            
            # Get vertex indices
            v1_idx, v2_idx, v3_idx = int(face[0]), int(face[1]), int(face[2])
            
            # Check bounds
            if (v1_idx >= len(vertices) or v2_idx >= len(vertices) or 
                v3_idx >= len(vertices)):
                continue
            
            # Get vertex positions
            v1 = vertices[v1_idx]
            v2 = vertices[v2_idx]
            v3 = vertices[v3_idx]
            
            # Convert to 2D screen coordinates
            try:
                p1 = (int(v1[0]), int(v1[1]))
                p2 = (int(v2[0]), int(v2[1]))
                p3 = (int(v3[0]), int(v3[1]))
                
                # Check if points are on screen
                if (0 <= p1[0] < self.frame_width and 0 <= p1[1] < self.frame_height and
                    0 <= p2[0] < self.frame_width and 0 <= p2[1] < self.frame_height and
                    0 <= p3[0] < self.frame_width and 0 <= p3[1] < self.frame_height):
                    
                    # Create triangle points array
                    pts = np.array([p1, p2, p3], dtype=np.int32)
                    
                    # Draw filled triangle
                    cv2.fillPoly(frame, [pts], color_bgr, lineType=cv2.LINE_AA)
                    
                    # Draw outline for clarity
                    cv2.polylines(frame, [pts], True, (50, 50, 50), 1, lineType=cv2.LINE_AA)
                    
            except Exception as e:
                continue
        
        return frame
    
    def _draw_physics_info(self, frame):
        """Draw physics information on frame"""
        info = [
            f"Physics: ON",
            f"Vertices: {len(self.physics.vertices)}",
            f"Springs: {len(self.physics.springs)}"
        ]
        
        y_offset = 30
        for text in info:
            cv2.putText(frame, text, (10, y_offset),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
            y_offset += 30
        
        return frame
    
    def _draw_measurements(self, frame, body_landmarks):
        """Draw body measurements on frame"""
        if not body_landmarks:
            return frame
        
        # Draw shoulder width
        left_shoulder = body_landmarks.get(11, None)
        right_shoulder = body_landmarks.get(12, None)
        
        if left_shoulder and right_shoulder:
            p1 = (int(left_shoulder[0]), int(left_shoulder[1]))
            p2 = (int(right_shoulder[0]), int(right_shoulder[1]))
            cv2.line(frame, p1, p2, (0, 255, 255), 2)
            
            # Calculate distance
            distance = np.sqrt((p2[0]-p1[0])**2 + (p2[1]-p1[1])**2)
            cv2.putText(frame, f"Width: {distance:.0f}px", 
                       (int((p1[0]+p2[0])/2), int((p1[1]+p2[1])/2) - 10),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 255), 1)
        
        return frame
    
    def toggle_physics_debug(self):
        """Toggle physics visualization"""
        self.show_physics = not self.show_physics
        return self.show_physics
    
    def toggle_measurements(self):
        """Toggle measurement visualization"""
        self.show_measurements = not self.show_measurements
        return self.show_measurements


# Test function
if __name__ == "__main__":
    print("✅ MultiLayerSystemV2 module loaded successfully")
    print(f"📦 Available garments: {len(GARMENT_LIBRARY)}")