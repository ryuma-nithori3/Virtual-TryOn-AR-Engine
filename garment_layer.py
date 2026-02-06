"""
GARMENT LAYER SYSTEM - 3-LAYER EXPANDED
By CASS 🪽

13 diverse garments (5 base + 3 mid + 5 outer)
"""

import cv2
import numpy as np


class GarmentLayer:
    """Single garment layer with anchoring and texture"""
    
    def __init__(self, name, layer_type, mesh, fabric_type, base_color):
        self.name = name
        self.layer_type = layer_type
        self.mesh = mesh
        self.fabric_type = fabric_type
        self.base_color = base_color
        self.primary_anchors = [11, 12]  # Shoulders
        self.secondary_anchors = [23, 24]  # Hips
        self.texture = None
        self._generate_texture()
    
    def _generate_texture(self):
        """Generate procedural fabric texture"""
        size = 256
        texture = np.ones((size, size, 3), dtype=np.int16)
        
        for i in range(3):
            texture[:, :, i] = self.base_color[i]
        
        if self.fabric_type == "cotton":
            for y in range(0, size, 4):
                for x in range(0, size, 4):
                    noise = np.random.randint(-15, 15)
                    texture[y:min(y+2, size), x:min(x+4, size)] = np.clip(
                        texture[y:min(y+2, size), x:min(x+4, size)] + noise, 0, 255)
            noise = np.random.randint(-8, 8, (size, size, 3), dtype=np.int16)
            texture = np.clip(texture + noise, 0, 255).astype(np.uint8)
        
        elif self.fabric_type == "denim":
            for y in range(size):
                for x in range(size):
                    if (x + y) % 6 < 3:
                        variation = np.random.randint(-20, 10)
                        texture[y, x] = np.clip(texture[y, x] + variation, 0, 255)
            noise = np.random.randint(-25, 25, (size, size, 3), dtype=np.int16)
            texture = np.clip(texture + noise, 0, 255).astype(np.uint8)
            texture = cv2.GaussianBlur(texture, (3, 3), 0)
        
        elif self.fabric_type == "knit":
            for y in range(0, size, 8):
                for x in range(0, size, 8):
                    offset = 4 if (y // 8) % 2 == 0 else 0
                    cx = x + offset
                    if cx < size - 8:
                        circle_color = tuple(int(c * 0.85) for c in self.base_color)
                        cv2.circle(texture, (cx + 4, y + 4), 3, circle_color, -1)
            noise = np.random.randint(-12, 12, (size, size, 3), dtype=np.int16)
            texture = np.clip(texture + noise, 0, 255).astype(np.uint8)
            texture = cv2.GaussianBlur(texture, (5, 5), 0)
        
        elif self.fabric_type == "nylon":
            for y in range(0, size, 16):
                for x in range(0, size, 16):
                    shine = np.random.randint(10, 30)
                    texture[y:min(y+8, size), x:min(x+8, size)] = np.clip(
                        texture[y:min(y+8, size), x:min(x+8, size)] + shine, 0, 255)
            noise = np.random.randint(-8, 8, (size, size, 3), dtype=np.int16)
            texture = np.clip(texture + noise, 0, 255).astype(np.uint8)
            texture = cv2.GaussianBlur(texture, (5, 5), 0)
        
        else:  # smooth
            noise = np.random.randint(-5, 5, (size, size, 3), dtype=np.int16)
            texture = np.clip(texture + noise, 0, 255).astype(np.uint8)
            texture = cv2.GaussianBlur(texture, (3, 3), 0)
        
        self.texture = texture
    
    def get_texture_color(self, u, v):
        """Sample texture at UV coordinates"""
        h, w = self.texture.shape[:2]
        x = int(u * w) % w
        y = int(v * h) % h
        return tuple(int(c) for c in self.texture[y, x])
    
    def is_visible(self, landmarks, tri):
        """Check if triangle should be visible"""
        p1_idx, p2_idx, p3_idx = tri
        
        if (p1_idx >= len(landmarks) or 
            p2_idx >= len(landmarks) or 
            p3_idx >= len(landmarks)):
            return False
        
        lm1 = landmarks[p1_idx]
        lm2 = landmarks[p2_idx]
        lm3 = landmarks[p3_idx]
        
        if (lm1.visibility < 0.5 or 
            lm2.visibility < 0.5 or 
            lm3.visibility < 0.5):
            return False
        
        return True
    
    def get_z_order(self):
        """Get Z-order for layer rendering"""
        order = {"base": 0, "mid": 1, "outer": 2}
        return order.get(self.layer_type, 0)


# MESH DEFINITIONS
def create_tank_top_mesh():
    """Tank top - no sleeves"""
    return [
        (11, 12, 0),
        (11, 12, 23), (12, 23, 24), (11, 23, 24),
        (23, 24, 25),
    ]

def create_tshirt_mesh():
    """T-shirt - short sleeves"""
    return [
        (11, 12, 0), (11, 0, 12),
        (11, 12, 23), (12, 23, 24), (11, 23, 24), (11, 12, 24),
        (23, 24, 25), (24, 25, 26),
        (11, 13, 15), (12, 14, 16),
        (11, 13, 23), (12, 14, 24),
    ]

def create_vneck_mesh():
    """V-neck shirt"""
    return [
        (11, 12, 23), (12, 23, 24), (11, 23, 24),
        (23, 24, 25), (24, 25, 26),
        (11, 13, 15), (12, 14, 16),
        (11, 13, 23), (12, 14, 24),
    ]

def create_longsleeve_mesh():
    """Long sleeve shirt"""
    return [
        (11, 12, 0), (11, 0, 12),
        (11, 12, 23), (12, 23, 24), (11, 23, 24), (11, 12, 24),
        (23, 24, 25), (24, 25, 26),
        (11, 13, 15), (11, 15, 13), (13, 15, 11),
        (12, 14, 16), (12, 16, 14), (14, 16, 12),
        (11, 13, 23), (12, 14, 24),
    ]

def create_hoodie_mesh():
    """Hoodie with hood"""
    return [
        (11, 12, 0), (11, 0, 12), (0, 11, 12),
        (11, 12, 23), (12, 23, 24), (11, 23, 24), (11, 12, 24),
        (23, 24, 25), (24, 25, 26), (23, 25, 26), (23, 24, 26),
        (11, 13, 15), (11, 15, 13), (13, 15, 11),
        (12, 14, 16), (12, 16, 14), (14, 16, 12),
        (11, 13, 23), (13, 23, 25), (12, 14, 24), (14, 24, 26),
    ]

def create_jacket_mesh():
    """Jacket"""
    return [
        (11, 12, 0), (11, 0, 12), (0, 11, 12),
        (11, 12, 23), (12, 23, 24), (11, 23, 24), (11, 12, 24),
        (23, 24, 25),
        (11, 13, 15), (11, 15, 13),
        (12, 14, 16), (12, 16, 14),
        (11, 13, 23), (12, 14, 24),
        (11, 12, 13), (12, 13, 14),
    ]

def create_buttondown_mesh():
    """Button-down shirt with collar"""
    return [
        (11, 12, 0), (11, 0, 12), (0, 11, 12),
        (11, 12, 23), (12, 23, 24), (11, 23, 24), (11, 12, 24),
        (23, 24, 25),
        (11, 13, 15), (11, 15, 13),
        (12, 14, 16), (12, 16, 14),
        (11, 13, 23), (12, 14, 24),
    ]


# 13 GARMENT LIBRARY (5 BASE + 3 MID + 5 OUTER)
GARMENT_LIBRARY = {
    # BASE LAYER (5 types)
    "White Tank Top": GarmentLayer("White Tank Top", "base", create_tank_top_mesh(), "cotton", (255, 255, 255)),
    "Gray V-Neck": GarmentLayer("Gray V-Neck", "base", create_vneck_mesh(), "cotton", (180, 180, 200)),
    "White T-Shirt": GarmentLayer("White T-Shirt", "base", create_tshirt_mesh(), "cotton", (255, 255, 255)),
    "Orange T-Shirt": GarmentLayer("Orange T-Shirt", "base", create_tshirt_mesh(), "cotton", (100, 150, 255)),
    "Navy Long-Sleeve": GarmentLayer("Navy Long-Sleeve", "base", create_longsleeve_mesh(), "cotton", (100, 100, 150)),
    
    # MID LAYER (3 types)
    "White Button-Down": GarmentLayer("White Button-Down", "mid", create_buttondown_mesh(), "smooth", (255, 255, 255)),
    "Blue Button-Down": GarmentLayer("Blue Button-Down", "mid", create_buttondown_mesh(), "smooth", (220, 200, 200)),
    "Plaid Flannel": GarmentLayer("Plaid Flannel", "mid", create_buttondown_mesh(), "cotton", (150, 120, 120)),
    
    # OUTER LAYER (5 types)
    "Gray Hoodie": GarmentLayer("Gray Hoodie", "outer", create_hoodie_mesh(), "knit", (150, 150, 150)),
    "Black Hoodie": GarmentLayer("Black Hoodie", "outer", create_hoodie_mesh(), "knit", (100, 100, 100)),
    "Blue Denim Jacket": GarmentLayer("Blue Denim Jacket", "outer", create_jacket_mesh(), "denim", (140, 100, 80)),
    "Black Jacket": GarmentLayer("Black Jacket", "outer", create_jacket_mesh(), "knit", (100, 100, 100)),
    "Cyan Windbreaker": GarmentLayer("Cyan Windbreaker", "outer", create_jacket_mesh(), "nylon", (100, 200, 200)),
}


# Helper functions
def get_base_garments():
    """Get list of base layer garments"""
    return [name for name, g in GARMENT_LIBRARY.items() if g.layer_type == "base"]

def get_mid_garments():
    """Get list of mid layer garments"""
    return [name for name, g in GARMENT_LIBRARY.items() if g.layer_type == "mid"]

def get_outer_garments():
    """Get list of outer layer garments"""
    return [name for name, g in GARMENT_LIBRARY.items() if g.layer_type == "outer"]